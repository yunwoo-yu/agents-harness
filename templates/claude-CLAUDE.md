@~/.agents/AGENTS.md
@~/.agents/rules/rtk.md

<!--
공통 지시문은 위 import로 들어온다. 수정은 ~/.agents/AGENTS.md 에서 할 것.
아래는 Claude Code 전용 설정만 둔다.
-->

# Claude Code 전용

## 컨텍스트 압축
- compact 시 보존: 수정된 파일 목록, 실행한 커맨드, 현재 계획/진행 상태

## rtk
- `PreToolUse` 훅(`rtk hook claude`)이 Bash 명령을 자동 재작성한다. 수동으로 `rtk`를 붙이지 말 것.
