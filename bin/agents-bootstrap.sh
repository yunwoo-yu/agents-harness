#!/usr/bin/env bash
# 새 머신에 이 하네스를 재현한다. 멱등: 몇 번을 돌려도 안전하다.
#
#   git clone git@github.com:yunwoo-yu/agents-harness.git ~/.agents && bash ~/.agents/bin/agents-bootstrap.sh
#
#   --dry-run     무엇을 할지만 출력
#   --skip-deps   외부 의존성 설치를 건너뛰고 배선(링크/설정)만 한다
#
# 설치 목록은 ~/.agents/manifest.json 이 단일 선언이다. 여기에 하드코딩하지 말 것.
set -uo pipefail

AGENTS_HOME="${AGENTS_HOME:-$HOME/.agents}"
MANIFEST="$AGENTS_HOME/manifest.json"
DRY=0; SKIP_DEPS=0
for a in "$@"; do
  case "$a" in
    --dry-run)   DRY=1 ;;
    --skip-deps) SKIP_DEPS=1 ;;
    *) echo "알 수 없는 옵션: $a" >&2; exit 2 ;;
  esac
done

hdr() { printf '\n\033[1m%s\033[0m\n' "$*"; }
ok()  { printf '  \033[32m✓\033[0m %s\n' "$*"; }
sk()  { printf '  \033[90m·\033[0m %s\n' "$*"; }
wr()  { printf '  \033[33m!\033[0m %s\n' "$*"; }
er()  { printf '  \033[31m✗\033[0m %s\n' "$*"; }
run() { if [ "$DRY" = 1 ]; then printf '  \033[90m[dry] %s\033[0m\n' "$*"; else "$@"; fi; }

[ -f "$MANIFEST" ] || { er "manifest.json 없음: $MANIFEST"; exit 1; }
command -v python3 >/dev/null 2>&1 || { er "python3 필요 (manifest 파싱)"; exit 1; }

q() { python3 -c "
import json,sys
m=json.load(open('$MANIFEST'))
$1" 2>/dev/null; }

hdr "1. 외부 CLI 의존성"
if [ "$SKIP_DEPS" = 1 ]; then
  sk "--skip-deps 지정됨"
else
  # brew
  if command -v brew >/dev/null 2>&1; then
    q "
for e in m.get('brew',[]): print(e['formula'], e['bin'] or '')" | while read -r formula bin; do
      [ -z "$formula" ] && continue
      if [ -n "$bin" ] && command -v "$bin" >/dev/null 2>&1; then ok "brew $formula (이미 있음)"
      else wr "brew install $formula"; run brew install "$formula"; fi
    done
  else
    wr "Homebrew 없음 — brew 의존성(rtk, jq)을 수동 설치할 것"
  fi

  # npm -g
  if command -v npm >/dev/null 2>&1; then
    q "
for e in m.get('npmGlobal',[]): print(e['pkg'], e['bin'] or '-', e.get('postInstall') or '-')" | while read -r pkg bin post; do
      [ -z "$pkg" ] && continue
      if [ "$bin" != "-" ] && command -v "$bin" >/dev/null 2>&1; then ok "npm -g $pkg (이미 있음)"
      else
        wr "npm i -g $pkg"; run npm install -g "$pkg" >/dev/null 2>&1
        [ "$post" != "-" ] && { wr "post: $post"; run sh -c "$post"; }
      fi
    done
  else
    er "npm 없음 — Node 를 먼저 설치할 것"
  fi

  # go install
  if command -v go >/dev/null 2>&1; then
    GOBIN="$(go env GOPATH)/bin"
    q "
for e in m.get('goInstall',[]): print(e['pkg'], e['bin'] or '-')" | while read -r pkg bin; do
      [ -z "$pkg" ] && continue
      if [ "$bin" != "-" ] && [ -x "$GOBIN/$bin" ]; then ok "go $bin (이미 있음)"
      else wr "go install $pkg"; run go install "$pkg"; fi
    done
  else
    wr "Go 툴체인 없음 — gopls 건너뜀 (Go 작업 안 하면 무시해도 된다)"
  fi
fi

hdr "1b. 셸 환경 (~/.zshenv)"
# 에이전트 툴은 비대화형 셸을 쓴다. .zshrc 에 둔 PATH 는 에이전트에게 보이지 않으므로
# 하네스가 .zshenv 의 관리 블록을 소유한다. 마커 밖의 사용자 내용은 건드리지 않는다.
ZSHENV="$HOME/.zshenv"
BLOCK_SRC="$AGENTS_HOME/templates/zshenv-block.sh"
BEGIN="# >>> agents-harness >>>"
END="# <<< agents-harness <<<"
if [ ! -f "$BLOCK_SRC" ]; then
  er "템플릿 없음: $BLOCK_SRC"
elif [ "$DRY" = 1 ]; then
  sk "[dry] ~/.zshenv 관리 블록 주입"
else
  AGENTS_BLOCK_SRC="$BLOCK_SRC" AGENTS_ZSHENV="$ZSHENV" \
  AGENTS_BEGIN="$BEGIN" AGENTS_END="$END" python3 <<'PY'
import os, pathlib, re
src   = pathlib.Path(os.environ["AGENTS_BLOCK_SRC"]).read_text()
dst   = pathlib.Path(os.environ["AGENTS_ZSHENV"])
begin, end = os.environ["AGENTS_BEGIN"], os.environ["AGENTS_END"]
block = f"{begin}\n{src.rstrip()}\n{end}\n"
cur   = dst.read_text() if dst.exists() else ""
pat   = re.compile(re.escape(begin) + r".*?" + re.escape(end) + r"\n?", re.S)
if pat.search(cur):
    new = pat.sub(block, cur)
    msg = "관리 블록 갱신" if new != cur else "변경 없음"
else:
    new = (cur.rstrip() + "\n\n" if cur.strip() else "") + block
    msg = "관리 블록 추가"
if new != cur:
    dst.write_text(new)
print(f"  \033[32m✓\033[0m ~/.zshenv {msg}")
PY
fi

hdr "2. 스킬·지시문 배선"
run bash "$AGENTS_HOME/bin/agents-link.sh"

hdr "3. Claude Code 글로벌 지시문"
CM="$HOME/.claude/CLAUDE.md"
if [ -f "$CM" ]; then
  if grep -qE '^@(~|\$HOME|/Users/[^/]+)/\.agents/AGENTS\.md' "$CM"; then
    ok "CLAUDE.md 가 이미 공통 AGENTS.md 를 import"
  else
    wr "CLAUDE.md 가 있으나 공통 지시문을 import 하지 않는다. 첫 줄에 아래를 추가할 것:"
    printf '        @~/.agents/AGENTS.md\n'
  fi
else
  wr "CLAUDE.md 생성 (템플릿에서)"
  run mkdir -p "$HOME/.claude"
  run cp "$AGENTS_HOME/templates/claude-CLAUDE.md" "$CM"
fi

hdr "4. Claude Code 설정 병합"
if [ "$DRY" = 1 ]; then
  sk "[dry] settings.json 에 hooks/env 병합"
else
  AGENTS_HOME="$AGENTS_HOME" python3 <<'PY'
import json, os, pathlib, shutil, datetime
home = pathlib.Path.home()
agents = os.environ["AGENTS_HOME"]
tpl_path = pathlib.Path(agents) / "templates/claude-settings.json"
dst = home / ".claude/settings.json"
raw = tpl_path.read_text().replace("{{AGENTS_HOME}}", agents)
tpl = json.loads(raw); tpl.pop("_comment", None)

cur = {}
if dst.exists():
    cur = json.loads(dst.read_text())
    shutil.copy(dst, dst.with_suffix(f".json.bak-{datetime.date.today():%Y%m%d}"))
else:
    dst.parent.mkdir(parents=True, exist_ok=True)

changed = []
# hooks: 하네스가 소유하는 이벤트만 교체. 그 외 이벤트는 머신 로컬 설정이므로 보존한다.
cur.setdefault("hooks", {})
for event, spec in tpl["hooks"].items():
    if cur["hooks"].get(event) != spec:
        cur["hooks"][event] = spec; changed.append(f"hooks.{event}")
# env: 키 단위 병합 (다른 키 보존)
cur.setdefault("env", {})
for k, v in tpl["env"].items():
    if cur["env"].get(k) != v:
        cur["env"][k] = v; changed.append(f"env.{k}")

# permissions.allow: 합집합. 머신에서 추가한 항목을 지우지 않는다.
# 순서는 안정적으로 유지한다 (템플릿 순서 우선, 그 뒤 머신 로컬 추가분).
tpl_allow = tpl.get("permissions", {}).get("allow", [])
if tpl_allow:
    cur.setdefault("permissions", {})
    have = cur["permissions"].get("allow", [])
    merged = tpl_allow + [x for x in have if x not in tpl_allow]
    if merged != have:
        cur["permissions"]["allow"] = merged
        added = [x for x in tpl_allow if x not in have]
        changed.append(f"permissions.allow(+{len(added)})")

dst.write_text(json.dumps(cur, indent=2, ensure_ascii=False) + "\n")
print("  \033[32m✓\033[0m settings.json " + ("갱신: " + ", ".join(changed) if changed else "변경 없음"))
PY
fi

hdr "5. Claude Code 플러그인"
if command -v claude >/dev/null 2>&1; then
  inst="$(claude plugin list 2>/dev/null)"
  q "
for e in m.get('claudePlugins',[]): print(e['name'])" | while read -r p; do
    [ -z "$p" ] && continue
    if printf '%s\n' "$inst" | grep -q "^  ❯ $p@"; then ok "plugin $p (이미 있음)"
    else wr "install $p"; run claude plugin install "$p@claude-plugins-official"; fi
  done
else
  wr "claude CLI 없음 — 플러그인 건너뜀"
fi

hdr "6. Codex MCP"
if command -v codex >/dev/null 2>&1; then
  have="$(codex mcp list 2>/dev/null)"
  q "
for e in m.get('codexMcp',[]): print(e['name'], *e['command'])" | while read -r name cmd; do
    [ -z "$name" ] && continue
    if printf '%s\n' "$have" | grep -q "^$name "; then ok "mcp $name (이미 있음)"
    else wr "codex mcp add $name"; run sh -c "codex mcp add $name -- $cmd"; fi
  done
else
  wr "codex CLI 없음 — MCP 건너뜀"
fi

hdr "7. 검증"
if [ "$DRY" = 1 ]; then sk "[dry] agents-doctor.sh"
else bash "$AGENTS_HOME/bin/agents-doctor.sh"; fi
