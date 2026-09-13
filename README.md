# 3-세션 코딩 에이전트

감독관·작업자·평가자를 서로 다른 세션으로 띄워 한 작업을 나눠 맡기는 글로벌 역할 모음이다. 세션끼리는 대화를 공유하지 않으므로 사용자가 지시서를 옮기고, 보고서는 실행 폴더(`/tmp/agent-runs/<작업 이름>/`)로 주고받는다.

| 역할 | 하는 일 | 하지 않는 일 |
| --- | --- | --- |
| `supervisor` 감독관 | 작업 지시서 작성, 보고서와 실제 diff 확인, 최종 판단 | 코드 수정, 평가 대행 |
| `implementer` 작업자 | 지시서대로 구현·검증·보고 | 합격 판정 |
| `evaluator` 평가자 | 완료 조건별 직접 검증과 판정 | 코드 수정, 최종 승인 |

## 빠른 사용

작업할 저장소 폴더에서 `ag`만 기억한다. 인자 없이 치면 지금 단계와 다음 명령을 알려주고, 각 역할도 출력 끝에 다음 할 일을 적는다.

```
ag              지금 단계와 다음에 칠 명령
ag plan         감독관 열기 → 작업 지시서 받기
ag code         작업자 열기 → 지시서 붙여넣기
ag check        최근 작업 검사 → 감독관에게 줄 문장을 클립보드에 복사
ag finish       승인 뒤 마무리 (같은 트리면 커밋, 격리면 squash 머지와 워크트리 정리)
ag report <이름> [--isolated]
                (작업자가 보고 직전에 실행) 작업 정보를 계산해 info.json에 저장하고 출력

도구 바꾸기: ag plan codex / ag code codex / ag check claude
기본값: plan·code는 claude, check는 codex
check 옵션: --setup '<명령>' (격리 평가 워크트리 준비), -m <모델>
```

`~/.zshenv`가 `~/.agents/bin`을 PATH에 넣으므로 새로 연 터미널 어디서나 이름으로 실행된다.

## 작업 등급

모든 작업에 세 역할을 쓰지 않는다. 등급은 사용자가 정하고, 애매하면 한 단계 위로 올린다.

| 등급 | 기준 | 진행 |
| --- | --- | --- |
| 0 단순 | 몇 개 파일 안의 국소 변경, 되돌리기 쉽고 테스트로 판정된다 | 역할 없이 세션 하나로 하고 끝나면 `/code-review` |
| 1 일반 | 기능 추가·버그 수정 대부분 | 진행 순서 1~3. 평가자 `합격`이고 작업자 `완료`면 사용자가 diff를 보고 `ag finish`, 그 밖이면 4번(감독관 검토) |
| 2 위험 | 인증·결제·데이터·마이그레이션·공개 API, 넓은 구조 변경 | 진행 순서 전체, `격리`, 작업자와 다른 도구로 평가(기본값 claude 작업자 → codex 평가자) |

## 진행 순서

1. `ag plan`으로 감독관을 열고 요청을 준다. 질문이 오면 답하고 `작업 지시서`를 받는다.
2. 새 터미널에서 `ag code`로 작업자를 열고 지시서를 붙여넣는다. 작업자는 끝나면 작업 경로에서 `ag report`로 작업 정보(`info.json`)를 기록하고, 보고서를 출력해 지시서와 보고서를 실행 폴더에 `brief.md`, `report.md`로 저장한다.
3. `ag check`를 실행한다. 내부에서 `ag_check`가 평가자에게 지시서와 작업 정보만 넘겨 헤드리스로 돌린다. 평가 전 트리 해시를 대조하고, 결과를 `evaluation.md`(평가 보고서 + `트리 확인`)와 `evaluation.json`(판정, 트리 경고, 평가 입력 해시)에 저장한다. 판정을 읽지 못하면 실패로 끝난다.
4. 클립보드에 복사된 `결과: <실행 폴더>`를 감독관 창에 붙여넣는다.
5. 최종 판단에 따라 이어간다.
   - `재작업`: 수정 항목을 작업자 창에 붙여넣고 끝나면 3번부터
   - `재평가`: 3번부터. 감독관이 짚은 항목을 봐야 하면 평가자를 대화형으로 열어 지시서, 작업 정보, 그 항목을 준다
   - `사용자 확인`: 답하면 감독관이 지시서를 다시 내고 2번부터
   - `승인`: `ag finish`. 편집기가 열리면 감독관이 제안한 커밋 메시지를 붙여넣는다

단계 사이에는 작업 트리를 건드리지 않는다. 트리 해시(`bin/ag_fingerprint`)가 같아야 같은 상태를 본 것이다. 평가 중 테스트가 만든 새 미추적 파일은 `--since`로 구분해 허용한다.

`ag`는 지시서나 `info.json`이 평가 때와 달라지면(재작업 뒤 `ag report`를 다시 실행하면) 그 작업을 다시 `평가 전`으로 본다.

평가자를 대화형으로 열어도 된다(`claude --agent evaluator`, `ag_codex evaluator`). 이때는 지시서와 작업자 보고서의 `작업 정보` 섹션만 옮긴다.

## 실행 방식

- `같은 트리`(기본): 세 역할이 현재 트리를 함께 본다. 작업자는 커밋하지 않고, `ag finish`가 보고서의 변경 파일을 add해 커밋한다.
- `격리`: 작업자는 `agent/<이름>` 브랜치 워크트리(`../<저장소>-<이름>`)에서 커밋하며 작업하고, 평가자는 그 커밋을 별도 워크트리(`-eval`)에서 검증한다. 메인 트리는 건드리지 않는다.
  - `ag report --isolated`는 워크트리에 커밋 안 된 변경이 있으면 거부한다.
  - 워크트리에는 `node_modules`, `.env` 같은 무시된 파일이 없어 설치·복사가 필요하다. 평가 워크트리는 `ag check --setup 'pnpm install --frozen-lockfile'`처럼 준비 명령을 줄 수 있다. 개발 서버 포트나 로컬 DB는 공유되니 동시에 띄우지 않는다.
  - Codex `workspace-write`는 `.git` 쓰기를 막는다(`codex sandbox -P :workspace`에서 `git add`, `touch .git/x` 실패 확인). 격리의 작업자는 Claude로 연다. 평가 워크트리는 `ag_check`가 샌드박스 밖에서 만들므로 평가자는 Codex여도 된다.
  - `ag finish`는 메인 트리에서 `git merge --squash agent/<이름>`, `git commit`, 두 워크트리 삭제, `git branch -D agent/<이름>`을 차례로 한다. squash로 합치므로 `<이름> N차` 작업 커밋은 히스토리에 남지 않는다.

## 실행

- Claude Code: `ag plan`은 `claude --agent supervisor`를 연다. 역할 본문이 기본 시스템 프롬프트를 대체하고 `disallowedTools`가 적용된다. 이미 열린 세션에는 반영되지 않는다.
- Codex: `ag plan codex`는 `ag_codex supervisor`를 연다. `agents/supervisor.md` 본문을 `developer_instructions`로, frontmatter의 `codex-model`·`codex-sandbox`를 `-c model`·`-s`로 넣고 하위 에이전트를 끈다. 뒤에 붙인 인자는 `codex`에 그대로 전달된다. 역할은 Codex custom agent로 등록하지 않는다. 세션 안에서 부르면 부모 세션의 샌드박스가 우선해 역할 권한이 적용되지 않기 때문이다.
- 역할 파일 확인: `ag plan`·`ag code`·`ag check`와 `ag_codex`는 세션을 열기 전에 모든 역할에 같은 규칙을 본다. `name`이 파일 이름과 같고, `description`이 있고, `disallowedTools`에 `Agent`가 있고, `tools` 허용 목록이 없고, `codex-sandbox`가 `read-only`나 `workspace-write`이고, `codex-model`이 있어야 한다. 어긋나면 열지 않는다. 역할별 쓰기 권한(`Edit`·`Write` 금지 여부)은 코드가 강제하지 않으니 `.md` diff로 검토한다. `claude --agent`를 직접 치면 이 확인을 거치지 않는다.
- 헤드리스 평가: `claude -p`는 허용 목록 밖 Bash를 모두 거부하므로 샌드박스(`sandbox.enabled`, `autoAllowBashIfSandboxed`)를 켜고 돈다. Codex 평가자도 `workspace-write` 샌드박스다. 둘 다 쓰기가 평가 경로 안으로 제한되므로 네트워크나 저장소 밖 쓰기가 필요한 검증은 `실행 못함`이 될 수 있다.

역할마다 새 세션으로 연다. `claude --continue`, `codex resume --last`는 같은 폴더의 다른 역할 대화를 이어받을 수 있으니 쓰지 않는다.

감독관·평가자의 읽기 전용이 도구로 강제되는 것은 Codex 감독관(`read-only`)뿐이다. Claude 두 역할은 Bash가 열려 있고 Codex 평가자는 `workspace-write`라 파일을 바꿀 수 있다. 나머지는 지침과 트리 해시 대조로 잡는다.

Claude Code의 rtk 훅은 `git diff`를 줄이고 `git status`의 미추적 파일을 10개로 자른다. 역할들은 `bin/ag_git`으로 원본을 본다(rtk는 `git`으로 시작하는 명령만 바꾼다).

## 파일

- `agents/*.md`: 역할의 유일한 원본. Claude Code subagent로 `~/.claude/agents/`에 심볼릭 링크하고, Codex 세션은 `ag_codex`가 본문을 읽어 넣는다
- `bin/ag`: 사람이 쓰는 진입점. 상태 표시, 역할 세션 열기, 평가 실행, 작업 정보 기록, 마무리
- `bin/ag_check`: 실행 폴더를 받아 평가자를 헤드리스로 실행 (`ag check`가 부른다)
- `bin/ag_codex`: Codex 역할 세션 실행
- `bin/ag_fingerprint`: 작업 트리 상태 해시. 해시별 파일 목록을 `/tmp/ag_fingerprint-<uid>/`(`AG_FINGERPRINT_DIR`로 변경)에 남기고, `--since <해시>`로 그 뒤 바뀐 경로를 보여준다(종료 코드 0 같음, 1 새 미추적 파일만, 2 그 밖의 변경, 3 오류)
- `bin/ag_git`: rtk 훅을 거치지 않는 `git`
- `bin/ag_lib.py`: 위 명령들이 함께 쓰는 규칙 — git 호출, 트리 해시, 실행 폴더 형식(`info.json`, `evaluation.json`), 역할 파일 규칙, 명령이 여는 역할(`COMMAND_ROLES`)

실행 폴더: `brief.md`(지시서 원문), `report.md`(작업자 보고서), `info.json`(`ag report`), `evaluation.md`·`evaluation.json`(`ag_check`), `done`(`ag finish` 완료 표시).

모델은 역할에 고정한다: 감독관·평가자는 Claude `opus`·Codex `gpt-6-astra`, 작업자는 Claude `sonnet`·Codex `gpt-5.6-terra`. 역할 설정은 모두 `.md` frontmatter에 있다: Claude는 `model`·`disallowedTools`, Codex는 `codex-model`·`codex-sandbox`(Claude Code는 모르는 키를 무시한다). 실행 때 `--model`(Claude)이나 `-m`(Codex)을 주면 그 값이 우선한다. `.md`를 고치면 별도 단계 없이 새 세션부터 두 도구에 바로 적용된다. 역할 이름을 바꾸려면 파일 이름, frontmatter `name`, `bin/ag_lib.py`의 `COMMAND_ROLES`를 함께 고치고 `~/.claude/agents/` 링크를 다시 건다.
