---
name: tdd-spec
description: Write a specification document for a feature or change. Use when asked to "write a spec", "define requirements", or before starting a TDD cycle. Produces a markdown spec with context (Why), goal (What), acceptance criteria, and edge cases. Never includes implementation details (How).
---

# Spec — 명세 작성

이 턴의 리턴타입: **spec.md 파일 하나.**

## 입력

`/tdd-spec $ARGUMENTS` — 인자가 있으면 그것을 요구사항으로 사용한다. 없으면 유저에게 질문한다.

## 출력 위치

`$ARGUMENTS`로 경로를 지정하지 않는 한, 수정 대상 코드와 같은 디렉토리에 `spec.md`로 저장한다. 예: `src/components/nickname/spec.md`.

## 왜 How를 쓰면 안 되는가

"이벤트를 캐치해서 처리하면 어때?" 같은 방법론 힌트를 주면, AI는 그 앵커에 고착(Goal Fixation)되어 더 나은 해결책을 탐색하지 않는다. Why(맥락)와 What(목표)만 주면 AI가 스스로 최적의 기술을 선택한다.

## 규칙

1. **의도를 먼저 파악한다.** 유저의 요구사항이 불명확하면 코드를 쓰지 말고 질문부터 한다.
2. **Why와 What만 쓴다.** 구현 방법(How)은 절대 포함하지 않는다. 이유는 위에 서술.
3. **Acceptance Criteria는 테스트로 검증 가능해야 한다.** "좋은 UX" 같은 모호한 기준 금지.
4. **Edge Cases를 반드시 포함한다.** 높은 천장의 문제는 여기서 나온다. 빈 입력, 특수문자, 네트워크 에러, 동시 요청, 경계값 등.
5. **기존 코드를 먼저 읽는다.** 관련 파일을 확인한 뒤 명세를 작성한다.
6. **유저에게 확인받는다.** 명세 작성 후 반드시 유저에게 리뷰를 요청하고, 승인 전까지 다음 단계로 넘어가지 않는다.

## Seam 식별 — 테스트를 어디에 쓸 것인가

**seam** 은 동작을 관찰하는 공개 경계다. spec 단계에서 seam 을 정하고 유저 확인을 함께 받는다.
전부를 테스트할 수는 없으므로, 검증 노력을 임계 경로와 복잡한 로직에 몰아주기 위한 합의다.

- 이 기능의 공개 인터페이스는 무엇인가
- 그중 어디에서 동작을 검증할 것인가
- 내부 구현 세부는 테스트 대상이 아니다

여기서 합의된 seam 이 `/tdd-red` 의 입력이 된다. 합의되지 않은 seam 에는 테스트를 쓰지 않는다.

## 디자인 참조 (해당 시)

유저가 디자인 URL/파일을 제공하고 이를 읽을 수단(Figma MCP 등)이 있을 때만 적용한다.

**원시값(#3B82F6, 16px)을 spec에 그대로 쓰지 않는다.** 원시값을 쓰면 `/tdd-green`에서
코드베이스의 기존 추상화를 무시하고 하드코딩한다(Goal Fixation). 프로젝트의 기존 디자인
토큰 체계를 파악해 번역해서 기록하고, 매핑되는 토큰이 없으면 "새 토큰 정의 필요"로 적는다.
원시값은 참조용으로만 괄호에 넣는다.

## 산출물 구조

```markdown
# [Feature Name]

## Context (Why)
- 이 기능이 필요한 배경과 동기
- 해결하려는 문제

## Design Reference (디자인 참조가 있을 경우)
- URL: [link]
- 핵심 디자인 토큰: 프로젝트 토큰으로 번역해서 기록 (원시값은 괄호에 참조용)
- 컴포넌트 구조: 파악한 계층 구조

## Goal (What)
- 달성하려는 결과를 구체적으로 서술
- 유저 관점에서 기대하는 동작

## Seams (테스트 경계)
- 검증할 공개 인터페이스와 그 이유
- 테스트하지 않기로 한 영역과 그 이유

## Acceptance Criteria
> /tdd-red 가 하나씩 슬라이스로 소진한다. 순서는 의존성 순으로 둔다.
- [ ] 검증 가능한 조건 1
- [ ] 검증 가능한 조건 2
- [ ] (디자인 기준) 시각적 검증 조건

## Edge Cases
- 구체적 예외 상황 나열

## Out of Scope
- 이번에 하지 않는 것을 명시
```

## 파이프라인

```
[유저 요구사항] → /tdd-spec → spec.md → /tdd-red
```

이 spec.md가 이후 /tdd-red의 입력이 된다.
