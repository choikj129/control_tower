# 관제탑
Claude 데스크톱 앱의 여러 세션 가운데 **사용자의 답을 기다리는 일만** 한 목록에 모아 알리고, 답을 그 세션에 돌려주는 서비스.
지금 단계: **1단계를 만들어 확인했고 2주 사용 중이다**(2026-12-24 ~ 2027-01-07). 끝나면 시작 프롬프트 4번으로 판단한다. 선택 질문과 결정 문서에 웹에서 답하기도 1단계에 들어 있다(Q14). 최근 7일에 한 일을 보이는 "최근 작업"과 "예약 작업" 탭은 2026-12-26에, CPU·메모리 관제와 과부하 알림은 2026-12-28에 더했다(W21, W33, W39~W48, W54). push·PR·병합 명령의 권한은 2026-12-28부터 웹에서도 허용·거부한다(W14). 화면 디자인은 모두 확정됐다(Q12, Q15, Q20, Q22, Q36).

## 문서
| 문서 | 언제 읽나 |
|---|---|
| docs/requirements/waiting-list-requirements.md | 무엇을 만들고 어떻게 확인하는지. 다른 문서와 다르면 이것이 우선 |
| docs/requirements/resource-watch-requirements.md | CPU·메모리 관제와 알림(W39~W48, W54)을 고칠 때 |
| docs/design/resource-watch.md, mockup-usage.html | 사용량 재기, 세션 찾기, 과부하 규칙, 알림, 화면의 설계와 견본 |
| docs/planning/waiting-list-service.md | 서비스 설명, 훅 연결 방법(7절), 실험 방법(8절) |
| docs/planning/waiting-list-start-prompt.md | 다음 단계 세션에 붙여 넣을 글 |
| docs/design/architecture.md | 구조, 훅, 상태 맞추기, 보안, 고장 났을 때 |
| docs/design/data-and-rules.md | 자료 모양, 사라짐·합치기·순서·알림 규칙 |
| docs/design/screen.md, mockup.html | 확정한 화면 설계와 눌러 볼 수 있는 견본 |
| docs/design/web-answer.md | 웹에서 답하기: 답을 전하는 길, 앱에서만 승인할 일, 만들기 전에 한 시험의 결과 |
| docs/design/global-settings.md, kickoff-skill.md | 전역 설정에 더할 것과 되돌리는 방법, 스킬 글 |
| docs/guide/how-it-works.md | 지침, 스킬, 훅, 서버가 어떻게 이어져 움직이는지 한 번에 볼 때 |
| harness/README.md | 로컬 하네스(`~/.claude/`)에 넣는 훅, 지침, 스킬, 결정 문서 양식의 원본을 고칠 때 |
| docs/guide/usage.md | 켜고 끄기, 전역 설정에 넣고 되돌리기, 이상할 때, 알려진 한계 |
| docs/design/traceability.md | 요구사항마다 설계한 곳과 시험 방법 |
| docs/research/ask-window-test.md | 선택 질문 창으로 묻게 하는 규칙의 시험 결과 |
| docs/research/resource-watch-test.md | 가볍게 재는 방법과 세션 알림의 시험 결과 |
| docs/research/connection-test.md | 연결 실험의 준비, 순서, 결과 |
| docs/research/phase1-check.md | 1단계 확인 결과, 2주 사용의 날짜와 견줄 값, 확인하지 못한 것 |
| docs/research/wait-pattern.md | 어떤 기다림이 얼마나 많은지, 다시 재는 법 |
| docs/research/question-pattern.md | 하루에 무엇을 얼마나 묻는지, 질문을 줄이는 규칙, 다시 재는 법 |
| docs/research/review-methods.md | 리뷰 병목을 줄이는 방법의 조사 결과, 관제탑에 옮길 만한 것과 맞지 않는 것 |
| docs/planning/review-methods-plan.md | 그 방안 네 가지를 만들 때. 기준값, 순서, 방안마다 요구사항 초안과 사용자가 정할 것. 아직 승인 전이다 |
| docs/decision-log.md | 이미 정한 것. 작업 전에 확인한다 |
| docs/decision.md | 사용자의 답을 기다리는 질문과 검토할 가정 |

## 지킬 것
- 앱 세션의 동작을 막거나 늦추지 않는다. 도구가 꺼지면 앱은 평소처럼 움직여야 한다. 실패를 승인으로 다루지 않는다. 예외는 마무리 상자의 질문을 지시마다 한 번 돌려보내 창으로 묻게 하는 것 하나다(W55).
- `~/.claude/` 아래는 읽기만 한다. 바꾸려면 내용을 보여 주고 승인받는다.
- 서버는 `127.0.0.1`에만 연다. 포트 8765와 8770은 다른 도구가 쓴다.
- 질문·지시 내용은 이 PC 밖으로 보내지 않는다. 예외는 휴대폰 알림 하나이고, 프로젝트 이름, 종류, 질문의 제목만 담는다(Q3 변경). 과부하 알림에는 질문 대신 사용량 숫자, 세션 이름, 원인인 프로그램의 이름과 개수를 담는다(Q30, Q38).
- `C:\project\integrate_decisions`(AI 오피스)의 코드와 화면을 가져오거나 고치지 않는다.
- Claude Code에 관한 사실은 공식 문서(code.claude.com/docs)로 확인한다. 문서에 없는 방법은 보조로만 쓴다.
