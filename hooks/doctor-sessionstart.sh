#!/usr/bin/env bash
# SessionStart 훅 — 하네스 무결성이 깨졌을 때만 에이전트에게 알린다.
#
# 왜 필요한가: 링크가 끊기거나 배선이 사라져도 아무 신호가 없어서 조용히 방치된다.
# (gopls PATH 누락이 실제로 그렇게 몇 주간 방치됐다.)
#
# 설계 제약
#   - 정상일 때는 아무것도 출력하지 않는다. 매 세션 도는 자리라 소음이 곧 컨텍스트 비용이다.
#   - --quick 으로 네트워크·외부 CLI 호출을 피한다. 세션 시작을 지연시키면 안 된다.
#   - 실패해도 세션을 막지 않는다. 항상 exit 0.
set -uo pipefail

AGENTS_HOME="${AGENTS_HOME:-$HOME/.agents}"
DOCTOR="$AGENTS_HOME/bin/agents-doctor.sh"
[ -x "$DOCTOR" ] || exit 0

# 훅 입력(JSON)은 쓰지 않지만, 읽지 않으면 상대가 SIGPIPE 를 볼 수 있다.
cat >/dev/null 2>&1 || true

if out=$(bash "$DOCTOR" --quick --quiet 2>&1); then
  exit 0   # 정상 — 무출력
fi

# 전체 리포트는 대부분 ✓ 라서 컨텍스트 낭비다. 실패 줄만 뽑아 주입한다.
python3 - "$out" <<'PY' 2>/dev/null || exit 0
import json, re, sys
raw = re.sub(r"\x1b\[[0-9;]*m", "", sys.argv[1])
fails = [l.strip() for l in raw.splitlines() if l.lstrip().startswith("✗")]
if not fails:
    sys.exit(0)          # 실패 줄을 못 찾으면 조용히 넘어간다 (오탐 방지)
msg = ("에이전트 하네스(~/.agents) 무결성 검사 실패. "
       "사용자가 하네스·스킬 관련 작업을 요청하면 이걸 먼저 알린다.\n"
       + "\n".join(f"- {f.lstrip('✗ ')}" for f in fails)
       + "\n복구: `bash ~/.agents/bin/agents-link.sh` 후 `bash ~/.agents/bin/agents-doctor.sh`")
print(json.dumps({"hookSpecificOutput": {
    "hookEventName": "SessionStart",
    "additionalContext": msg,
}}))
PY
exit 0
