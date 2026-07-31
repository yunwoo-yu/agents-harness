---
name: dogfood
description: Systematically explore and test a web application to find bugs, UX issues, and other problems. Use when asked to "dogfood", "QA", "exploratory test", "find issues", "bug hunt", "test this app/site/platform", or review the quality of a web application. Produces a structured report with full reproduction evidence -- step-by-step screenshots, repro videos, and detailed repro steps for every issue -- so findings can be handed directly to the responsible teams.
allowed-tools: Bash(agent-browser:*), Bash(npx agent-browser:*)
---

# Dogfood

이 파일은 디스커버리 스텁이다. 실제 절차는 `agent-browser` CLI 가 서빙하므로
설치된 CLI 버전과 항상 일치한다. 사본을 두면 낡는다.

## 시작

```bash
agent-browser skills get dogfood
```

출력된 SKILL.md 를 그대로 따른다. 브라우저 조작의 기본 루프(스냅샷 → `@eN` ref → 상호작용)를
모르면 먼저 코어를 읽는다:

```bash
agent-browser skills get core
```

CLI 가 없으면: `npm i -g agent-browser && agent-browser install`
