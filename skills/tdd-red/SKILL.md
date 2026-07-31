---
name: tdd-red
description: Write failing tests only (Red phase of TDD). Use when asked to "/tdd-red" or "write failing tests". Reads the spec and writes a failing test as the turn's only artifact. NEVER touches production code.
---

# Red — 실패하는 테스트 작성

이 턴의 리턴타입: **슬라이스 하나에 대한 실패하는 테스트.** 프로덕션 코드는 절대 생성하거나 수정하지 않는다.

## 왜 분리하는가

테스트와 구현을 한 턴에 요청하면, LLM의 토큰 예산이 구현 코드에 집중되고 테스트는 통과만 시키는 부실한 코드가 된다(Goal Fixation). 산출물을 테스트로 제한하면 이 턴의 역량이 테스트 품질에 집중된다.

## 수직 슬라이싱 — 몰아쓰지 않는다

spec 의 Acceptance Criteria 와 Edge Cases 를 **한 번에 전부 테스트로 옮기지 않는다.**
그건 수평 슬라이싱이고, 다음 문제가 생긴다.

- 아직 존재하지 않는 구현을 **상상해서** 검증하게 된다. 사용자 관점의 동작이 아니라
  머릿속 구조의 *형태*를 테스트하게 된다.
- 구현을 이해하기 전에 테스트 구조에 커밋해버려서, 이후 사이클에서 배운 것을 반영할 수 없다.
- 테스트가 실제 변화에 둔감해진다.

**대신 수직 슬라이스로 간다.** 테스트 하나 -> 구현 하나 -> 다음. 각 테스트는 예광탄이고,
직전 사이클에서 알게 된 것을 반영한다. 이 턴에서는 **Acceptance Criteria 하나**만 다룬다.

한 번에 여러 개를 쓰고 싶다면, 그건 대개 슬라이스를 더 잘게 쪼개야 한다는 신호다.

## Seam — 테스트를 어디에 쓸 것인가

**seam** 은 동작을 관찰하는 공개 경계다. 테스트는 seam 에 쓰고, 내부 구현에는 쓰지 않는다.

**합의되지 않은 seam 에는 테스트를 쓰지 않는다.** spec 에 seam 목록이 있으면 그것을 따르고,
없으면 테스트를 쓰기 전에 "어떤 공개 인터페이스에서 검증할지"를 유저에게 확인한다.
전부를 테스트할 수는 없다. seam 을 먼저 합의하는 것이 검증 노력을 임계 경로에 몰아주는 방법이다.

## 입력 탐색

spec을 찾는 순서:
1. `$ARGUMENTS`가 경로이면 -> 그 파일을 읽는다
2. 대화 컨텍스트에 spec이 있으면 -> 그것을 사용한다
3. 둘 다 없으면 -> 수정 대상 디렉토리에서 상위로 올라가며 `spec.md`를 찾는다
4. 못 찾으면 -> 유저에게 질문한다

## 규칙

1. **프로덕션 코드 수정 금지.** 테스트 파일(`.test.*`, `.spec.*`, `*_test.*`)만 생성/수정한다.
2. **이번 턴은 Acceptance Criteria 하나다.** 남은 것은 다음 red 사이클에서 다룬다. 위 "수직 슬라이싱" 참조.
3. **spec을 먼저 읽는다.** 이번 슬라이스에 해당하는 조건 하나를 골라 테스트로 옮긴다.
4. **구현 방법을 가정하지 않는다.** 테스트는 무엇을 해야 하는가를 검증하지, 어떻게 구현하는가는 검증하지 않는다.
5. **프로젝트의 기존 테스트 패턴을 따른다.** 테스트 프레임워크, 디렉토리 구조, 네이밍을 기존 코드에서 파악한다. 러너 실행 방법은 `package.json`의 scripts, `Makefile`, `pyproject.toml` 등에서 확인한다.
6. **불명확하면 질문한다.** 테스트 시나리오가 모호하면 코드를 쓰지 말고 유저에게 확인한다.

## 안티패턴

**구현 결합** — 내부 협력자를 모킹하거나, 비공개 메서드를 테스트하거나, 인터페이스 대신
곁길로 확인한다(인터페이스 대신 DB 를 직접 조회). 징후: 동작은 그대로인데 리팩터링하면 테스트가 깨진다.

**동어반복(tautological)** — 기대값을 코드와 같은 방식으로 계산해서, 구조적으로 항상 통과한다.
`/tdd-red` 의 FAIL 게이트를 통과하고도 영원히 코드와 불일치할 수 없는 종류의 무의미한 테스트다.
기대값은 반드시 독립적인 출처에서 온다 — 알려진 리터럴, 손으로 푼 예제, spec.

```typescript
// 나쁨 — 기대값을 구현과 같은 방식으로 재계산
const expected = items.reduce((sum, i) => sum + i.price, 0);
expect(calculateTotal(items)).toBe(expected);

// 좋음 — 독립적인 알려진 리터럴
expect(calculateTotal([{ price: 10 }, { price: 5 }])).toBe(15);
```

**모킹 대상 검증** — 코드가 아니라 목이 한 일을 확인한다.

```typescript
// 나쁨 — 이름이 모호하고, 코드가 아니라 목을 검증한다
test('retry works', async () => {
  const mock = jest.fn().mockRejectedValueOnce(new Error()).mockResolvedValueOnce('ok');
  await retryOperation(mock);
  expect(mock).toHaveBeenCalledTimes(2);
});

// 좋음 — 이름이 동작을 서술하고, 실제 코드의 결과를 검증한다
test('실패한 작업을 3회까지 재시도한다', async () => {
  let attempts = 0;
  const operation = () => { attempts++; if (attempts < 3) throw new Error('fail'); return 'success'; };
  const result = await retryOperation(operation);
  expect(result).toBe('success');
  expect(attempts).toBe(3);
});
```

## 워크플로우

```text
1. spec.md 또는 요구사항 읽기 -> 이번 슬라이스로 다룰 조건 하나 선택
2. seam 확인 (spec 에 없으면 유저에게 질문)
3. 관련 기존 테스트 파일 확인 + 러너 실행 방법 파악
4. 그 조건 하나에 대한 실패 테스트 작성
5. 테스트 러너 실행 -> 아래 검증 게이트 통과 확인
6. 어떤 슬라이스를 다뤘고 무엇이 남았는지 유저에게 보고
```

## 검증 게이트

새 테스트가 **FAIL** 하는 것만으로는 부족하다. 세 가지를 모두 확인한다.

1. **error 가 아니라 fail 이다.** 임포트 실패나 문법 오류로 터진 것은 RED 가 아니다.
   에러면 고치고 다시 돌려서 정상적으로 실패하게 만든다.
2. **실패 메시지가 예상과 일치한다.** 무엇이 어떻게 다른지 읽고, 의도한 단언에서
   실패했는지 확인한다.
3. **기능이 없어서 실패한다.** 오타·잘못된 경로·설정 문제로 인한 실패는 RED 가 아니다.

기존 테스트가 PASS하는 것은 정상이다.
새 테스트가 **이미 PASS 한다면** 아무것도 검증하지 않는 테스트이므로 수정한다.

실패 이유를 설명할 수 없다면 아직 RED 가 아니다.

## 파이프라인

```text
spec.md -> /tdd-red -> 슬라이스 1개의 실패하는 테스트 -> /tdd-green -> (남은 조건 있으면) /tdd-red
```
