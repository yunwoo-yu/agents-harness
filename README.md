# ~/.agents — 이식 가능한 에이전트 하네스

모든 코딩 에이전트가 공유하는 **단일 진실 원천**. 툴별 디렉토리는 여기로의 심볼릭 링크다.

```
~/.agents/
├── AGENTS.md              # 공통 지시문 (툴 중립)
├── rules/                 # 주제/경로 스코프 규칙 (필요할 때 읽힘)
│   └── rtk.md
├── skills/                # Agent Skills 표준. <name>/SKILL.md
├── bin/
│   ├── agents-link.sh          # 툴별 링크 생성/복구 (멱등)
│   ├── agents-doctor.sh        # 무결성 검증. 실패 시 exit 1
│   └── agents-init-project.sh  # 레포에 하네스 골격 생성
└── templates/project/     # 신규 레포용 템플릿
```

## 배선

| 툴 | 지시문 | 스킬 |
|---|---|---|
| Claude Code | `~/.claude/CLAUDE.md` 가 `@~/.agents/AGENTS.md` import | `~/.claude/skills/*` → 링크 |
| Codex | `~/.codex/AGENTS.md` → 링크 | `~/.codex/skills/*` → 링크 |

이식성 등급: **지시문·스킬은 이식됨**(AGENTS.md / SKILL.md 는 크로스 벤더 표준),
**훅·MCP·서브에이전트는 이식 안 됨**(툴마다 포맷이 다름).
→ 로직은 스킬에 넣고, 훅에는 배선만 둔다.

## 사용

```bash
bash ~/.agents/bin/agents-doctor.sh          # 상태 점검 (Claude: /harness)
bash ~/.agents/bin/agents-link.sh            # 링크 복구
bash ~/.agents/bin/agents-link.sh --dry-run  # 미리보기
bash ~/.agents/bin/agents-init-project.sh    # 현재 레포에 골격 생성
```

## 규칙

- **수정은 항상 `~/.agents/` 에서.** 툴 디렉토리를 직접 고치면 다음 `agents-link.sh` 에서 백업 후 덮어써진다.
- 스킬을 추가했으면 `agents-link.sh` 를 돌려 모든 툴에 반영한다.
- 툴 전용 내용(Claude 컨텍스트 압축 규칙 등)은 `~/.claude/CLAUDE.md` 같은 툴 파일에 둔다.
- 서드파티 스킬은 `SKILL.md` 본문을 읽고 설치한다. 프롬프트 인젝션이 실재한다.
