@~/.agents/AGENTS.md

<!--
공통 지시문은 위 import로 들어온다. 수정은 ~/.agents/AGENTS.md 에서 할 것.
아래는 Claude Code 전용 설정만 둔다.

rules/rtk.md 는 의도적으로 import 하지 않는다 (browser.md 와 같은 온디맨드 취급).
AGENTS.md 의 rtk 섹션이 실사용에 필요한 것(메타 커맨드·proxy)을 이미 담고 있고,
rtk.md 고유 내용은 설치 검증과 이름 충돌 경고뿐이라 매 세션 필요하지 않다.
-->

# Claude Code 전용

## 컨텍스트 압축
- compact 시 보존: 수정된 파일 목록, 실행한 커맨드, 현재 계획/진행 상태

## rtk
- `PreToolUse` 훅(`rtk hook claude`)이 Bash 명령을 자동 재작성한다. 수동으로 `rtk`를 붙이지 말 것.
