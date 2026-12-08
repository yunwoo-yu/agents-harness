## 판정
합격 — 완료 조건 세 개를 모두 충족했고 차단·주요 결함이 없다.

## 완료 조건
- `greeting.js`가 이름을 받아 인사 문자열을 돌려준다: 충족 — `greeting.js:2`
- `greeting.test.js`가 빈 이름과 공백을 검사한다: 충족 — `greeting.test.js:7`
- `app.js`의 기존 동작이 바뀌지 않았다: 충족 — diff에 `app.js` 변경 없음

## 결함
- 없음

## 직접 검증
- `node --test` → 실행 못함 — 이 캡처 환경에 node가 없다. 테스트 파일은 정적으로 읽었다.

## 트리 확인 (ag_check)
- 평가 경로: ~/projects/demo
- 트리 해시: 시작 d75e97cba4dfcbce9c316b33d17fd25302ac0fc6 / 종료 d75e97cba4dfcbce9c316b33d17fd25302ac0fc6
- 바뀐 경로: 없음
