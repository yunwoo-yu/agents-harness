#!/usr/bin/env bash
# ~/.agents 를 단일 원천으로 각 에이전트 툴에 심볼릭 링크를 건다.
# 멱등(idempotent): 몇 번을 돌려도 안전하다. macOS 기본 bash 3.2 호환.
#
#   agents-link.sh            링크 생성/복구
#   agents-link.sh --dry-run  무엇이 바뀔지만 출력
set -uo pipefail

AGENTS_HOME="${AGENTS_HOME:-$HOME/.agents}"
DRY=0
[ "${1:-}" = "--dry-run" ] && DRY=1

changed=0
say() { printf '%s\n' "$*"; }
run() { if [ "$DRY" = 1 ]; then say "  [dry] $*"; else "$@"; fi; changed=1; }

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

# $1=원천 절대경로  $2=링크 절대경로
link() {
  src="$1"; dst="$2"
  [ -e "$src" ] || { say "SKIP  $dst  (원천 없음: $src)"; return; }
  if [ -L "$dst" ]; then
    if [ -e "$dst" ] && [ "$(resolve "$dst")" = "$src" ]; then say "OK    ${dst#$HOME/}"; return; fi
    say "RELINK ${dst#$HOME/} -> $src"; run rm -f "$dst"
  elif [ -e "$dst" ]; then
    say "CONFLICT ${dst#$HOME/} 는 실제 파일/디렉토리다. 백업 후 링크로 교체한다."
    run mv "$dst" "$dst.bak-$(date +%Y%m%d%H%M%S)"
  else
    say "LINK  ${dst#$HOME/} -> $src"
  fi
  run ln -s "$src" "$dst"
}

# 1) 스킬: ~/.agents/skills/* -> 각 툴 스킬 디렉토리
for tool_dir in "$HOME/.claude/skills" "$HOME/.codex/skills"; do
  parent=$(dirname "$tool_dir")
  [ -d "$parent" ] || { say "SKIP  ${tool_dir#$HOME/} (툴 미설치)"; continue; }
  [ "$DRY" = 1 ] || mkdir -p "$tool_dir"
  for skill in "$AGENTS_HOME"/skills/*/; do
    [ -d "$skill" ] || continue
    name=$(basename "$skill")
    link "${skill%/}" "$tool_dir/$name"
  done
done

# 2) 공통 지시문: Codex 글로벌 AGENTS.md
[ -d "$HOME/.codex" ] && link "$AGENTS_HOME/AGENTS.md" "$HOME/.codex/AGENTS.md"

# 3) Claude Code 는 CLAUDE.md 의 @import 로 읽는다 (링크 아님) — agents-doctor.sh 가 검사

[ "$changed" = 1 ] || say "변경 없음."
