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
TALLY="$(mktemp -t agents-doctor)"
trap 'rm -f "$TALLY"' EXIT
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
  # `rtk init -g` 는 CLAUDE.md 에 @RTK.md 를 덧붙이고 ~/.claude/RTK.md 를 재생성한다.
  # 하네스는 rules/rtk.md 를 이미 import 하므로 같은 내용이 두 번 로드된다 — 재발하는 회귀다.
  if grep -q '^@RTK\.md' "$CM"; then
    note "CLAUDE.md 에 @RTK.md 중복 import (rtk init -g 가 다시 붙였다) — 해당 줄 삭제"
  else
    ok "rtk 문서 import 중복 없음"
  fi
  [ -f "$HOME/.claude/RTK.md" ] && note "~/.claude/RTK.md 재생성됨 — rules/rtk.md 와 중복이니 삭제"
else
  bad "없음: $CM"
fi

# rtk 훅은 bare 형태여야 한다. 절대경로면 rtk 자기진단이 '훅 없음' 으로 오판하고 머신 종속이 된다.
if [ -f "$HOME/.claude/settings.json" ]; then
  rtkcmd=$(python3 -c "
import json,os
try:
    d=json.load(open(os.path.expanduser('~/.claude/settings.json')))
    for s in d.get('hooks',{}).get('PreToolUse',[]):
        for h in s.get('hooks',[]):
            if 'rtk hook' in h.get('command',''): print(h['command'])
except Exception: pass" 2>/dev/null)
  case "$rtkcmd" in
    "rtk hook claude") ok "rtk 훅: bare 형태" ;;
    "")                note "rtk PreToolUse 훅 없음 — agents-bootstrap.sh 실행" ;;
    *)                 note "rtk 훅이 절대경로다 ('$rtkcmd') — 'rtk hook claude' 로 바꿀 것 (머신 종속 + rtk 자기진단 오판)" ;;
  esac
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

hdr "6. 외부 의존성 (manifest.json 기준)"
MANIFEST="$AGENTS_HOME/manifest.json"
if [ ! -f "$MANIFEST" ]; then
  bad "manifest.json 없음 — 의존성 검증 불가"
else
  mq() { python3 -c "
import json,sys
m=json.load(open('$MANIFEST'))
$1" 2>/dev/null; }

  # CLI 바이너리 (brew + npm + go 전부 동일하게 'PATH 에 있는가'로 검사)
  mq "
for g in ('brew','npmGlobal','goInstall'):
    for e in m.get(g,[]):
        b=e.get('bin')
        if b: print(g, b, e.get('formula') or e.get('pkg'))" | while read -r grp bin pkg; do
    [ -z "$bin" ] && continue
    if command -v "$bin" >/dev/null 2>&1; then
      printf '  \033[32m✓\033[0m %s\n' "bin: $bin"
    else
      printf '  \033[31m✗\033[0m %s\n' "bin 없음: $bin ($grp: $pkg) — agents-bootstrap.sh 실행"
      echo "FAIL" >> "$TALLY"
    fi
  done

  # agent-browser 는 스킬 본문을 서빙하므로 버전 신선도까지 본다
  if command -v agent-browser >/dev/null 2>&1; then
    cur=$(agent-browser --version 2>/dev/null | awk '{print $NF}')
    latest=$(npm view agent-browser version 2>/dev/null)
    if [ -n "$latest" ] && [ "$cur" != "$latest" ]; then
      note "agent-browser $cur (최신 $latest) — npm i -g agent-browser@latest"
    else
      ok "agent-browser $cur"
    fi
  fi

  if command -v claude >/dev/null 2>&1; then
    inst=$(claude plugin list 2>/dev/null)
    for p in $(mq "
for e in m.get('claudePlugins',[]): print(e['name'])"); do
      st=$(printf '%s\n' "$inst" | grep -A4 "^  ❯ $p@" | grep -m1 'Status:')
      case "$st" in
        *enabled*)  ok "plugin: $p" ;;
        *disabled*) note "plugin 비활성: $p — claude plugin enable $p@claude-plugins-official" ;;
        *)          note "plugin 미설치: $p — claude plugin install $p@claude-plugins-official" ;;
      esac
    done

    # manifest 의 claudeEnv 가 settings.json 에 반영돼 있는가
    mq "
for k,v in m.get('claudeEnv',{}).items(): print(k,v)" | while read -r k v; do
      [ -z "$k" ] && continue
      have=$(python3 -c "
import json,os
f=os.path.expanduser('~/.claude/settings.json')
try: print(json.load(open(f)).get('env',{}).get('$k',''))
except Exception: print('')" 2>/dev/null)
      if [ "$have" = "$v" ]; then printf '  \033[32m✓\033[0m %s\n' "env: $k=$v"
      else printf '  \033[33m!\033[0m %s\n' "env 불일치: $k (기대 $v, 실제 '${have:-없음}') — agents-bootstrap.sh 실행"; fi
    done
  fi

  # 하네스가 소유한 훅 스크립트가 실행 가능한가
  for h in "$AGENTS_HOME"/hooks/*.sh; do
    [ -e "$h" ] || continue
    [ -x "$h" ] && ok "hook: $(basename "$h")" || bad "hook 실행권한 없음: $h — chmod +x"
  done

  if command -v codex >/dev/null 2>&1; then
    have=$(codex mcp list 2>/dev/null)
    for n in $(mq "
for e in m.get('codexMcp',[]): print(e['name'])"); do
      printf '%s\n' "$have" | grep -q "^$n " && ok "codex mcp: $n" || note "codex mcp 미등록: $n — agents-bootstrap.sh 실행"
    done
  fi
fi

hdr "결과"
# grep -c 는 매치가 없으면 0 을 출력하고 exit 1 이라, || echo 0 을 붙이면 "0\n0" 이 된다
sub=$(grep -c FAIL "$TALLY" 2>/dev/null); sub=${sub:-0}
fail=$((fail + sub))
if [ "$fail" -gt 0 ]; then printf '  \033[31m실패 %d건\033[0m, 경고 %d건\n\n' "$fail" "$warn"; exit 1; fi
printf '  \033[32m정상\033[0m (경고 %d건)\n\n' "$warn"
