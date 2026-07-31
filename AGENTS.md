# AGENTS.md — 공통 에이전트 지시문

이 파일은 **모든 코딩 에이전트가 읽는 단일 진실 원천**이다.
Claude Code / Codex / Cursor / Copilot 등 특정 툴에만 해당하는 내용은 여기 쓰지 말고,
각 툴의 전용 파일(`~/.claude/CLAUDE.md` 등)에 둔다.

수정은 항상 `~/.agents/AGENTS.md`에서. 나머지는 전부 심볼릭 링크다.

## 소통

- 한국어로 응답
- 간결하게. 끝에 요약 붙이지 말 것

## 검증 (최우선 규칙)

- 코드 변경 후 반드시 검증한다. 테스트, 타입체크, 린트 등 프로젝트에 맞는 방법으로.
- **검증 수단이 없으면 먼저 만든다.** 검증 없는 완료 보고는 금지.
- 검증이 실패했으면 실패했다고 출력과 함께 그대로 보고한다. 건너뛴 단계도 명시한다.

## 토큰 절약: rtk

`rtk`(Rust Token Killer)가 설치돼 있으면 dev 명령을 프록시해 60~90% 토큰을 아낀다.

- Claude Code에서는 `PreToolUse` 훅이 자동 재작성하므로 신경 쓰지 않아도 된다.
- **훅이 없는 에이전트(Codex 등)에서는 직접 `rtk`를 붙여 실행한다**: `rtk git status`, `rtk ls`, `rtk grep ...`
- 메타 커맨드는 항상 직접: `rtk gain`, `rtk gain --history`, `rtk discover`
- 필터링을 우회해야 할 때: `rtk proxy <cmd>`
- 상세 레퍼런스: `~/.agents/rules/rtk.md`

## 브라우저

브라우저 조작 경로가 여러 개 있다. **기본은 `agent-browser` CLI**,
사용자의 로그인 세션이 필요할 때만 툴 내장 브라우저(claude-in-chrome / node_repl)를 쓴다.
`agent-browser` 의 SKILL.md 는 스텁이므로 실제 절차는 CLI 에서 받는다:
`agent-browser skills get core`

판단 기준과 전체 스킬 목록: `~/.agents/rules/browser.md`

## 하네스 규약

에이전트가 스스로 찾아 읽을 수 있도록 위치를 고정한다.

| 대상 | 위치 |
|---|---|
| 공통 지시문 | `~/.agents/AGENTS.md` (이 파일) |
| 주제/경로 스코프 규칙 | `~/.agents/rules/*.md` |
| 재사용 스킬 | `~/.agents/skills/<name>/SKILL.md` |
| 링크 생성/검증 | `~/.agents/bin/agents-link.sh`, `agents-doctor.sh` |
| 신규 레포 템플릿 | `~/.agents/templates/project/` |

프로젝트 레포도 같은 규약을 따른다: 레포 루트 `AGENTS.md`,
경로 스코프 규칙은 `.agents/rules/*.md`, 스킬은 `.agents/skills/*/SKILL.md`.

## 작업 원칙

- 요청한 범위가 결과물이다. 말없이 줄이거나 늘리지 않는다.
- 애매하면: 답에 의존하지 않는 부분을 먼저 다 끝내고, 의존하는 부분만 가정을 명시하거나 질문한다.
- 막힌 부분이 생기면 나머지를 전부 끝내고, 뺀 것과 이유를 명시한다.
- 서드파티 스킬/플러그인은 `SKILL.md` 본문을 직접 읽고 설치한다. (2026년 감사에서 스킬의 상당수에 프롬프트 인젝션 검출)
