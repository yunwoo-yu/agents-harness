---
name: tdd-refactor
description: Refactor production code while keeping all tests passing (Refactor phase of TDD). Use when asked to "/tdd-refactor" or "clean up the code". Improves code quality without changing behavior. Tests must stay green throughout.
---

# Refactor — 테스트 유지하며 코드 정리

이 턴의 리턴타입: **개선된 프로덕션 코드.** 테스트 결과는 변하지 않아야 한다.

## 규칙

1. **동작을 바꾸지 않는다.** 리팩토링 전후로 테스트 결과가 동일해야 한다.
2. **테스트를 먼저 실행한다.** 리팩토링 전 현재 상태가 모두 PASS인지 확인한다(기준선).
3. **작은 단위로 변경한다.** 한 번에 하나의 리팩토링. 변경 후 즉시 테스트 실행.
4. **개선 방향은 AI가 판단한다.** 유저가 특정 방향을 지시하지 않았다면, 코드를 읽고 가장 효과적인 개선을 스스로 선택한다.
5. **불필요한 추가 금지.** 요청하지 않은 기능, 주석, 타입 어노테이션을 덧붙이지 않는다.

## 워크플로우

```
1. 테스트 러너 실행 → 전부 PASS 확인 (기준선)
2. 코드 개선 (중복 제거, 네이밍 개선, 구조 정리 등)
3. 테스트 러너 실행 → 전부 PASS 확인
4. 결과를 유저에게 보고
```

## 검증 게이트

- 테스트: 리팩토링 전과 동일하게 **모두 PASS**

## 파이프라인

```
PASS하는 구현 → /tdd-refactor → 정리된 코드 → /tdd-verify
```
