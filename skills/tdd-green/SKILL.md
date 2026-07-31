---
name: tdd-green
description: Write minimal production code to make failing tests pass (Green phase of TDD). Use when asked to "/tdd-green" or "make tests pass". Reads failing tests and writes the minimum implementation. NEVER modifies test files.
---

# Green — 테스트를 통과하는 최소 구현

이 턴의 리턴타입: **프로덕션 코드만.** 테스트 파일은 절대 수정하지 않는다.

## 왜 테스트 수정을 금지하는가

테스트는 "계약"이다. 구현이 어려울 때 테스트를 고치면 계약 자체가 바뀌어 /tdd-red 단계의 의미가 사라진다. 테스트가 틀렸다고 판단되면 코드를 고치지 말고 유저에게 알린다.

## 규칙

1. **테스트 파일 수정 금지.** 프로덕션 코드만 생성/수정한다.
2. **실패하는 테스트를 먼저 읽는다.** 테스트가 요구하는 것만 구현한다.
3. **최소한의 코드만 작성한다.** 테스트를 통과하는 가장 단순한 구현. 미래를 위한 추가 기능 금지.
4. **구현 방법은 AI가 선택한다.** 유저가 How를 지정하지 않았다면, 맥락에 맞는 최적의 방법을 스스로 찾는다.
5. **테스트가 잘못된 것 같으면 질문한다.** 테스트를 임의로 수정하지 말고 유저에게 확인한다.

## 최소 구현이란

```typescript
// 좋음 — 테스트를 통과시키는 데 필요한 것만
async function retryOperation<T>(fn: () => Promise<T>): Promise<T> {
  for (let i = 0; i < 3; i++) {
    try { return await fn(); } catch (e) { if (i === 2) throw e; }
  }
  throw new Error('unreachable');
}

// 나쁨 — 테스트가 요구하지 않은 옵션을 미리 만든다 (YAGNI)
async function retryOperation<T>(
  fn: () => Promise<T>,
  options?: { maxRetries?: number; backoff?: 'linear' | 'exponential'; onRetry?: (n: number) => void }
): Promise<T> { /* ... */ }
```

## 워크플로우

```
1. 실패하는 테스트 파일 읽기
2. 기존 프로덕션 코드 확인
3. 최소 구현 작성
4. 관련 테스트 파일 실행 → 새 테스트 PASS 확인
5. 이번 변경이 닿는 범위의 기존 테스트 실행 → 회귀 없음 확인
6. 결과를 유저에게 보고 (남은 슬라이스가 있으면 /tdd-red 로 돌아간다)
```

## 검증 게이트

- 새 테스트: **PASS**
- **기존 테스트: 회귀 없음.** 이번 구현이 건드린 모듈의 테스트를 함께 돌린다.
  전체 스위트는 `/tdd-verify` 가 맡지만, 회귀를 여기서 잡지 못하면 리팩터링이
  얹힌 뒤에 발견돼서 원인 분리가 어려워진다.
- 출력이 깨끗한지 본다. 통과했더라도 새로 생긴 경고·에러 로그는 신호다.

PASS하지 않으면 구현을 수정한다. 테스트를 수정하지 않는다.

## 파이프라인

```
실패하는 테스트 → /tdd-green → PASS하는 구현 → /tdd-refactor
```
