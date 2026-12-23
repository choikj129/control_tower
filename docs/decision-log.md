# 결정 이력
형식은 `~/.claude/decision.md`를 따른다.

- Q1 (차단) 요구사항 승인 → 승인 — 사용자가 시작 글에서 정함. 적용: requirements/waiting-list-requirements.md (2026-12-23)
- Q2 (차단) 웹에서 답할 수 있는 곳 → 이 PC의 브라우저에서만 — 사용자가 시작 글에서 정함. 적용: requirements/waiting-list-requirements.md, planning/waiting-list-service.md (2026-12-23)
- Q3 (차단) 휴대폰 알림에 담는 내용 → 프로젝트 이름과 종류만, 질문 내용은 보내지 않음 — 사용자가 시작 글에서 정함. 적용: requirements/waiting-list-requirements.md (2026-12-23)
- Q4 (차단) AI 오피스와의 관계 → 별개의 서비스, 오피스의 화면과 코드를 가져오거나 고치지 않음 — 사용자가 시작 글에서 정함. 적용: requirements/waiting-list-requirements.md, CLAUDE.md (2026-12-23)
- Q5 (차단) 서비스 이름 → 관제탑 — 사용자가 시작 글에서 정함. 적용: 모든 문서 (2026-12-23)
- Q6 (차단) 연결 실험용 서버 켜기 → 허락(127.0.0.1에만 열고, 끝나면 끄고 시험용 훅도 지움) — 사용자가 시작 글에서 정함. 적용: research/connection-test.md (2026-12-23)
- Q7 (차단) 연결 실험 뒤 고친 범위 → 세 가지 모두: "자리 비움"(W17) 빼기, 끝난 세션에 답 전하기(W16)는 사용자가 허락 문장을 적은 프로젝트에서만, 선택 질문 창으로 묻게 하는 규칙(W28) 더하기 — 권한과 질문 창이 바로 뜨고, 훅의 글은 미리 허락해야 답으로 받아들여지고, 기다림이 끝내면서 남긴 질문에 몰려 있음. 적용: requirements/waiting-list-requirements.md (2026-12-23)
- Q8 (차단) 1단계 요구사항 세 곳 고치기 → 세 곳 모두: 답이 없어도 되는 제안은 나중에 볼 것으로 보내기, 멈추고 남긴 질문을 결정 문서의 질문 앞에 두기, 닫힌 세션의 답하지 않은 질문은 나중에 볼 것에 남기기 — 답할 것 목록에 답할 것만 두고 앱을 껐다 켤 때 놓치지 않으려고. 적용: requirements/waiting-list-requirements.md, design/data-and-rules.md (2026-12-23)
- Q9 (차단) 1단계 화면 확정 → 견본으로 확정하지 않고 화면 디자인은 따로 진행 — 사용자가 정함. 디자인이 확정될 때까지 화면은 구현하지 않음. 적용: design/screen.md, planning/waiting-list-start-prompt.md (2026-12-23)
- Q10 (차단) 전역 설정에 더하기 → 훅 8칸, 선택 질문 창으로 묻게 하는 규칙, 지시를 돕는 스킬 kickoff를 모두 더함. 구현이 끝나고 꺼짐·멈춤 시험을 통과한 뒤에 넣음 — 규칙은 시험에서 8번 가운데 8번 지켜짐. 적용: design/global-settings.md, design/kickoff-skill.md (2026-12-23)
- Q11 (차단) 휴대폰 알림을 받을 곳 → 지금 쓰는 ntfy 주제를 함께 씀 — 휴대폰에서 새로 할 일이 없음. 적용: design/global-settings.md (2026-12-23)
- Q12 (차단) 화면 디자인 → 확정: 세션마다 대화방이 하나인 메신저 모양, 프로젝트마다 서비스 로고 같은 심볼과 색 — 사용자가 시안을 여러 번 고쳐 정함. 오피스 화면과 캐릭터는 쓰지 않음. 적용: design/screen.md, design/mockup.html (2026-12-23)
- Q13 (차단) 프로젝트 로고를 붙이고 바꾸는 방법 → 자동으로 붙이고 화면에서 심볼, 색, 내 이미지로 바꿀 수 있게 함 — 프로젝트가 늘어도 할 일이 없음. 요구사항 W29로 더함. 적용: requirements/waiting-list-requirements.md, design/screen.md, design/data-and-rules.md, design/mockup.html (2026-12-23)
- Q14 (차단) 웹에서 답하기를 어디까지 앞당길지 → 작업 도중의 선택 질문과 결정 문서의 질문만 1단계로 옮김. 권한 허용·거부와 쉬는 세션 깨우기는 2주 써 본 뒤 정함. 선택 질문의 답을 기다리는 훅 한 칸을 전역 설정에 더하고, 결정 문서의 답 줄을 쓰는 것도 함께 승인 — 질문 대부분이 선택 질문으로 오고, 권한과 깨우기는 쓸 일에 비해 위험이 큼. 적용: requirements/waiting-list-requirements.md, design/web-answer.md, design/global-settings.md (2026-12-23)
- Q15 (차단) 웹에서 답하는 칸의 모양 → 확정: 질문 말풍선 안에서 고르거나 직접 쓰고, 보낸 답은 내 말풍선과 도착 표시로 보임 — 질문이 여러 개여도 어느 질문의 답인지 헷갈리지 않음. 적용: design/screen.md, design/mockup.html (2026-12-23)
- Q16 (차단) 세 번째 검증에서 남은 문제를 한 번 더 고칠지 → 한 번 더 고치기: worktree의 결정 문서까지 읽고, 고친 문서 목록을 저장하고, 빠진 말을 다시 막은 뒤 고친 곳만 다시 검증 — 앱에서만 승인할 일은 어떤 경로로도 웹에서 승인하지 않는다는 요구사항(W20)을 지키려고. 적용: design/web-answer.md, tower/app.py, tower/watch.py (2026-12-23)
