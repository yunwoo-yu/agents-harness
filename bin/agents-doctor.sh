#!/usr/bin/env bash
# 하네스 무결성 검증. 실패가 있으면 exit 1.
# macOS 기본 bash 3.2 + BSD coreutils 호환 (mapfile / readlink -f 미사용).
#
#   agents-doctor.sh
#
# 검사 항목
#   1. 단일 원천 파일/디렉토리 존재
#   2. 스킬마다 SKILL.md 와 name/description 프론트매터
#   3. 각 툴의 스킬이 ~/.agents/skills 로의 심볼릭 링크인가 (사본 = drift 위험)
#   4. 지시문 배선 (CLAUDE.md import, ~/.codex/AGENTS.md 링크)
#   5. 끊긴 심볼릭 링크 전수 검사
set -uo pipefail

AGENTS_HOME="${AGENTS_HOME:-$HOME/.agents}"
fail=0; warn=0
ok()   { printf '  \033[32m✓\033[0m %s\n' "$*"; }
bad()  { printf '  \033[31m✗\033[0m %s\n' "$*"; fail=$((fail+1)); }
note() { printf '  \033[33m!\033[0m %s\n' "$*"; warn=$((warn+1)); }
hdr()  { printf '\n\033[1m%s\033[0m\n' "$*"; }

# 심볼릭 링크를 실제 경로로 해석 (상대/절대 링크 모두). 실패 시 빈 문자열.
resolve() {
  if [ -d "$1" ]; then (cd "$1" 2>/dev/null && pwd -P)
  elif [ -e "$1" ]; then
    d=$(cd "$(dirname "$1")" 2>/dev/null && pwd -P) || return
    t=$(readlink "$1" 2>/dev/null) || { printf '%s/%s\n' "$d" "$(basename "$1")"; return; }
    case "$t" in
      /*) printf '%s\n' "$t" ;;
      *)  (cd "$d" && cd "$(dirname "$t")" 2>/dev/null && printf '%s/%s\n' "$(pwd -P)" "$(basename "$t")") ;;
    esac
  fi
}

hdr "1. 단일 원천"
for p in "$AGENTS_HOME/AGENTS.md" "$AGENTS_HOME/skills" "$AGENTS_HOME/rules" "$AGENTS_HOME/bin"; do
  [ -e "$p" ] && ok "${p#$HOME/}" || bad "없음: $p"
done

SRC_SKILLS=""
for d in "$AGENTS_HOME"/skills/*/; do
  [ -d "$d" ] || continue
  SRC_SKILLS="$SRC_SKILLS $(basename "$d")"
done
SRC_SKILLS="${SRC_SKILLS# }"

n=0; for s in $SRC_SKILLS; do n=$((n+1)); done
hdr "2. 스킬 원천 (${n}개)"
for s in $SRC_SKILLS; do
  f="$AGENTS_HOME/skills/$s/SKILL.md"
  if [ ! -f "$f" ]; then bad "$s: SKILL.md 없음"; continue; fi
  e=0
  head -20 "$f" | grep -q '^name:'        || { bad "$s: 프론트매터 name: 없음"; e=1; }
  head -20 "$f" | grep -q '^description:' || { bad "$s: 프론트매터 description: 없음"; e=1; }
  [ "$e" = 0 ] && ok "$s"
done

check_tool() {
  label="$1"; dir="$2"; reserved="${3:-}"
  hdr "3. $label — ${dir#$HOME/}"
  if [ ! -d "$dir" ]; then note "디렉토리 없음 (툴 미설치?)"; return; fi
  for s in $SRC_SKILLS; do
    d="$dir/$s"
    if [ -L "$d" ]; then
      if [ -e "$d" ]; then
        tgt=$(resolve "$d")
        if [ "$tgt" = "$AGENTS_HOME/skills/$s" ]; then ok "$s (링크)"
        else bad "$s: 다른 곳을 가리킴 -> ${tgt:-?}"; fi
      else
        bad "$s: 끊긴 링크"
      fi
    elif [ -d "$d" ]; then
      bad "$s: 심볼릭 링크가 아닌 사본. drift 위험 — agents-link.sh 실행"
    else
      bad "$s: 링크 누락 — agents-link.sh 실행"
    fi
  done
  for extra in "$dir"/* "$dir"/.[!.]*; do
    [ -e "$extra" ] || continue
    nm=$(basename "$extra")
    [ -n "$reserved" ] && [ "$nm" = "$reserved" ] && continue
    found=0
    for s in $SRC_SKILLS; do [ "$s" = "$nm" ] && found=1; done
    [ "$found" = 0 ] && note "$nm: 원천에 없음 (툴 로컬 스킬)"
  done
}
check_tool "Claude Code" "$HOME/.claude/skills"
check_tool "Codex"       "$HOME/.codex/skills" ".system"

hdr "4. 지시문 배선"
CM="$HOME/.claude/CLAUDE.md"
if [ -f "$CM" ]; then
  if grep -qE '^@(~|\$HOME|/Users/[^/]+)/\.agents/AGENTS\.md' "$CM"; then
    ok "CLAUDE.md 가 공통 AGENTS.md 를 import"
  else
    bad "CLAUDE.md 에 '@~/.agents/AGENTS.md' import 없음"
  fi
else
  bad "없음: $CM"
fi
CA="$HOME/.codex/AGENTS.md"
if [ -L "$CA" ] && [ -e "$CA" ]; then
  [ "$(resolve "$CA")" = "$AGENTS_HOME/AGENTS.md" ] \
    && ok "~/.codex/AGENTS.md -> ~/.agents/AGENTS.md" \
    || bad "~/.codex/AGENTS.md 가 엉뚱한 곳을 가리킴"
elif [ -e "$CA" ]; then bad "~/.codex/AGENTS.md 가 사본이다 — agents-link.sh 실행"
elif [ -d "$HOME/.codex" ]; then bad "~/.codex/AGENTS.md 없음 — agents-link.sh 실행"
else note "Codex 미설치"; fi

hdr "5. 끊긴 링크 전수 검사"
broken=0
for l in $(find "$HOME/.claude" "$HOME/.codex" "$AGENTS_HOME" -maxdepth 3 -type l -print 2>/dev/null); do
  [ -e "$l" ] || { bad "끊김: $l"; broken=1; }
done
[ "$broken" = 0 ] && ok "끊긴 링크 없음"

hdr "6. 외부 의존성"
if command -v agent-browser >/dev/null 2>&1; then
  cur=$(agent-browser --version 2>/dev/null | awk '{print $NF}')
  latest=$(npm view agent-browser version 2>/dev/null)
  if [ -n "$latest" ] && [ "$cur" != "$latest" ]; then
    note "agent-browser $cur (최신 $latest) — npm i -g agent-browser@latest"
  else
    ok "agent-browser $cur"
  fi
else
  bad "agent-browser CLI 없음 — 스킬이 동작하지 않는다: npm i -g agent-browser && agent-browser install"
fi

if command -v claude >/dev/null 2>&1; then
  inst=$(claude plugin list 2>/dev/null)
  for p in typescript-lsp gopls-lsp frontend-design context7 security-guidance; do
    # 플러그인 블록에서 이름 다음에 나오는 첫 Status 줄을 본다 (설치됐어도 disabled 면 무용)
    st=$(printf '%s\n' "$inst" | grep -A4 "^  ❯ $p@" | grep -m1 'Status:')
    case "$st" in
      *enabled*)  ok "plugin: $p" ;;
      *disabled*) note "plugin 비활성: $p — claude plugin enable $p@claude-plugins-official" ;;
      *)          note "plugin 미설치: $p — claude plugin install $p@claude-plugins-official" ;;
    esac
  done

  # LSP 플러그인은 언어 서버 바이너리가 PATH 에 있어야 동작한다. 없으면 플러그인이 무용지물.
  printf '%s\n' "$inst" | grep -q "^  ❯ typescript-lsp@" && {
    command -v typescript-language-server >/dev/null 2>&1 \
      && ok "lsp bin: typescript-language-server" \
      || bad "typescript-lsp 플러그인은 있으나 서버 없음 — npm i -g typescript-language-server typescript"
  }
  # security-guidance 는 매 턴 도는 Stop diff 리뷰를 꺼둔 상태여야 한다 (커밋/푸시 리뷰는 유지)
  printf '%s\n' "$inst" | grep -q "^  ❯ security-guidance@" && {
    python3 - <<'PY' 2>/dev/null && ok "security-guidance: ENABLE_STOP_REVIEW=0" \
      || note "security-guidance 의 Stop diff 리뷰가 켜져 있다 (매 턴 LLM 호출) — settings.json env 에 ENABLE_STOP_REVIEW=0"
import json,os,sys
f=os.path.expanduser("~/.claude/settings.json")
sys.exit(0 if json.load(open(f)).get("env",{}).get("ENABLE_STOP_REVIEW")=="0" else 1)
PY
  }
  printf '%s\n' "$inst" | grep -q "^  ❯ gopls-lsp@" && {
    command -v gopls >/dev/null 2>&1 \
      && ok "lsp bin: gopls" \
      || bad "gopls-lsp 플러그인은 있으나 서버 없음 — go install golang.org/x/tools/gopls@latest (+ GOPATH/bin 을 PATH 에)"
  }
fi

hdr "결과"
if [ "$fail" -gt 0 ]; then printf '  \033[31m실패 %d건\033[0m, 경고 %d건\n\n' "$fail" "$warn"; exit 1; fi
printf '  \033[32m정상\033[0m (경고 %d건)\n\n' "$warn"
