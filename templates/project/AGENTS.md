# <프로젝트명>

<!--
레포 루트의 단일 진실 원천. Codex / Cursor / Copilot / OpenCode 가 네이티브로 읽는다.
Claude Code 는 같은 디렉토리의 CLAUDE.md 가 이 파일을 @import 한다.
글로벌 규칙(~/.agents/AGENTS.md)은 자동으로 함께 적용되므로 여기엔 프로젝트 고유 내용만 쓴다.
-->

## 무엇인가

한 문단. 이 레포가 무엇이고 무엇이 아닌지.

## 실행

```bash
<install>
<dev>
```

## 검증 (에이전트가 반드시 돌려야 하는 것)

변경 후 아래를 전부 통과해야 완료로 본다. 하나라도 실패하면 실패로 보고한다.

```bash
<typecheck>   # 예: pnpm tsc --noEmit
<lint>        # 예: pnpm lint
<test>        # 예: pnpm test
```

단일 테스트: `<예: pnpm test -- path/to/file.test.ts>`

## 구조

| 경로 | 역할 | 추가 규칙 |
|---|---|---|
| `src/...` | ... | `.agents/rules/....md` |

## 규약

- (프로젝트 고유 컨벤션만. 일반론은 쓰지 말 것)

## 하지 말 것

- (실제로 사고가 났던 것만. 추측성 금지 항목은 노이즈다)
