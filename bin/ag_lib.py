"""ag 명령들이 함께 쓰는 규칙: git 호출, 작업 트리 해시, 실행 폴더 형식, 역할 정의."""

from dataclasses import dataclass
from pathlib import Path
import hashlib
import json
import os
import re
import stat
import subprocess


ROOT = Path(__file__).resolve().parents[1]
AGENTS = ROOT / "agents"
RUNS = Path("/tmp/agent-runs")
MANIFESTS = Path(os.environ.get("AG_FINGERPRINT_DIR", f"/tmp/ag_fingerprint-{os.getuid()}"))
GIT_ENV = {**os.environ, "GIT_OPTIONAL_LOCKS": "0"}
TOOLS = ("claude", "codex")
INFO_KEYS = {"name", "isolated", "path", "commit", "tree_hash"}

# ag 명령이 여는 역할. 역할 설정(모델, 권한, Codex 샌드박스)은 agents/<역할>.md frontmatter에만 둔다.
COMMAND_ROLES = {"plan": "supervisor", "code": "implementer", "check": "evaluator"}
# 역할 세션에 허용하는 Codex 샌드박스. danger-full-access로는 열지 않는다.
CODEX_SANDBOXES = ("read-only", "workspace-write")


class AgError(Exception):
    pass


def git_bytes(path: Path, *args: str) -> bytes:
    result = subprocess.run(["git", "-C", str(path), *args], capture_output=True, env=GIT_ENV)
    if result.returncode != 0:
        raise AgError(f"git {' '.join(args)}: {result.stderr.decode(errors='replace').strip()}")
    return result.stdout


def git(path: Path, *args: str) -> str:
    return os.fsdecode(git_bytes(path, *args)).strip()


def common_dir(path: Path) -> str:
    return git(path, "rev-parse", "--path-format=absolute", "--git-common-dir")


def head_of(path: Path) -> str | None:
    try:
        return git(path, "rev-parse", "-q", "--verify", "HEAD")
    except AgError:
        return None


# 작업 트리 해시

def digest(path: Path) -> list[str]:
    try:
        info = path.lstat()
        if stat.S_ISLNK(info.st_mode):
            return ["120000", hashlib.sha256(os.fsencode(os.readlink(path))).hexdigest()]
        if stat.S_ISDIR(info.st_mode):
            # 중첩 저장소나 서브모듈은 그 HEAD만 본다.
            return ["160000", head_of(path) or "unborn"]
        content = hashlib.sha256()
        with path.open("rb") as file:
            for chunk in iter(lambda: file.read(1 << 20), b""):
                content.update(chunk)
        return ["100755" if info.st_mode & 0o111 else "100644", content.hexdigest()]
    except OSError as error:
        raise AgError(f"{path}: {error.strerror}") from error


def manifest(root: Path) -> dict:
    head = head_of(root)
    base = head or git(root, "hash-object", "-t", "tree", "/dev/null")
    entries: dict[str, list[str]] = {}

    tokens = iter(git_bytes(root, "diff", "--raw", "-z", "--no-renames", "--no-ext-diff", base).split(b"\0"))
    for meta in tokens:
        if not meta:
            continue
        path = os.fsdecode(next(tokens))
        entries[path] = ["T", "000000", "deleted"] if meta.split()[-1] == b"D" else ["T", *digest(root / path)]

    for item in git_bytes(root, "ls-files", "--others", "--exclude-standard", "-z").split(b"\0"):
        if item:
            path = os.fsdecode(item).rstrip("/")
            entries[path] = ["U", *digest(root / path)]

    return {"head": head or "unborn", "entries": entries}


def snapshot(directory: Path) -> tuple[str, dict]:
    """HEAD, 추적 파일 변경, 무시되지 않은 미추적 파일을 해시 하나로 만들고 해시별 파일 목록을 남긴다(쓸 수 없으면 건너뛴다)."""
    data = manifest(Path(git(directory, "rev-parse", "--show-toplevel")))
    text = json.dumps(data, sort_keys=True)
    value = hashlib.sha256(text.encode()).hexdigest()[:40]
    saved = MANIFESTS / value
    try:
        MANIFESTS.mkdir(mode=0o700, parents=True, exist_ok=True)
        # 파일 이름이 내용의 해시라 이미 있으면 같은 내용이다.
        if not saved.exists():
            saved.write_text(text, encoding="utf-8")
    except OSError:
        pass
    return value, data


def changes(old_hash: str, data: dict) -> tuple[int, list[str]]:
    """old_hash 이후 바뀐 경로. 코드 0 같음, 1 새 미추적 파일만, 2 그 밖의 변경."""
    if not re.fullmatch(r"[0-9a-f]{40}", old_hash):
        raise AgError(f"해시 형식이 아니다: {old_hash}")
    try:
        old = json.loads((MANIFESTS / old_hash).read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise AgError(f"{old_hash}의 파일 목록이 없다. 이 머신에서 그 해시를 계산한 적이 없거나 저장이 막혔다.") from error

    code, lines = 0, []
    if old["head"] != data["head"]:
        lines.append(f"HEAD 변경: {old['head']} -> {data['head']}")
        code = 2
    before, after = old["entries"], data["entries"]
    for path in sorted(before.keys() | after.keys()):
        if before.get(path) == after.get(path):
            continue
        if path not in before and after[path][0] == "U":
            lines.append(f"새 미추적 파일: {path}")
            code = max(code, 1)
        else:
            lines.append(f"변경: {path}")
            code = 2
    return code, lines


# 보고서 마크다운

def section(text: str, title: str) -> str | None:
    match = re.search(rf"^## {re.escape(title)}[ \t]*\n(.*?)(?=^## |\Z)", text, re.S | re.M)
    return match.group(1).strip() if match else None


def fields(block: str) -> dict[str, str]:
    result: dict[str, str] = {}
    for line in block.splitlines():
        match = re.match(r"^\s*-\s*([^:]+?)\s*:\s*(.*?)\s*$", line)
        if match and match.group(1) not in result:
            result[match.group(1)] = match.group(2).strip("` ")
    return result


def parse_verdict(evaluation: str) -> str | None:
    """`## 판정` 첫 줄이 판정 단어로 시작할 때만 읽는다(`합격 — 이유`, `합격: 이유`, `**합격**`).
    양식 줄(`합격 | 불합격 | 보류`)과 단어에 글자가 붙은 경우(`합격인 듯`)는 못 읽은 것으로 본다."""
    lines = (section(evaluation, "판정") or "").splitlines()
    match = re.match(r"[*`\s]*(불합격|합격|보류)[*`]*(?![가-힣\w]|\s*\|)", lines[0]) if lines else None
    return match.group(1) if match else None


# 실행 폴더: /tmp/agent-runs/<작업 이름>/{brief.md, report.md, info.json, evaluation.md, evaluation.json, done}

def run_dir(name: str) -> Path:
    if not re.fullmatch(r"\w[\w.-]*", name):
        raise AgError(f"작업 이름에는 글자, 숫자, `-`, `.`, `_`만 쓴다: {name}")
    return RUNS / name


def eval_path(work: Path) -> Path:
    return work.with_name(f"{work.name}-eval")


def read_json(path: Path) -> dict | None:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) else None


def write_json(path: Path, data: dict) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def record_info(name: str, isolated: bool, directory: Path) -> tuple[Path, dict]:
    """작업 경로, 커밋, 트리 해시를 직접 계산해 실행 폴더의 info.json에 남긴다."""
    folder = run_dir(name)
    root = Path(git(directory, "rev-parse", "--show-toplevel"))
    tree_hash, data = snapshot(root)
    if isolated and data["entries"]:
        raise AgError("격리 작업인데 커밋 안 된 변경이 있다. 모두 커밋한 뒤 다시 실행한다.")
    info = {"name": name, "isolated": isolated, "path": str(root), "commit": head_of(root) if isolated else None, "tree_hash": tree_hash}
    folder.mkdir(parents=True, exist_ok=True)
    write_json(folder / "info.json", info)
    return folder, info


def read_info(folder: Path) -> dict:
    info = read_json(folder / "info.json")
    if info is None or not INFO_KEYS <= info.keys():
        raise AgError(f"{folder / 'info.json'}을 읽지 못했다. 작업자가 작업 경로에서 ag report를 실행했는지 확인한다.")
    return info


def info_markdown(info: dict) -> str:
    return "\n".join([
        "## 작업 정보",
        f"- 작업 이름: {info['name']}",
        f"- 실행 방식: {'격리' if info['isolated'] else '같은 트리'}",
        f"- 작업 경로: {info['path']}",
        f"- 커밋: {info['commit'] or '없음'}",
        f"- 트리 해시: {info['tree_hash']}",
    ])


def input_digest(brief: str, info: dict) -> str:
    """평가자가 받는 입력(지시서와 작업 정보)의 해시. 같으면 기존 평가가 유효하다."""
    return hashlib.sha256(f"{brief}\0{json.dumps(info, sort_keys=True)}".encode()).hexdigest()


# 역할 정의

@dataclass(frozen=True)
class Role:
    name: str
    body: str
    codex_model: str
    codex_sandbox: str


def roles() -> list[str]:
    return sorted(path.stem for path in AGENTS.glob("*.md"))


def load_role(name: str) -> Role:
    """agents/<역할>.md를 읽고, 역할 이름과 상관없이 모든 역할에 같은 규칙을 확인한다."""
    if name not in roles():
        raise AgError(f"역할 파일이 없다: {AGENTS / name}.md (있는 역할: {', '.join(roles())})")
    path = AGENTS / f"{name}.md"
    parts = path.read_text(encoding="utf-8").split("---", 2)
    if len(parts) != 3 or parts[0].strip():
        raise AgError(f"{path}: frontmatter 형식이 아니다")
    metadata: dict[str, str] = {}
    for line in parts[1].strip().splitlines():
        key, separator, value = line.partition(":")
        if not separator:
            raise AgError(f"{path}: 메타데이터 줄 형식이 아니다: {line}")
        metadata[key.strip()] = value.strip()

    disallowed = {tool.strip() for tool in metadata.get("disallowedTools", "").split(",") if tool.strip()}
    if metadata.get("name") != name:
        raise AgError(f"{path}: name이 파일 이름({name})과 다르다")
    if not metadata.get("description"):
        raise AgError(f"{path}: description이 없다")
    if "Agent" not in disallowed:
        raise AgError(f"{path}: disallowedTools에 Agent가 있어야 한다 (역할은 다른 에이전트를 부르지 않는다)")
    if "tools" in metadata:
        raise AgError(f"{path}: tools 허용 목록은 쓰지 않는다")
    if metadata.get("codex-sandbox") not in CODEX_SANDBOXES:
        raise AgError(f"{path}: codex-sandbox는 {' 또는 '.join(CODEX_SANDBOXES)}여야 한다")
    if not metadata.get("codex-model"):
        raise AgError(f"{path}: codex-model이 없다")
    return Role(name, parts[2].strip(), metadata["codex-model"], metadata["codex-sandbox"])
