#!/usr/bin/env bash
# rtk PreToolUse 훅이 실제로 발동하는지 확인한다.
# 훅은 Claude Code 재시작 후에야 새 설정으로 뜨고, 실패해도 조용히 넘어가므로
# "명령 카운트가 늘었는가" 로만 확인할 수 있다.
#
#   agents-verify-hook.sh --baseline   재시작 직전에 실행. 현재 카운트를 저장
#   agents-verify-hook.sh              재시작 후 실행. 늘었는지 비교
set -uo pipefail

STATE="${XDG_STATE_HOME:-$HOME/.local/state}/agents-hook-baseline"
count() { rtk gain 2>/dev/null | awk '/Total commands:/ {print $3}'; }

command -v rtk >/dev/null 2>&1 || { printf '\033[31m✗\033[0m rtk 없음\n'; exit 1; }
cur="$(count)"
[ -n "$cur" ] || { printf '\033[31m✗\033[0m rtk gain 파싱 실패\n'; exit 1; }

if [ "${1:-}" = "--baseline" ]; then
  mkdir -p "$(dirname "$STATE")"
  printf '%s\n' "$cur" > "$STATE"
  echo "기준선 저장: $cur"
  cat <<'EOF'

다음 순서로 확인한다:
  1. Claude Code 를 완전히 종료했다가 다시 켠다
  2. 새 세션에서 아무 Bash 명령이나 시키기 (예: "git status 실행해줘")
  3. bash ~/.agents/bin/agents-verify-hook.sh
EOF
  exit 0
fi

if [ ! -f "$STATE" ]; then
  echo "기준선 없음 — 먼저 --baseline 으로 실행할 것 (현재 카운트: $cur)"; exit 1
fi
base="$(cat "$STATE")"
delta=$((cur - base))
printf '기준선 %s -> 현재 %s (증가 %s)\n' "$base" "$cur" "$delta"
if [ "$delta" -gt 0 ]; then
  printf '\033[32m✓\033[0m 훅 정상 발동. bare `rtk hook claude` 가 PATH 에서 잘 해석된다\n'
  rtk gain 2>&1 | grep -iE 'warn|outdated' && printf '\033[33m!\033[0m 위 경고 확인 필요\n' || printf '\033[32m✓\033[0m rtk 자기진단도 정상\n'
else
  printf '\033[31m✗\033[0m 카운트가 안 늘었다. 훅이 발동하지 않는다.\n'
  cat <<'EOF'
   원인은 대개 훅 실행 환경의 PATH 에 rtk 가 없는 것이다. 되돌리려면
   ~/.claude/settings.json 의 PreToolUse 커맨드를 절대경로로:
       "command": "'"$(command -v rtk)"' hook claude"
   그리고 ~/.agents/templates/claude-settings.json 도 같이 되돌릴 것.
EOF
  exit 1
fi
