# 에이전트가 자기 작업을 자기가 채점하는 것을 막는 검증 게이트

`agents-harness`는 코딩 에이전트가 만든 변경을 **평가한 그 트리에서만** 머지되게 만드는 작은 도구다. 작업자가 보고한 트리, 평가자가 검토한 트리, 머지되는 트리가 같다는 것을 해시로 증명하고, 다르면 `--force`로도 머지하지 않는다. 특정 벤더의 오케스트레이터를 대체하는 것이 아니라, Claude Code·Codex 같은 도구 **위에 얹는 벤더 중립 게이트**다.

> **English.** `agents-harness` is a vendor-neutral verification gate for coding agents. It pins three things together with a manifest hash — the tree the worker reported, the tree the evaluator reviewed, and the tree that gets merged — covering HEAD, tracked changes, untracked non-ignored files, exec bits, symlinks and nested repos. `ag finish` recomputes that hash immediately before merging and refuses on a mismatch; `--force` cannot bypass it. It layers on top of Claude Code, Codex or any agent CLI, keeps an auditable artifact per task (`brief.md`, `report.md`, `info.json`, `evaluation.md`, `gates.json`), and ships its own tests. Single-user, macOS/Linux, Python 3.10+.

## 1. 문제: 게이트가 아니라 채점이 자기 손에 있다

에이전트에게 작업을 맡기면 마지막에 "다 됐다"는 말을 듣는다. 그 말을 믿을 근거는 대개 셋뿐이다. 에이전트가 남긴 요약, 에이전트가 돌린 테스트, 그리고 같은 대화의 앞부분. 셋 다 **작업을 만든 쪽이 만든 근거**다.

리뷰어를 따로 붙여도 구멍이 남는다. 리뷰 도구는 "지금 diff"를 본다. 그런데 그 diff와 실제로 커밋되는 내용이 같다는 보장은 어디에도 없다. 리뷰가 끝난 뒤 파일이 한 줄 바뀌거나 새 파일이 생기면, 승인은 승인 대상이 아닌 것에 붙는다. 2026년의 제품들(`/code-review`, `codex review`, Bugbot)도 이 등식을 증명하지 않고, 대개 그럴 필요를 느끼지 않는다. 사람이 중간에 개입하지 않는 흐름에서는 이것이 조용한 실패가 된다.

이 저장소는 그 한 지점만 맡는다.

- 평가자가 무엇을 봤는지 물리적으로 고정하고,
- 머지 직전에 같은 것을 다시 계산하고,
- 다르면 사람이 눌러도 넘어가지 않게 하고,
- 그 판단을 파일로 남긴다.

## 2. 보장하는 것과, 보장하지 않는 것

### 보장한다

1. **같은 트리 증명.** `ag report`가 작업 트리의 매니페스트 해시를 계산해 `info.json`에 남긴다. 해시 입력은 HEAD, 추적 파일의 변경 내용, 무시되지 않는 미추적 파일, 실행 권한 비트, 심볼릭 링크 대상, 중첩 저장소의 HEAD다. 파일 이름은 NUL 구분으로 읽어 공백·한글·줄바꿈이 있어도 안전하다. stage 여부(`git add`)는 해시 입력이 아니다 — 같은 내용이면 같은 해시다.
2. **fail-closed 평가.** `ag check`는 평가 전에 그 해시를 다시 계산해 작업 정보와 맞지 않으면 평가를 시작하지 않는다. 평가가 끝나면 다시 계산해 `## 트리 확인`을 덧붙이고, 새 미추적 파일(테스트 산출물) 말고 바뀐 것이 있으면 `tree_warning`을 남긴다. 판정 단어를 읽지 못해도 실패로 끝난다.
3. **fail-closed 머지 게이트.** `ag finish`는 머지·커밋 직전에 해시를 다시 계산한다. 평가 시점과 다르면 `--force`로도 거부한다. 불합격·보류·트리 경고는 `--force`가 있어야 넘는다. 판단은 `gates.json`에 남고, 남은 기록에는 결과 커밋 해시가 붙는다.
4. **감사 기록.** 작업 하나가 `brief.md`(지시서) · `report.md`(작업자 보고) · `info.json` · `evaluation.md` · `evaluation.json` · `gates.json` · `done`으로 남는다. 상태 폴더는 `0700`, 파일은 `0600`이다.

### 보장하지 않는다

- **저장소 밖 부작용.** 무결성의 범위는 그 저장소의 작업 트리까지다. 평가자가 `/tmp`나 네트워크에 무엇을 썼는지는 보지 못한다. 샌드박스가 막아주리라 기대할 뿐, 이 도구가 확인하지는 않는다.
- **평가자 실행의 강제 격리.** Codex 감독관만 `read-only` 샌드박스로 열린다. Claude 평가자는 Bash가 열려 있고 Codex 평가자는 `workspace-write`라 파일을 바꿀 수 있다. 바꾸면 트리 경고로 잡히지만, 막지는 못한다.
- **역할별 쓰기 권한.** 평가자·감독관의 `Edit`/`Write` 금지는 지침이고, 코드가 강제하지 않는다. `.md` diff로 검토해야 한다.
- **등급의 기계적 검증.** `info.json`에 작업 도구(`tool`)는 남지만, "등급 2는 다른 도구로 평가"라는 규칙은 `ag check`의 경고로만 확인된다.
- **동시 작업과 원자성.** 한 저장소에 여러 작업을 동시에 돌리는 것은 지원하지 않는다. 격리 머지가 중간에 실패하면 정리 절차가 수동이다(코드가 안내만 한다).
- **`codex exec -` 표준입력 계약.** 이 저장소를 만든 환경에 `codex` 바이너리가 없어, 프롬프트를 stdin으로 넘기는 부분은 벤더 문서 기준으로만 맞춰 두었다.

## 3. 왜 subagent / agent team이 아니라, 그 위에 얹는가

이 도구는 2026년 7월 말에 개인 하네스로 시작해 9월에 3세션(감독관·작업자·평가자) 구조로 다시 쓰였다. 그때는 "세션을 나눈다"는 것 자체가 설계였고, 사용자가 지시서를 클립보드로 옮기는 수동 핸드오프도 그 구조의 일부였다.

지금은 아니다. 아래는 2026년 12월 기준으로 각 기능이 어디로 흡수됐는지다.

| 이 저장소의 기능 | 2026-12 현재 | 판정 |
| --- | --- | --- |
| 역할 3세션 분리 | subagents, agent view, agent teams | 흡수됨 |
| 지시서 수동 전달 | cross-session messaging, `/fork`, 병렬 세션 | 구식 |
| 워크트리 격리 + squash | `claude --worktree`, `isolation: worktree`, `/batch`, Codex `workspace-write` | 흡수됨 (머지·정리는 여전히 수동) |
| 헤드리스 평가자 | `claude -p`, `codex exec`, `codex review` | 흡수됨 |
| 합격/불합격 판정 | `/code-review`, `/security-review`, Bugbot, `auto_review` | 흡수됨 |
| 완료 조건 체크리스트 | 루브릭 기반 검증(가중치·별도 judge) | 업계 표준화 중 |

그래서 `agents-harness`는 "더 나은 오케스트레이터"로 팔지 않는다. 남는 것은 세 가지다.

1. **해시 사슬.** 어떤 제품도 "작업자가 보고한 트리 = 평가자가 본 트리 = 머지되는 트리"를 증명하지 않는다. `/code-review`는 지금 diff를, Bugbot은 PR을 본다. 이 저장소의 매니페스트와 `--since` 3분류(같음 0 / 새 미추적만 1 / 그 밖 2)가 그 증거를 만든다. 그리고 `ag finish`의 재검증이 그 사슬의 마지막 고리다.
2. **벤더를 건너는 조합.** 작업자는 Codex, 평가자는 Claude처럼 도구를 섞을 수 있고, 산출물이 대화 로그가 아니라 파일로 남는다. agent teams는 한 벤더의 컨텍스트 안에서 끝난다.
3. **게이트로 쓰이는 CLI.** `ag verify`는 종료 코드로 답한다. git 훅, CI, 스크립트 어디에나 붙일 수 있고, 특정 제품의 UX에 종속되지 않는다.

그래서 지금 포지션은 이렇다.

```text
Claude Code / Codex / agent team / 수동 세션   ← 작업을 만드는 쪽 (이 도구는 여기에 관여하지 않는다)
        │  작업 트리
        ▼
agents-harness                                 ← 검증 게이트 (해시 사슬 + fail-closed 머지)
        │  통과한 트리만
        ▼
git 커밋 / squash 머지 / CI
```

`claude --worktree`로 만든 워크트리에서 일해도 되고, `codex review`를 평가자 대신 써도 된다. 대신 마지막 머지의 근거를 이 게이트가 갖는다.

## 4. 동작: 해시 사슬

```text
brief.md (감독관)
   │
   ├─ ag report ──> info.json {tree_hash: H}
   │
   ├─ ag check ───> 평가 전 H 재계산 != info H → 평가 시작 안 함
   │                평가 후 H' 재계산: 새 미추적 파일만 다르면 통과, 그 밖은 tree_warning
   │                └─> evaluation.md / evaluation.json {verdict, start_hash, end_hash, input}
   │
   └─ ag finish ──> H'' 재계산 != info H → --force로도 거부 (decision: refused-tree)
                    verdict != 합격 또는 tree_warning → --force 필요
                    통과 → 커밋 또는 squash 머지 → gates.json {..., commit}
```

같은 트리 작업에서는 커밋이 보고서의 `## 변경 파일` 목록만 add한다. 게이트가 보장하는 것은 **그 경로들이 평가 뒤에 바뀌지 않았다**는 점이다. 격리 작업에서는 평가 대상 커밋의 워크트리 HEAD와 해시를 확인한 뒤 그 브랜치를 squash 머지한다. 즉 평가한 커밋이 그대로 머지된다.

`ag`는 지시서나 `info.json`이 평가 때와 달라지면(재작업 뒤 `ag report`를 다시 실행하면) 그 작업을 다시 `평가 전`으로 본다.

## 5. 설치

요구사항: `python3` 3.10+, `git`, 그리고 도구 하나 이상(`claude` CLI, `codex` CLI). 셸은 macOS/Linux 기준이다.

```sh
git clone https://github.com/<you>/agents-harness.git ~/.agents
ln -sf ~/.agents/bin/ag ~/.agents/bin/ag_check ~/.agents/bin/ag_codex \
       ~/.agents/bin/ag_fingerprint ~/.agents/bin/ag_git ~/.local/bin/
export PATH="$HOME/.local/bin:$PATH"          # ~/.zshrc 또는 ~/.bashrc에
mkdir -p ~/.claude/agents
ln -sf ~/.agents/agents/*.md ~/.claude/agents/
```

Claude Code에 역할을 subagent로 등록하는 마지막 줄은 선택이다(`ag plan`/`ag code`가 `claude --agent`로 직접 연다). Codex는 등록하지 않는다. `ag_codex`가 역할 본문을 실행 인자로 넣기 때문이다.

## 6. 빠른 사용

작업할 저장소 폴더에서 `ag`만 기억한다. 인자 없이 치면 지금 단계와 다음 명령을 알려준다.

```text
ag                      지금 단계와 다음에 칠 명령
ag plan                 감독관 열기 → 작업 지시서 받기
ag code                 작업자 열기 → 지시서 붙여넣기
ag check                최근 작업 평가 → 감독관에게 줄 문장을 클립보드에 복사
ag finish [이름] [--force]
                        승인 뒤 마무리 (같은 트리면 커밋, 격리면 squash 머지와 정리)
ag verify [이름] [--if-pending]
                        게이트만 실행. 통과 0, 거부 1 (git 훅·CI용)
ag path <이름>          실행 폴더 경로
ag report <이름> [--isolated]
                        (작업자가 보고 직전에 실행) 작업 정보를 계산해 info.json에 저장

도구 바꾸기: ag plan codex / ag code claude / ag check codex
check 옵션: --setup '<명령>' (격리 평가 워크트리 준비), -m <모델>
```

진행 순서는 네 단계다: 지시서(`ag plan`) → 작업(`ag code`) → 평가(`ag check`) → 승인 뒤 마무리(`ag finish`). 단계 사이에는 작업 트리를 건드리지 않는다. `ag`는 같은 상태를 보고 있다는 전제 위에서만 다음 단계로 넘어간다.

## 7. 작업 등급과 평가자 짝

모든 작업에 세 역할과 게이트를 쓰지 않는다. 등급은 사용자가 정하고, 애매하면 한 단계 위로 올린다.

| 등급 | 기준 | 진행 |
| --- | --- | --- |
| 0 단순 | 몇 파일 안의 국소 변경, 되돌리기 쉽고 테스트로 판정된다 | 역할 없이 세션 하나로 끝내고 `/code-review` |
| 1 일반 | 기능 추가·버그 수정 대부분 | 지시서 → 작업 → 평가 → `ag finish` |
| 2 위험 | 인증·결제·데이터·마이그레이션·공개 API, 넓은 구조 변경 | 전체 + `격리` + 작업자와 다른 도구로 평가 |

**기본 짝은 Codex 작업자 → Claude 평가자다.** 이유는 실측 방향이다. 2026-07 교차 모델 리뷰 연구는 "Claude가 Codex 초안을 리뷰"하는 방향에서 성능이 71.6%→89.7%로 올랐고, 반대 방향(Codex가 Claude 초안을 리뷰)은 91.4%→82.8%로 떨어졌다고 보고한다. 그래서 `ag code`의 기본값을 `codex`, `ag check`를 `claude`로 둔다.

이 근거는 만능이 아니다. 2026-10 연구는 "다른 벤더 검증자가 탐지를 더하지 않는다"고도 한다. 그래서 README는 "다른 도구면 더 낫다"고 팔지 않는다. 방향은 실측으로 정하고, 저장소마다 다를 수 있다. `ag check`는 작업자가 쓴 도구와 같은 도구로 평가하면 경고를 찍는다(`info.json`의 `tool`).

## 8. 게이트로 쓰기

`ag verify`는 세션 흐름 없이도 "지금 이 저장소의 평가가 유효한가"만 답한다. 그래서 git 훅에 그대로 걸 수 있다.

```sh
# .git/hooks/pre-commit  (chmod +x). 평가 전 작업이 남아 있으면 커밋을 막는다.
#!/bin/sh
exec ag verify --if-pending
```

`--if-pending`은 게이트할 작업이 아예 없을 때 통과한다. 보고만 하고 평가하지 않은 작업이 있으면 실패한다. CI에서는 `ag finish` 없이 `ag verify`만 돌려도 되고, 실패 로그가 곧 `gates.json`의 거부 사유다.

## 9. 실행 방식

- **같은 트리**(기본): 세 역할이 현재 트리를 함께 본다. 작업자는 커밋하지 않고, `ag finish`가 보고서의 변경 파일을 add해 커밋한다.
- **격리**: 작업자는 `agent/<이름>` 브랜치 워크트리(`../<저장소>-<이름>`)에서 커밋하며 일하고, 평가자는 그 커밋을 별도 워크트리(`-eval`)에서 검증한다. 메인 트리는 건드리지 않는다.
  - `ag report --isolated`는 워크트리에 커밋 안 된 변경이 있으면 거부한다.
  - 워크트리에는 `node_modules`, `.env` 같은 무시된 파일이 없다. 평가 워크트리는 `ag check --setup 'pnpm install --frozen-lockfile'`처럼 준비 명령을 줄 수 있다. 준비 명령이 **추적 파일을 바꾸면** 평가 전 해시 대조에 걸린다(그 산출물도 평가 대상이 되기 때문이다). 무시되는 경로에만 쓰는 준비 명령을 쓴다.
  - Codex `workspace-write`는 `.git` 쓰기를 막는다. 격리의 작업자는 Claude로 연다.
  - `ag finish`는 `git merge --squash`, `git commit`, 두 워크트리 삭제, `git branch -D`를 차례로 한다. 중간에 실패하면 스테이징이나 브랜치가 남을 수 있고, 안내에 따라 수동으로 정리한다.

## 10. 실행 계약과 역할 파일

- **Claude Code**: `ag plan`은 `claude --agent supervisor`를 연다. 역할 본문이 기본 시스템 프롬프트를 대체하고 `disallowedTools`가 적용된다. 이미 열린 세션에는 반영되지 않는다. 헤드리스 평가(`claude -p`)는 허용 목록 밖 Bash를 거부하므로 샌드박스(`sandbox.enabled`, `autoAllowBashIfSandboxed`)를 켜고 돈다.
- **Codex**: `ag_codex`가 역할 본문을 `developer_instructions`로, frontmatter의 `codex-model`·`codex-sandbox`를 `-c model`·`-s`로 넣고 하위 에이전트를 끈다. 뒤에 붙인 인자는 `codex`에 그대로 간다.
- **프롬프트 전달**: 평가자에게 가는 지시서는 argv가 아니라 표준입력으로 넘긴다. 지시서가 길어도 `Argument list too long`으로 죽지 않는다(테스트에 20만 자 지시서 케이스가 있다).
- **역할 파일 규칙**: 세션을 열기 전에 모든 역할 파일을 검사한다. `name`이 파일 이름과 같고, `description`이 있고, `disallowedTools`에 `Agent`가 있고, `tools` 허용 목록이 없고, `codex-sandbox`가 `read-only`나 `workspace-write`이고, `codex-model`이 있어야 한다. 어긋나면 열지 않는다.

역할마다 새 세션으로 연다. `claude --continue`, `codex resume --last`는 같은 폴더의 다른 역할 대화를 이어받을 수 있으니 쓰지 않는다.

**모델 이름은 썩는다.** frontmatter 값은 2026-12 기준 확인값이다(감독관·평가자 `gpt-6.2-astra`, 작업자 `gpt-6.1-terra`). 모델 피커가 바뀌면 `AG_CODEX_MODEL` 환경변수나 `-m`으로 코드 수정 없이 바꾼다.

## 11. 실행 기록

```text
~/.local/state/agents-harness/
  runs/<저장소 이름>-<경로 해시 8자>/<작업 이름>/
    brief.md report.md info.json evaluation.md evaluation.json gates.json done
  fingerprints/<해시>            # 해시별 파일 목록 (--since 비교용)
```

- 저장소별로 나뉘므로 다른 저장소나 다른 사람이 같은 작업 이름(`fix`)을 써도 섞이지 않는다. 연결된 워크트리도 같은 저장소 폴더를 쓴다(공통 git 디렉터리 기준).
- 폴더는 `0700`, 파일은 `0600`이다. 지시서·보고서·평가에 저장소 내용이 들어가기 때문이다.
- 자동 삭제는 없다. 지우려면 해당 폴더를 지운다. `AG_STATE_HOME`으로 위치를 바꿀 수 있다.
- 같은 머신의 다른 사용자와 섞이지 않게 되었지만, 백업·동기화 대상은 아니다.

## 12. 예시

`examples/`에 실제로 돈 흐름의 산출물이 있다. `info.json`의 `tree_hash`, `evaluation.json`의 시작/종료 해시, `gates.json`의 평가 해시/현재 해시가 모두 같은 값을 가리키는 것을 눈으로 확인할 수 있다. `examples/drift-refused/`는 평가 뒤에 파일을 고치고 `ag finish --force`를 눌렀을 때의 기록이다. 무엇이 스텁이고 무엇이 실제 계산인지는 `examples/README.md`에 적어 두었다.

## 13. 파일

- `agents/*.md`: 역할의 유일한 원본. Claude Code subagent로 링크하고, Codex 세션은 `ag_codex`가 본문을 읽어 넣는다.
- `bin/ag`: 사람이 쓰는 진입점. 상태, 역할 세션, 평가, 작업 정보 기록, 마무리, 게이트.
- `bin/ag_check`: 실행 폴더를 받아 평가자를 헤드리스로 돌리고 트리 확인을 덧붙인다.
- `bin/ag_codex`: Codex 역할 세션 실행.
- `bin/ag_fingerprint`: 작업 트리 상태 해시. `--since <해시>`로 그 뒤 바뀐 경로를 보여준다(종료 코드 0 같음, 1 새 미추적만, 2 그 밖, 3 오류).
- `bin/ag_git`: 출력을 줄이는 git 훅을 거치지 않는 `git`.
- `bin/ag_lib.py`: 공통 규칙 — git 호출, 매니페스트, 실행 폴더 형식, 역할 파일 검사.
- `tests/`: 단위 + 실행 흐름 테스트. `examples/`: 실제 산출물.

## 14. 테스트와 CI

```sh
python3 -m unittest discover -s tests -t tests -v
```

56개 테스트가 다음을 검증한다. 해시 결정성, 실행 권한·심링크·미추적·무시 파일의 해시 반영, stage 여부가 해시를 바꾸지 않음, `--since` 0/1/2 분류, 판정 파싱(양식 줄·`합격인 듯` 거부 포함), 보고서 변경 파일 파싱, 역할 파일 위반 7종, 저장소별 실행 폴더 분리, 상태 파일 권한, 같은 트리 흐름의 커밋, 평가 뒤 트리 이탈 거부(`--force` 포함), 불합격·트리 경고의 `--force` 요구, 격리 squash 머지와 정리, 20만 자 지시서의 stdin 전달, pre-commit 훅을 건 상태의 커밋.

CI는 GitHub Actions에서 `ubuntu-latest`, `macos-latest` × Python 3.10·3.12로 같은 테스트를 돌린다. `claude`/`codex`는 호출 계약만 흉내내는 스텁으로 대체한다. 실제 바이너리 연동은 CI가 검증하지 않는다.

## 15. 로드맵

- **`claude --worktree` / `isolation: worktree` 어댑터.** 격리 워크트리를 이 도구가 만들지 않고, 제품이 만든 워크트리를 `ag report`가 그대로 받게.
- **`codex review --commit` 평가자 어댑터.** `ag_check`가 만드는 프롬프트 대신 제품의 리뷰 명령을 호출하고, 그 출력에서 판정을 파싱.
- **커밋 단위 게이트.** `gates.json`의 `commit`을 서명·검증해, "푸시되는 이 커밋이 평가된 트리에서 나왔다"를 CI에서 확인(`ag verify --commit`).
- **루브릭 가중치.** 완료 조건 3분류(충족/미충족/확인 못함)에 가중치와 집계를 붙여 판정 편차를 줄인다.
- **원자성.** 격리 머지 중간 실패를 되돌리는 절차를 코드로.
- **Windows.** 클립보드·경로·`/tmp` 가정 제거.

## 16. 라이선스

MIT. `LICENSE` 참고.
