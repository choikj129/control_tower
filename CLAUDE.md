# 관제탑
Claude 데스크톱 앱의 여러 세션 가운데 **사용자의 답을 기다리는 일만** 한 목록에 모아 알리고, 답을 그 세션에 돌려주는 서비스.
지금 단계: **0단계 연결 실험이 끝났다. 다음은 1단계 설계와 화면 견본**(시작 프롬프트 2번). 서비스 본체는 아직 만들지 않는다.

## 문서
| 문서 | 언제 읽나 |
|---|---|
| docs/requirements/waiting-list-requirements.md | 무엇을 만들고 어떻게 확인하는지. 다른 문서와 다르면 이것이 우선 |
| docs/planning/waiting-list-service.md | 서비스 설명, 훅 연결 방법(7절), 실험 방법(8절) |
| docs/planning/waiting-list-start-prompt.md | 다음 단계 세션에 붙여 넣을 글 |
| docs/research/connection-test.md | 연결 실험의 준비, 순서, 결과 |
| docs/research/wait-pattern.md | 어떤 기다림이 얼마나 많은지, 다시 재는 법 |
| docs/decision-log.md | 이미 정한 것. 작업 전에 확인한다 |
| docs/decision.md | 사용자의 답을 기다리는 질문과 검토할 가정 |

## 지킬 것
- 앱 세션의 동작을 막거나 늦추지 않는다. 도구가 꺼지면 앱은 평소처럼 움직여야 한다. 실패를 승인으로 다루지 않는다.
- `~/.claude/` 아래는 읽기만 한다. 바꾸려면 내용을 보여 주고 승인받는다.
- 서버는 `127.0.0.1`에만 연다. 포트 8765와 8770은 다른 도구가 쓴다.
- 질문·지시 내용은 이 PC 밖으로 보내지 않는다. 휴대폰 알림에는 프로젝트 이름과 종류만 담는다.
- `C:\project\integrate_decisions`(AI 오피스)의 코드와 화면을 가져오거나 고치지 않는다.
- Claude Code에 관한 사실은 공식 문서(code.claude.com/docs)로 확인한다. 문서에 없는 방법은 보조로만 쓴다.
