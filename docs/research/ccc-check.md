# CCC 다시 확인: 직접 만들지 않아도 되는가

2026-12-23에 [CCC](https://github.com/amirfish1/ccc)의 문서와 소스만 읽었다. 설치하거나 실행하지 않았다.
기준: 커밋 `b1ba40fc83`, 최신 배포 v7.9.0(2026-12-22). 근거의 파일과 줄은 이 커밋의 것이다.

## 결론
**1단계(W5~W13)를 거의 채우지 못한다. 직접 만드는 쪽을 유지한다.**
Windows의 앱 세션에서 기다림을 안정적으로 알아내지 못하고, 내용을 뺀 알림과 결정 문서 읽기가 없다.

## 요구사항과 비교
| 요구사항 | CCC | 근거 |
|---|---|---|
| 앱 세션의 기다리는 일 모으기(W5) | 일부. 앱 세션을 목록에 넣는 코드는 있다. 살아 있는지를 `ps`로만 확인해, Windows에서는 마지막 훅 뒤 30분이 지나면 기다림이 사라진다 `[추정]` | `session_graph.py:3412, 3906`, `server.py:12100, 54654` |
| 질문, 선택지, 기다린 시간(W6) | 일부. 질문과 선택지는 있고, 기다린 시간은 찾지 못했다(마지막 활동 시각만) | `server.py:32553`, `app.js:25465` |
| 끝내면서 남긴 질문(W5, W7) | 일부. 영어 문구로 점수를 매긴다. 한국어는 물음표로 끝날 때 위주로 잡힌다 `[추정]` | `server.py:54421` |
| 결정 문서와 합치기(W8) | 없음 | `docs/decision-inbox.md:111, 161` |
| 2분 뒤 휴대폰 알림, 이름과 종류만(W10) | 일부. 세션 이름, 폴더, 질문 전문이 나간다. 내용을 빼는 설정은 찾지 못했다 | `docs/oncall.md:176-193` |
| 앱의 그 세션 열기(W12) | 일부. `claude://resume?session=`을 연다. Windows에서 되는지는 문서와 코드가 다르다 | `session_graph.py:4807`, `docs/install.md:150` |
| 접속 토큰(WN3) | 없음. `127.0.0.1`에만 열지만 `Origin`이 없는 요청은 통과한다 | `SECURITY.md:5-26` |
| 밖으로 보내지 않기(WN4) | 하루 한 번 사용 통계를 보낸다. 끌 수 있다 | `docs/telemetry.md:21-70` |

## 그 밖에
- 관리자가 Windows 시험 환경이 없다고 밝혔다([#142](https://github.com/amirfish1/ccc/issues/142)). Windows 시작 오류가 열려 있다([#235](https://github.com/amirfish1/ccc/issues/235)).
- 모든 도구 호출에 훅을 건다(`docs/agent-config-consent.md:11`). 관제탑은 필요한 도구에만 건다.
- 배울 점: `claude://resume?session=` 주소. 앱에서 시작한 세션이 그대로 열리는지는 확인하지 않았다. 공식 문서에서 찾지 못한 방법이라 보조로만 쓸 수 있다.

## 확인한 방법
웹 검색은 하지 않고 저장소의 파일, 이슈, 코드 검색만 썼다. 검색어: `windows is:issue`, `windows desktop`, `claude desktop`, `hooks windows`, `AskUserQuestion`, `ntfy`, `open_session_in_claude_desktop`, `claude_desktop_visibility_backfill`, `"agents --json"`, `"ps.exe" OR tasklist OR CreateToolhelp32Snapshot`.
