# 경로 스코프 규칙 예시

파일명은 적용 대상을 알 수 있게 짓는다. 예: `api-routes.md`, `db-access.md`, `styling.md`

레포 루트 `AGENTS.md`의 구조 표에서 이 파일을 가리키면,
에이전트가 해당 경로를 만질 때 찾아 읽는다.

## 적용 대상

`src/server/api/**`

## 규칙

- 구체적으로. "좋은 코드를 짜라" 같은 건 토큰 낭비다.
- 설명보다 **작동하는 예제**를 넣는다. 에이전트는 패턴을 복사한다.

```ts
// 이 레포에서 라우트 핸들러는 항상 이 형태다
export const POST = withAuth(async (req, { user }) => {
  const body = schema.parse(await req.json())
  return Response.json(await service.create(user.id, body))
})
```

## 하지 말 것

- (실제 사고 사례만)
