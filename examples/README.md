# 예시 실행 산출물

이 폴더의 파일은 손으로 쓴 문서가 아니라 실제로 돈 파이프라인의 출력이다. 다만 이 저장소를 만든 환경에는 `claude`·`codex` CLI가 없어서, 두 도구의 호출 계약(인자·stdin·exit code)만 흉내내는 스텁 평가자로 실행했다.

- 진짜인 것: `info.json`의 트리 해시, `ag_check`가 붙인 `## 트리 확인`, `evaluation.json`의 판정 파싱·해시 대조, `gates.json`의 게이트 판단. 모두 `bin/ag`·`bin/ag_check`가 실제로 계산했다.
- 스텁인 것: `evaluation.md`의 평가 본문(판정 문장과 완료 조건 서술). 실제 평가자 모델의 출력이 아니다.
- 경로만 `~/projects/demo`, `~/.local/state/agents-harness/...`로 바꿨다. 해시는 그대로다. `info.json`의 `repo` 값(`demo-6c1a2f3e`)은 저장소 경로에서 만든 폴더 이름이라 경로를 바꾸면 값도 달라지므로, 읽기 좋은 예시 값으로 바꿨다.

## same-tree/ — 같은 트리 작업 한 건

`app.js`가 부르는 `greeting.js`와 `greeting.test.js`를 추가한 작업이다. 파일 순서대로 읽으면 흐름이 보인다.

| 파일 | 만든 주체 | 보여주는 것 |
| --- | --- | --- |
| `brief.md` | 감독관 | 지시서(완료 조건, 시작 상태, 실행 방식) |
| `report.md` | 작업자 | 보고서와 `## 작업 정보`(해시 포함) |
| `info.json` | `ag report` | 작업 경로, 커밋, 평가 대상 트리 해시 |
| `evaluation.md` | 평가자 + `ag_check` | 판정과 근거, 그리고 실제로 다시 계산한 트리 확인 |
| `evaluation.json` | `ag_check` | 읽어낸 판정, 트리 경고, 평가 입력 해시 |
| `gates.json` | `ag finish` | 머지 직전에 다시 확인한 해시와 결정, 그리고 결과 커밋 |

핵심은 `info.json`의 `tree_hash`, `evaluation.json`의 `start_hash`/`end_hash`, `gates.json`의 `eval_tree_hash`/`current_tree_hash`가 모두 같은 값이라는 점이다. 이 등식이 이 도구가 파는 유일한 보증이다.

## drift-refused/ — 평가 뒤에 트리가 바뀐 경우

평가가 끝난 뒤 `app.js`를 고치고 `ag finish --force`를 실행한 기록이다. `gates.json`의 `decision`이 `refused-tree`이고 `fatal`에 바뀐 경로가 남는다. `--force`로도 넘지 못한다.
