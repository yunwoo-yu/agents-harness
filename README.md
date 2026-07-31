# ~/.agents — 이식 가능한 에이전트 하네스

모든 코딩 에이전트가 공유하는 **단일 진실 원천**. 툴별 디렉토리는 여기로의 심볼릭 링크다.

```
~/.agents/
├── AGENTS.md              # 공통 지시문 (툴 중립)
├── rules/                 # 주제/경로 스코프 규칙 (필요할 때 읽힘)
│   ├── rtk.md
│   └── browser.md         # 브라우저 스택 선택 규칙 (중복 방지)
├── skills/                # Agent Skills 표준. <name>/SKILL.md
├── manifest.json          # 외부 의존성 단일 선언 (brew/npm/go/plugin/mcp/env)
├── hooks/                 # 하네스가 소유하는 훅 스크립트
│   ├── cmux-notify.sh
│   └── doctor-sessionstart.sh  # 세션 시작 시 무결성 검사. 실패할 때만 알린다
├── bin/
│   ├── agents-bootstrap.sh     # 새 머신 재현 (클론 후 1커맨드, 멱등)
│   ├── agents-link.sh          # 툴별 링크 생성/복구 (멱등)
│   ├── agents-doctor.sh        # 무결성 검증. 실패 시 exit 1
│   └── agents-init-project.sh  # 레포에 하네스 골격 생성
└── templates/
    ├── claude-CLAUDE.md        # ~/.claude/CLAUDE.md 초기값
    ├── claude-settings.json    # settings.json 조각 (훅·env·permissions)
    ├── zshenv-block.sh         # ~/.zshenv 관리 블록 (비대화형 셸 PATH)
    └── project/                # 신규 레포용 템플릿
```

## 배선

| 툴 | 지시문 | 스킬 |
|---|---|---|
| Claude Code | `~/.claude/CLAUDE.md` 가 `@~/.agents/AGENTS.md` import | `~/.claude/skills/*` → 링크 |
| Codex | `~/.codex/AGENTS.md` → 링크 | `~/.codex/skills/*` → 링크 |

이식성 등급: **지시문·스킬은 이식됨**(AGENTS.md / SKILL.md 는 크로스 벤더 표준),
**훅·MCP·서브에이전트는 이식 안 됨**(툴마다 포맷이 다름).
→ 로직은 스킬에 넣고, 훅에는 배선만 둔다.

## 새 맥에서 재현

```bash
git clone git@github.com:yunwoo-yu/agents-harness.git ~/.agents
bash ~/.agents/bin/agents-bootstrap.sh
```

부트스트랩이 하는 일 (전부 멱등, `--dry-run` 으로 미리보기 가능):

1. `manifest.json` 의 외부 의존성 설치 — brew(rtk, jq), npm 글로벌(agent-browser, TS 언어서버), go(gopls)
2. 스킬·지시문을 Claude/Codex 로 링크
3. `~/.claude/CLAUDE.md` 생성 (없을 때만. 있으면 import 누락만 경고)
4. `~/.claude/settings.json` 에 훅·env **병합** — 덮어쓰지 않는다. `model`, `effortLevel`,
   `tui` 같은 개인 취향 키는 보존되고 하네스 소유 키만 갱신된다
5. Claude 플러그인 설치, 6. Codex MCP 등록, 7. `agents-doctor.sh` 로 검증

**에이전트가 쓰는 PATH 는 `.zshrc` 가 아니라 `~/.zshenv` 에 둔다.** 에이전트 툴(Claude Code
Bash, LSP 플러그인)은 비대화형 셸을 쓰는데 `.zshrc` 는 대화형 전용이라 안 읽힌다. 이 차이로
`gopls` 가 설치돼 있는데도 `gopls-lsp` 플러그인이 몇 주간 무용지물이던 회귀가 있었다.
부트스트랩이 `templates/zshenv-block.sh` 를 마커 사이에 멱등 주입하고, doctor 가 존재를 검사한다.

**머신 종속 값은 하드코딩하지 않는다.** `rtk` 경로는 `command -v` 로,
하네스 경로는 `$AGENTS_HOME` 으로 부트스트랩이 해당 머신 값을 채운다
(인텔 맥 `/usr/local` vs 애플실리콘 `/opt/homebrew`, 다른 계정명에서도 동작).

의존성을 추가·제거하려면 **`manifest.json` 만** 고친다. 부트스트랩과 doctor 가 함께 따라온다.

## 사용

```bash
bash ~/.agents/bin/agents-doctor.sh          # 상태 점검 (Claude: /harness)
bash ~/.agents/bin/agents-link.sh            # 링크 복구
bash ~/.agents/bin/agents-link.sh --dry-run  # 미리보기
bash ~/.agents/bin/agents-init-project.sh    # 현재 레포에 골격 생성
```

## 설치된 확장

`agents-doctor.sh` 가 아래 목록의 존재·활성 여부를 검사한다.

| 확장 | 종류 | 왜 |
|---|---|---|
| `typescript-lsp` | LSP | 심볼 탐색·타입 조회. 항시 비용 **0토큰**(별도 프로세스). TS/JS 레포 73개 |
| `gopls-lsp` | LSP | 동일. Go 레포 2개 |
| `frontend-design` | 스킬 | Next.js 프로젝트용. 항시 78토큰 / 호출 시 2.4k |
| `context7` | MCP | 버전별 최신 문서. 환각 억제. 스키마는 런타임 해석이라 항시 0토큰 |
| `agent-browser` | CLI+스킬 | 브라우저. Claude/Codex 공통 |
| `security-guidance` | 훅 | 편집 시 regex 경고(LLM 미사용) + 커밋/푸시 시 LLM 리뷰. 훅 전용이라 항시 0토큰 |
| `commit-commands` | 커맨드 | `/commit`. `tdd-cycle` 파이프라인의 마지막 단계. 항시 0토큰 |
| `claude-md-management` | 스킬 | CLAUDE.md 품질 감사. 레포 지시문이 상시 로드로 비대해지는 것을 막는다. 항시 0토큰 |

> LSP 플러그인은 **언어 서버 바이너리가 PATH 에 있어야** 동작한다. 없으면 플러그인이 조용히 무용지물이 된다.
> `npm i -g typescript-language-server typescript`, `go install golang.org/x/tools/gopls@latest` (+ `$(go env GOPATH)/bin` 을 PATH 에).
> `agents-doctor.sh` 가 이 상태를 검사한다.

> `security-guidance` 는 레이어를 환경변수로 끌 수 있다. `~/.claude/settings.json` 의 `env` 에서
> **`ENABLE_STOP_REVIEW=0`** 으로 매 턴 도는 Stop diff 리뷰만 껐다. regex 경고(무료)와
> 커밋/푸시 리뷰(실제로 필요한 시점에만 발동, `asyncRewake` 라 비블로킹)는 켜둔 상태다.
> 전체 킬 스위치는 `SECURITY_GUIDANCE_DISABLE=1`.

**의도적으로 설치하지 않은 것**

| 후보 | 이유 |
|---|---|
| `code-review`, `code-simplifier`, `claude-security` | 빌트인 `/code-review`, `/simplify`, `/security-review` 와 중복 |
| `github` MCP | `gh` CLI + rtk 조합이 더 저렴. MCP 스키마 비용만 추가됨 |
| `playwright`, `chrome-devtools-mcp`, `browser-use` | agent-browser + claude-in-chrome 과 3~5중 중복. `rules/browser.md` 참조 |
| `pyright-lsp` | Python 프로젝트 없음. 생기면 추가 |
| `superpowers` | TDD 스킬 세트. `SessionStart` 훅이 `using-superpowers` 전문(3.1KB)을 매 세션·`/clear`·`/compact` 마다 주입한다 — 글로벌 상시 로드가 4.3KB 인데 +72%. 파일 234개. 무엇보다 **턴당 산출물 1개** 라는 이쪽 `tdd-*` 의 구조적 강제가 없고, 한 턴 안의 규칙·설득으로 대체한다. 대신 **내용 6가지를 흡수**했다(아래) |
| `mattpocock-skills` | TDD 스킬 자체는 좋으나 `/setup-matt-pocock-skills` 로 레포마다 이슈 트래커·라벨 설정을 요구하고, triage → to-spec → to-tickets → implement 워크플로 전체를 받는 전제라 부분 채택이 어렵다. **seams·동어반복·수직 슬라이싱 개념을 흡수**했다 |
| `feature-dev` | explore → architect → implement → review 7단계. TDD 가 아니라 별개 워크플로라 `tdd-cycle` 과 진입점이 겹친다. 두 개를 두면 어느 쪽을 쓸지가 매번 비결정적이 된다 |

## tdd-* 스킬이 외부에서 흡수한 것

통째 교체 대신 내용만 가져왔다 (2026-08 조사). 원본은 위 "의도적으로 설치하지 않은 것" 참조.

| 흡수한 것 | 어디로 | 출처 |
|---|---|---|
| 수직 슬라이싱 — AC 를 몰아쓰지 않고 하나씩 | `tdd-red`, `tdd-cycle` | mattpocock, superpowers 양쪽 |
| seam 합의 — 테스트 경계를 spec 에서 정한다 | `tdd-spec`, `tdd-red` | mattpocock |
| RED 검증 강화 — error 아닌 fail, 예상한 메시지, 오타 아닌 기능 부재 | `tdd-red` | superpowers |
| 동어반복 테스트 안티패턴 | `tdd-red` | mattpocock |
| 합리화 반박표 — TDD 우회 시도 차단 | `tdd-cycle` | superpowers |
| Good/Bad 코드 예시 쌍 | `tdd-red`, `tdd-green` | 양쪽 |

**갈아끼우지 않은 이유**: `tdd-*` 6개의 핵심은 턴 경계로 산출물을 물리적으로 분리한 것
(`/tdd-red` 는 프로덕션 코드를, `/tdd-green` 은 테스트를 못 건드린다). 외부 스킬은 같은 목표를
한 턴 안의 규칙과 설득으로 달성하려 하므로 강제력이 약하다. 구조는 유지하고 내용만 가져왔다.

## 규칙

- **수정은 항상 `~/.agents/` 에서.** 툴 디렉토리를 직접 고치면 다음 `agents-link.sh` 에서 백업 후 덮어써진다.
- 스킬을 추가했으면 `agents-link.sh` 를 돌려 모든 툴에 반영한다.
- 툴 전용 내용(Claude 컨텍스트 압축 규칙 등)은 `~/.claude/CLAUDE.md` 같은 툴 파일에 둔다.
- 서드파티 스킬은 `SKILL.md` 본문을 읽고 설치한다. 프롬프트 인젝션이 실재한다.
