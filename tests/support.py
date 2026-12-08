"""테스트 공용 도구: 임시 저장소, 평가자 스텁, ag 실행."""

from pathlib import Path
import os
import subprocess
import sys
import tempfile


REPO = Path(__file__).resolve().parents[1]
BIN = REPO / "bin"
sys.path.insert(0, str(BIN))

BASE = Path(tempfile.mkdtemp(prefix="ag-tests-"))
STUBS = BASE / "stubs"
STATE = BASE / "state"
STUBS.mkdir()

# ag_lib은 import 시점에 상태 폴더를 정한다. import 전에 테스트용 폴더로 바꾼다.
os.environ["AG_STATE_HOME"] = str(STATE)

import ag_lib as lib  # noqa: E402

CLAUDE_STUB = """#!/usr/bin/env python3
import os, sys
prompt = sys.stdin.read()
record = os.environ.get("AG_STUB_RECORD")
if record:
    with open(record, "a", encoding="utf-8") as file:
        file.write(f"claude {len(prompt)} {' '.join(sys.argv[1:])}\\n")
if os.environ.get("AG_STUB_FAIL"):
    sys.exit(3)
if os.environ.get("AG_STUB_TOUCH"):
    with open(os.environ["AG_STUB_TOUCH"], "w", encoding="utf-8") as file:
        file.write("평가자가 만든 파일")
verdict = os.environ.get("AG_STUB_VERDICT", "합격")
print(f"## 판정\\n{verdict} — 스텁 평가\\n\\n## 완료 조건\\n- 조건: 충족 — 스텁\\n")
"""

CODEX_STUB = """#!/usr/bin/env python3
import os, sys
args = sys.argv[1:]
prompt = sys.stdin.read() if args and args[-1] == "-" else ""
record = os.environ.get("AG_STUB_RECORD")
if record:
    with open(record, "a", encoding="utf-8") as file:
        file.write(f"codex {len(prompt)} {' '.join(args)}\\n")
if os.environ.get("AG_STUB_FAIL"):
    sys.exit(3)
verdict = os.environ.get("AG_STUB_VERDICT", "합격")
text = f"## 판정\\n{verdict} — 스텁 평가\\n"
if "-o" in args:
    with open(args[args.index("-o") + 1], "w", encoding="utf-8") as file:
        file.write(text)
else:
    print(text)
"""

EDITOR_STUB = """#!/bin/sh
printf '테스트 커밋\\n' > "$1"
"""


def _write_stub(name: str, text: str) -> None:
    path = STUBS / name
    path.write_text(text, encoding="utf-8")
    path.chmod(0o755)


_write_stub("claude", CLAUDE_STUB)
_write_stub("codex", CODEX_STUB)
_write_stub("editor", EDITOR_STUB)
os.environ["GIT_EDITOR"] = str(STUBS / "editor")
os.environ["GIT_AUTHOR_NAME"] = "테스트"
os.environ["GIT_AUTHOR_EMAIL"] = "test@example.com"
os.environ["GIT_COMMITTER_NAME"] = "테스트"
os.environ["GIT_COMMITTER_EMAIL"] = "test@example.com"
os.environ["PATH"] = f"{STUBS}{os.pathsep}{os.environ['PATH']}"


def git(root: Path, *args: str, check: bool = True) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["git", "-C", str(root), "-c", "user.name=테스트", "-c", "user.email=test@example.com", *args],
        capture_output=True, text=True, check=check,
    )


def new_repo(name: str = "demo") -> Path:
    """기본 파일 하나를 커밋한 임시 저장소."""
    root = Path(tempfile.mkdtemp(dir=BASE, prefix="w-")) / name
    root.mkdir(parents=True)
    git(root, "init", "-q", "-b", "main")
    (root / "base.txt").write_text("base\n", encoding="utf-8")
    git(root, "add", "base.txt")
    git(root, "commit", "-q", "-m", "init")
    return root


def commit(root: Path, message: str = "작업") -> None:
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", message)


def run_ag(root: Path, *args: str, input: str | None = None, env: dict | None = None) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(BIN / "ag"), *args],
        cwd=root, input=input, capture_output=True, text=True,
        env={**os.environ, **(env or {})},
    )


BRIEF = """## 작업 지시서
- 작업 이름: {name}
- 목표: c.txt에 한 줄을 더한다
- 범위: c.txt만
- 완료 조건: c.txt에 `hi`가 있다
- 시작 상태: HEAD
- 실행 방식: 같은 트리
- 필수 확인: 없음
"""

REPORT = """## 결과
완료

{info}

## 변경 파일
- c.txt

## 검증
- 없음

## 남은 일
- 없음
"""


def folder_of(root: Path, name: str) -> Path:
    return lib.run_dir(name, root)


def report(root: Path, name: str = "fix", isolated: bool = False, info_text: str | None = None) -> Path:
    """작업자가 보고 직전에 하는 일: ag report + brief.md/report.md 저장."""
    result = run_ag(root, "report", name, *(["--isolated"] if isolated else []))
    assert result.returncode == 0, result.stderr
    folder = folder_of(root, name)
    (folder / "brief.md").write_text(BRIEF.format(name=name), encoding="utf-8")
    (folder / "report.md").write_text(REPORT.format(info=info_text or result.stdout.strip()), encoding="utf-8")
    return folder


def check(root: Path, name: str = "fix", tool: str = "claude", extra: tuple = (), env: dict | None = None) -> subprocess.CompletedProcess:
    return run_ag(root, "check", tool, *extra, env=env)


def finish(root: Path, *args: str, input: str = "y\n") -> subprocess.CompletedProcess:
    return run_ag(root, "finish", *args, input=input)
