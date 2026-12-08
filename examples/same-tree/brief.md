## 작업 지시서
- 작업 이름: greeting
- 목표: `app.js`가 부르는 `greeting.js`의 `greet(name)`을 만들고 테스트를 붙인다
- 범위: `greeting.js`, `greeting.test.js` (신규) / `app.js`는 읽기만
- 완료 조건: 이름을 주면 `안녕하세요, <이름>님`을 돌려준다 / 빈 이름·공백은 `손님`으로 부른다 / `app.js`는 바뀌지 않는다
- 시작 상태: HEAD, 커밋 안 된 변경 없음
- 실행 방식: 같은 트리
- 필수 확인: 테스트 실행
- 지킬 것: 의존성 추가 금지
- 가정: Node 20 내장 test runner를 쓴다
