---
name: tdd-cycle
description: Run the full TDD cycle from spec to commit. Chains /tdd-spec -> /tdd-red -> /tdd-green -> /tdd-refactor -> /tdd-verify -> /commit. Use when asked to "/tdd-cycle" or "full TDD cycle".
---

# Cycle — 산출물을 파이프라인으로 연결하는 전체 사이클

AI는 비결정적 함수다. `/tdd-cycle`은 각 단계의 산출물을 분리하고, 그 산출물을 다음 단계의 입력으로 연결해서 제어 가능한 파이프라인으로 만든다.

## 리턴타입: 검증을 통과한 커밋 가능한 코드

## 전체 흐름

```text
요구사항 -> /tdd-spec -> ┌─> /tdd-red -> /tdd-green ─┐ -> /tdd-refactor -> /tdd-verify -> /commit
                        └──── 슬라이스마다 반복 ◀────┘
```

**red -> green 은 슬라이스 단위로 반복한다.** spec 의 Acceptance Criteria 를 한 번에
테스트로 몰아쓰지 않는다. 한 seam 에 테스트 하나 -> 최소 구현 하나 -> 다음 슬라이스.
이유는 `/tdd-red` 의 "수직 슬라이싱" 항목 참조. `/tdd-refactor` 와 `/tdd-verify` 는
슬라이스가 전부 끝난 뒤 마지막에 한 번만 돈다.

## 규칙

1. **각 단계의 SRP를 지킨다.** 한 단계에서 다른 단계의 산출물을 만들지 않는다.
2. **산출물이 행동을 만든다.** 각 단계는 자기 산출물만 만든다. `/tdd-red`는 실패하는 테스트만, `/tdd-green`은 통과하는 구현만, `/tdd-refactor`는 동작 유지 리팩터링만 다룬다.
3. **`/tdd-verify`는 최종 하네스다.** 타입, 린트, 테스트, 빌드 같은 결정적 검증은 구현 루프에 섞지 않고 마지막에 한 번에 실행한다.
4. **유저 확인이 필요한 시점에 멈춘다.** `/tdd-spec` 작성 후에는 반드시 리뷰를 받는다.
5. **각 하위 스킬의 규칙을 그대로 따른다.** 단계별 파일 수정 범위와 검증 규칙을 섞지 않는다.

## 워크플로우

```text
1. [/tdd-spec] spec.md 작성 (seam 목록 포함) -> 유저 확인 대기
2. 슬라이스 루프 — spec 의 Acceptance Criteria 를 하나씩 소진한다
   2a. [/tdd-red]   슬라이스 하나에 대한 실패 테스트 -> 올바른 이유로 FAIL 확인
   2b. [/tdd-green] 그 테스트를 통과하는 최소 구현 -> PASS + 기존 테스트 회귀 없음 확인
   2c. 남은 Acceptance Criteria 가 있으면 2a 로
3. [/tdd-refactor] 동작 유지하며 코드 정리 -> 테스트 PASS 확인 (정리할 게 없으면 no-op)
4. [/tdd-verify] 최종 결정적 검증
   - PASS -> 5단계로
   - FAIL -> 에러 성격에 따라 /tdd-green 또는 /tdd-refactor로 복귀
5. [/commit] 유저 확인 후 커밋 (commit-commands 플러그인이 제공)
```

## 에러 복귀 경로

```text
/tdd-green 실패
  -> 구현 문제면 /tdd-green에서 계속 수정
  -> 테스트 설계 문제면 유저 확인 후 /tdd-red로 복귀

/tdd-refactor 실패
  -> 동작 변경이 생겼으면 /tdd-refactor에서 수정

/tdd-verify 실패
  -> 구현/타입/빌드 문제면 /tdd-green으로 복귀
  -> 구조 정리 과정의 회귀면 /tdd-refactor로 복귀
```

## 단계 스킵

이미 완료된 단계가 있으면 그 이후 단계부터 시작할 수 있다.
유저가 스킬과 함께 넘긴 인자에서 아래 표현을 찾는다.

- `from green` -> `/tdd-spec`, `/tdd-red` 스킵
- `from refactor` -> `/tdd-spec`, `/tdd-red`, `/tdd-green` 스킵
- `from verify` -> `/tdd-spec`, `/tdd-red`, `/tdd-green`, `/tdd-refactor` 스킵

## 사이클을 건너뛰려는 합리화

에이전트는 압박을 받으면 TDD 를 우회할 이유를 만들어낸다. 아래는 전부 기각한다.

| 변명 | 실제 |
|---|---|
| "너무 단순해서 테스트 불필요" | 단순한 코드도 깨진다. 테스트 작성은 30초다. |
| "구현부터 하고 나중에 테스트" | 나중에 쓴 테스트는 즉시 통과한다. 통과만으로는 그 테스트가 버그를 잡을 수 있다는 증거가 안 된다. 이미 쓴 코드에 편향돼서, 떠올린 케이스만 검증하고 놓친 케이스는 그대로 놓친다. |
| "이미 수동으로 확인함" | 수동 확인은 기록도 재실행도 안 된다. "해보니 되던데" ≠ 검증. |
| "이미 N시간 썼는데 지우는 건 낭비" | 매몰비용이다. 그 시간은 어느 쪽을 골라도 이미 썼다. 신뢰할 수 없는 코드를 남기는 게 진짜 낭비다. |
| "참고용으로만 남기고 테스트 먼저 쓸게" | 결국 그걸 보고 맞춘다. 그건 사후 테스트다. |
| "탐색이 먼저 필요해" | 탐색은 해도 된다. 단 결과물을 버리고 TDD 로 다시 시작한다. |
| "TDD 는 교조적이고 나는 실용적" | 실용의 기준이 디버깅 시간이라면 TDD 가 실용적이다. |
| "테스트하기 어려운 걸 보니 TDD 가 안 맞음" | 테스트가 어려우면 설계가 어려운 것이다. 인터페이스를 고친다. |

예외는 유저가 명시적으로 승인할 때만 성립한다 — 버리는 프로토타입, 생성된 코드, 설정 파일.

## 파이프라인

```text
유저 요구사항 -> /tdd-cycle -> 검증 완료된 커밋 가능 코드
```
