# 프로젝트 스킬

`.agents/skills/<name>/SKILL.md` — Agent Skills 표준 경로.
Codex 가 1차 경로로 사용하고 Copilot / Cursor / Gemini CLI 도 네이티브로 읽는다.

Claude Code 는 `.claude/skills/` 를 보므로, 프로젝트에서도 링크를 걸어준다:

```bash
mkdir -p .claude/skills
for s in .agents/skills/*/; do
  ln -sfn "../../$s" ".claude/skills/$(basename "$s")"
done
```

## SKILL.md 최소 형태

```markdown
---
name: skill-name
description: 언제 이 스킬을 써야 하는지. 에이전트는 이 한 줄만 보고 로드를 결정한다. 트리거 단어를 넣을 것.
---

# 본문

에이전트가 실행할 절차. 스크립트/템플릿은 같은 폴더에 두고 상대경로로 참조한다.
```

프론트매터의 `description` 이 전부다. 본문은 필요할 때만 로드되므로 길어도 되지만,
`description` 이 부실하면 스킬은 영원히 호출되지 않는다.
