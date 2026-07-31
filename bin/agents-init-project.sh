#!/usr/bin/env bash
# 현재(또는 지정한) 레포에 하네스 골격을 깐다. 기존 파일은 덮어쓰지 않는다.
#
#   agents-init-project.sh [경로]
set -uo pipefail

AGENTS_HOME="${AGENTS_HOME:-$HOME/.agents}"
TPL="$AGENTS_HOME/templates/project"
DEST="${1:-$PWD}"

[ -d "$TPL" ] || { echo "템플릿 없음: $TPL" >&2; exit 1; }
[ -d "$DEST" ] || { echo "경로 없음: $DEST" >&2; exit 1; }
cd "$DEST" || exit 1

copy() {
  if [ -e "$2" ]; then echo "SKIP  $2 (이미 있음)"
  else mkdir -p "$(dirname "$2")"; cp "$1" "$2"; echo "CREATE $2"; fi
}

copy "$TPL/AGENTS.md"                     "AGENTS.md"
copy "$TPL/CLAUDE.md"                     "CLAUDE.md"
copy "$TPL/.agents/rules/EXAMPLE.md"      ".agents/rules/EXAMPLE.md"
copy "$TPL/.agents/skills/README.md"      ".agents/skills/README.md"

# 프로젝트 스킬이 있으면 Claude 쪽으로 링크
if ls -d .agents/skills/*/ >/dev/null 2>&1; then
  mkdir -p .claude/skills
  for s in .agents/skills/*/; do
    n=$(basename "$s")
    ln -sfn "../../.agents/skills/$n" ".claude/skills/$n" && echo "LINK  .claude/skills/$n"
  done
fi

cat <<'EOF'

다음:
  1. AGENTS.md 의 <플레이스홀더>를 실제 명령으로 채운다. 특히 "검증" 섹션.
  2. 경로별 규칙이 필요하면 .agents/rules/ 에 추가하고 AGENTS.md 구조 표에서 가리킨다.
  3. git add AGENTS.md CLAUDE.md .agents  — 하네스는 레포에 커밋한다.
EOF
