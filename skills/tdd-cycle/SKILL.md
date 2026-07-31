---
name: tdd-cycle
description: Run the full TDD cycle from spec to commit. Chains /tdd-spec -> /tdd-red -> /tdd-green -> /tdd-refactor -> /tdd-verify -> /commit. Use when asked to "/tdd-cycle" or "full TDD cycle".
---

# Cycle — 산출물을 파이프라인으로 연결하는 전체 사이클

AI는 비결정적 함수다. `/tdd-cycle`은 각 단계의 산출물을 분리하고, 그 산출물을 다음 단계의 입력으로 연결해서 제어 가능한 파이프라인으로 만든다.

## 리턴타입: 검증을 통과한 커밋 가능한 코드

## 전체 흐름

```text
요구사항 -> /tdd-spec -> /tdd-red -> /tdd-green -> /tdd-refactor -> /tdd-verify -> /commit
```

## 규칙

1. **각 단계의 SRP를 지킨다.** 한 단계에서 다른 단계의 산출물을 만들지 않는다.
2. **산출물이 행동을 만든다.** 각 단계는 자기 산출물만 만든다. `/tdd-red`는 실패하는 테스트만, `/tdd-green`은 통과하는 구현만, `/tdd-refactor`는 동작 유지 리팩터링만 다룬다.
3. **`/tdd-verify`는 최종 하네스다.** 타입, 린트, 테스트, 빌드 같은 결정적 검증은 구현 루프에 섞지 않고 마지막에 한 번에 실행한다.
4. **유저 확인이 필요한 시점에 멈춘다.** `/tdd-spec` 작성 후에는 반드시 리뷰를 받는다.
5. **각 하위 스킬의 규칙을 그대로 따른다.** 단계별 파일 수정 범위와 검증 규칙을 섞지 않는다.

## 워크플로우

```text
1. [/tdd-spec] spec.md 작성 -> 유저 확인 대기
2. [/tdd-red] 실패하는 테스트 작성 -> FAIL 확인
3. [/tdd-green] 최소 구현 작성 -> 관련 테스트 PASS 확인
4. [/tdd-refactor] 동작 유지하며 코드 정리 -> 테스트 PASS 확인
5. [/tdd-verify] 최종 결정적 검증
   - PASS -> 6단계로
   - FAIL -> 에러 성격에 따라 /tdd-green 또는 /tdd-refactor로 복귀
6. [/commit] 유저 확인 후 커밋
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

- `$ARGUMENTS`에 `from green`이 있으면 -> `/tdd-spec`, `/tdd-red` 스킵
- `$ARGUMENTS`에 `from refactor`가 있으면 -> `/tdd-spec`, `/tdd-red`, `/tdd-green` 스킵
- `$ARGUMENTS`에 `from verify`가 있으면 -> `/tdd-spec`, `/tdd-red`, `/tdd-green`, `/tdd-refactor` 스킵

## 파이프라인

```text
유저 요구사항 -> /tdd-cycle -> 검증 완료된 커밋 가능 코드
```
