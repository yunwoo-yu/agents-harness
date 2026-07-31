---
name: tdd-verify
description: Run all deterministic verification gates as a final harness before commit. Use when asked to "/tdd-verify" or "check everything". This is the final integrated verification pass after /tdd-green and /tdd-refactor.
---

# Verify — 최종 결정적 하네스

비결정적 AI 출력을 결정적 도구로 최종 검증한다. `/tdd-verify`는 구현 중간 루프가 아니라, `/tdd-green`과 `/tdd-refactor`를 거친 뒤 마지막에 한 번 전체를 확인하는 단계다.

## 이 단계가 필요한 이유

AI는 비결정적 함수다. `/tdd-green`에서 테스트를 통과했더라도, `/tdd-refactor`에서 구조를 바꾸면서 린트 에러가 생기거나 타입이 깨지거나 빌드가 실패할 수 있다. 각 단계의 부분 검증만으로는 부족하므로 최종 통합 검증이 필요하다.

핵심 원칙: **AI가 AI 출력을 검증하지 않는다.** 검증은 반드시 결정적 도구(컴파일러, 테스트 러너, 린터, 빌드)로만 한다.

## 리턴타입: 검증 결과 리포트. 코드를 수정하지 않는다.

## 검증 항목

프로젝트의 `package.json`, `Makefile`, `pyproject.toml` 등을 읽어서 사용 가능한 도구를 파악하고, 존재하는 것만 실행한다.

| 순서 | 게이트 | 예시 |
|------|--------|------|
| 1 | 타입 체크 | `tsc --noEmit`, `mypy`, `pyright` |
| 2 | 린터 | `eslint`, `biome`, `ruff`, `golangci-lint` |
| 3 | 포맷터 체크 | `prettier --check`, `black --check` |
| 4 | 테스트 | `vitest`, `jest`, `pytest`, `go test` |
| 5 | 빌드 | `npm run build`, `cargo build` |

## 규칙

1. **코드를 수정하지 않는다.** 검증만 수행한다.
2. **게이트 하나가 실패해도 나머지를 전부 실행한다.** 첫 실패에서 멈추지 않는다.
   타입 에러 때문에 테스트 결과를 못 보면 복귀-재실행 왕복이 늘어난다.
   한 번에 전체 그림을 만들어 유저가 우선순위를 정할 수 있게 한다.
   (빌드가 타입 체크에 의존해 실행 자체가 불가능한 경우처럼, 선행 게이트 실패로
   실행이 불가능한 항목은 `SKIP` 으로 표기하고 이유를 적는다.)
3. **실패 시 구체적인 에러를 보고한다.** 어떤 게이트에서 무슨 에러가 났는지 명확히 알려 다음에 `/tdd-green` 또는 `/tdd-refactor`로 안전하게 복귀할 수 있게 한다.
4. **최종 하네스임을 유지한다.** 이 단계를 `/tdd-green`의 대체 루프로 사용하지 않는다.
5. **없는 게이트는 없다고 보고한다.** 프로젝트에 린터가 없으면 `N/A` 로 적는다.
   조용히 빼면 통과한 것처럼 읽힌다. 검증 수단 자체가 없다면 그 사실이 가장 중요한 보고다.

## 결과 형식

```text
## Verify Results

| Gate       | Status | Details                          |
|------------|--------|----------------------------------|
| Type Check | FAIL   | src/cart.ts:42 TS2345            |
| Lint       | PASS   | No warnings                      |
| Format     | N/A    | 포맷터 설정 없음                  |
| Tests      | FAIL   | 2 failed / 40 passed             |
| Build      | SKIP   | 타입 체크 실패로 실행 불가         |

Overall: FAIL — /tdd-green 으로 복귀
```

## 파이프라인

```text
정리된 코드 -> /tdd-verify -> PASS -> /commit
                      -> FAIL -> /tdd-green 또는 /tdd-refactor로 복귀
```
