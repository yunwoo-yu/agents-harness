---
name: dogfood
description: 탐색적 QA·버그 헌트 진입점. /dogfood 로 직접 호출할 때만 쓴다 (자동 선택은 agent-browser 가 담당).
disable-model-invocation: true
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
