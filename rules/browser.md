# 브라우저 도구 선택 규칙

브라우저를 조작할 수 있는 경로가 여러 개 있다. 아무거나 고르지 말 것.

## 사용 가능한 스택

| 스택 | 어디서 | 무엇 |
|---|---|---|
| `agent-browser` CLI | Claude, Codex 공통 | CDP 직결. 접근성 트리 스냅샷 + `@eN` ref. 별도 Chrome 인스턴스, 세션 격리 |
| `claude-in-chrome` MCP | Claude 전용 | 사용자의 **실제 Chrome 세션**. 로그인 상태 그대로 |
| `node_repl` 브라우저 | Codex 전용 | Codex 내장 Chrome/in-app 브라우저 제어 |

## 고르는 법

**`agent-browser` 를 기본으로 쓴다.**
- 스크래핑, 폼 자동화, E2E, 반복 QA, 스크린샷/비디오 증거
- 세션을 여러 개 병렬로 돌려야 할 때
- 토큰 효율이 가장 좋다 (스냅샷 200~400토큰 vs 스크린샷 수천 토큰)
- 두 툴 모두에서 동일하게 동작하므로 이식성이 있다

**사용자의 로그인 세션이 필요할 때만** `claude-in-chrome`(Claude) / `node_repl`(Codex) 를 쓴다.
- 이미 로그인된 사내 대시보드, 결제 걸린 SaaS, 2FA 걸린 사이트
- "지금 열려 있는 탭" 을 봐야 할 때
- 사용자가 명시적으로 "내 브라우저에서" 라고 했을 때

**설치하지 않은 것**(의도적): Playwright MCP, chrome-devtools-mcp, browser-use.
위 3개는 전부 같은 일을 하는 4번째·5번째 스택이 될 뿐이고,
MCP 툴 스키마가 세션마다 컨텍스트를 먹는다. 콘솔/네트워크 조회는 `claude-in-chrome` 에 이미 있다.

## agent-browser 사용법

SKILL.md 는 **디스커버리 스텁**이다. 사본을 두지 않는다 — 본문은 CLI 가 서빙하며
설치된 버전과 항상 일치한다.

```bash
agent-browser skills list            # 사용 가능한 스킬
agent-browser skills get core        # 여기서 시작. 기본 루프와 트러블슈팅
agent-browser skills get core --full # 전체 커맨드 레퍼런스 + 템플릿
agent-browser skills get dogfood     # 탐색적 QA / 버그 헌트
agent-browser skills get electron    # VS Code, Slack, Figma 등 데스크톱 앱
agent-browser skills get slack       # Slack 워크스페이스
agent-browser skills get derive-client   # 사이트 내부 API 역설계
agent-browser skills get vercel-sandbox  # Vercel Sandbox microVM
agent-browser skills get agentcore       # AWS Bedrock AgentCore 클라우드 브라우저
```

업데이트: `npm i -g agent-browser@latest` (또는 `agent-browser upgrade`)
