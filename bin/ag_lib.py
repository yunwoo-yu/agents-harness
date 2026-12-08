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
# 실행 기록은 사용자 상태 폴더에 둔다. 같은 머신의 다른 사용자와 섞이지 않게 0700으로 만든다.
STATE = Path(os.environ.get("AG_STATE_HOME") or Path(os.environ.get("XDG_STATE_HOME", Path.home() / ".local" / "state")) / "agents-harness")
RUNS = STATE / "runs"
MANIFESTS = Path(os.environ.get("AG_FINGERPRINT_DIR", str(STATE / "fingerprints")))
GIT_ENV = {**os.environ, "GIT_OPTIONAL_LOCKS": "0"}
TOOLS = ("claude", "codex")
INFO_KEYS = {"name", "isolated", "path", "commit", "tree_hash"}

# ag 명령이 여는 역할. 역할 설정(모델, 권한, Codex 샌드박스)은 agents/<역할>.md frontmatter에만 둔다.
COMMAND_ROLES = {"plan": "supervisor", "code": "implementer", "check": "evaluator"}
# 역할 세션에 허용하는 Codex 샌드박스. danger-full-access로는 열지 않는다.
CODEX_SANDBOXES = ("read-only", "workspace-write")
# 작업자 세션에 도구 이름을 남겨, 평가자가 같은 도구인지 스스로 알 수 있게 한다.
TOOL_ENV = "AG_WORKER_TOOL"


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
    """HEAD, 추적 파일 변경, 무시되지 않은 미추적 파일을 해시 하나로 만들고 해시별 파일 목록을 남긴다(쓸 수 없으면 건너뛴다).

    해시는 파일 내용과 모드만 본다. stage 여부(추적 변경 T / 미추적 U)는 세션 사이에 바뀌어도 같은 상태이므로
    해시 입력에서 빼고, 바뀐 경로 분류에만 쓴다.
    """
    data = manifest(Path(git(directory, "rev-parse", "--show-toplevel")))
    stable = {"head": data["head"], "entries": {path: entry[1:] for path, entry in data["entries"].items()}}
    text = json.dumps(data, sort_keys=True)
    value = hashlib.sha256(json.dumps(stable, sort_keys=True).encode()).hexdigest()[:40]
    saved = MANIFESTS / value
    try:
        ensure_dir(MANIFESTS)
        # 파일 이름이 내용의 해시라 이미 있으면 같은 내용이다.
        if not saved.exists():
            write_private(saved, text)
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
        if path in before and path in after and before[path][1:] == after[path][1:]:
            # 모드와 내용이 같다. stage 여부만 다른 경우도 여기에 온다.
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


ANNOTATION = re.compile(r"\s+[(\[]\s*(?:신규|새 파일|수정|삭제|new|added|modified|deleted)\s*[)\]]\s*$", re.I)
EMPTY_ITEM = {"없음", "없슴", "-", "none", "n/a"}


def file_list(text: str) -> list[str]:
    """보고서 `## 변경 파일`의 항목을 경로로 읽는다. `-`·`*`·`+` 불릿과 백틱, `(신규)` 같은 꼬리표를 받아준다."""
    block = section(text, "변경 파일") or ""
    paths: list[str] = []
    for line in block.splitlines():
        match = re.match(r"^\s*[-*+]\s+(.*)$", line)
        if not match:
            continue
        item = ANNOTATION.sub("", match.group(1).strip()).strip().strip("`").strip()
        if not item or item.lower() in EMPTY_ITEM or item in paths:
            continue
        if item.startswith("/") or ".." in Path(item).parts:
            raise AgError(f"보고서의 변경 파일은 저장소 안 상대 경로여야 한다: {item}")
        paths.append(item)
    return paths


# 실행 폴더: <상태 폴더>/runs/<저장소 키>/<작업 이름>/{brief.md, report.md, info.json, ...}
# 같은 작업 이름을 쓰는 다른 저장소(또는 다른 사람)와 섞이지 않게 저장소별로 나눈다.

def repo_root(directory: Path) -> Path:
    return Path(git(directory, "rev-parse", "--show-toplevel"))


def repo_identity(directory: Path) -> Path:
    """저장소 하나를 가리키는 경로. 연결된 워크트리에서 불러도 같은 저장소로 본다."""
    common = Path(git(directory, "rev-parse", "--path-format=absolute", "--git-common-dir"))
    return common.parent if common.name == ".git" else common


def repo_key(directory: Path) -> str:
    """저장소 경로에서 만든 폴더 이름. `<저장소 이름>-<경로 해시 8자>`라 읽기도 쉽고 충돌도 없다."""
    root = repo_identity(directory).resolve()
    slug = re.sub(r"[^A-Za-z0-9._-]+", "-", root.name).strip("-.")[:32] or "repo"
    return f"{slug}-{hashlib.sha256(os.fsencode(str(root))).hexdigest()[:8]}"


def runs_root(directory: Path) -> Path:
    return RUNS / repo_key(directory)


def run_dir(name: str, directory: Path) -> Path:
    if not re.fullmatch(r"\w[\w.-]*", name):
        raise AgError(f"작업 이름에는 글자, 숫자, `-`, `.`, `_`만 쓴다: {name}")
    return runs_root(directory) / name


def eval_path(work: Path) -> Path:
    return work.with_name(f"{work.name}-eval")


def read_json(path: Path) -> dict | None:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) else None


def write_json(path: Path, data: dict) -> None:
    write_private(path, json.dumps(data, ensure_ascii=False, indent=2) + "\n")


def ensure_dir(path: Path) -> Path:
    path.mkdir(parents=True, exist_ok=True, mode=0o700)
    try:
        path.chmod(0o700)
    except OSError:
        pass
    return path


def write_private(path: Path, text: str) -> None:
    """지시서·보고서·평가에는 저장소 내용이 들어간다. 같은 머신의 다른 사용자가 읽지 못하게 0600으로 쓴다."""
    ensure_dir(path.parent)
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as file:
        file.write(text)


def record_info(name: str, isolated: bool, directory: Path, tool: str | None = None) -> tuple[Path, dict]:
    """작업 경로, 커밋, 트리 해시를 직접 계산해 실행 폴더의 info.json에 남긴다."""
    root = repo_root(directory)
    folder = run_dir(name, root)
    tree_hash, data = snapshot(root)
    if isolated and data["entries"]:
        raise AgError("격리 작업인데 커밋 안 된 변경이 있다. 모두 커밋한 뒤 다시 실행한다.")
    info = {
        "name": name,
        "isolated": isolated,
        "path": str(root),
        "commit": head_of(root) if isolated else None,
        "tree_hash": tree_hash,
        "repo": repo_key(root),
    }
    if tool:
        info["tool"] = tool
    ensure_dir(folder)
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
