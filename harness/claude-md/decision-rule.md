## 사용자 검토 사항
- `docs/decision.md` 작성·수정 시 `~/.claude/decision.md`를 준수한다.
- 사용자 결정이 필요하면 `~/.claude/decision.md`의 등급 기준으로 차단형/비차단형을 먼저 정한다. 애매하면 차단형.
- 차단형은 decision.md "질문"에 올리고 멈춘다. 비차단형은 권장안으로 진행하고 "가정"에 진행한 안·되돌리는 방법을 남긴다.
- 처리한 질문·가정은 decision.md에서 지우고 `docs/decision-log.md`에 한 줄로 남긴다. 작업 시작 전 decision-log.md를 확인해 이미 정한 사항을 다시 묻지 않는다.
