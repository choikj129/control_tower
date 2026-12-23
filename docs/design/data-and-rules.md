# 1단계 설계: 자료와 규칙

구조는 [구조와 연결](architecture.md)에, 답을 전하는 규칙은 [웹에서 답하기](web-answer.md)에 있다. 여기 규칙은 모두 코드로 쓰고 AI를 부르지 않는다.

## 1. 종류
| 종류 | 값 | 알아내는 곳 | 어디에 보이나 |
|---|---|---|---|
| 권한 요청(계획 승인 포함) | `permission` | `PermissionRequest` | 지금 답할 것 |
| 선택 질문 | `question` | `PermissionRequest`(`AskUserQuestion`) | 지금 답할 것 |
| 멈추고 남긴 질문 | `closing` | 마무리 요약의 `blocked`가 참이고 `Stop`이 옴(보조) | 지금 답할 것 |
| 작업을 막는 결정 | `decision` | 결정 문서의 답 없는 질문 | 지금 답할 것 |
| 실패로 멈춤 | `failure` | `StopFailure` | 지금 답할 것 |
| 무엇인지 모르는 기다림 | `unknown` | 상태가 `waiting`인데 받은 훅이 없음 | 지금 답할 것 |
| 닫힌 세션에 남은 질문 | 위의 종류 그대로, 상태만 `closed` | 세션이 닫힘(3절) | 나중에 볼 것(맨 위, 펼쳐 둠) |
| 끝내면서 한 제안 | `proposal` | 마무리 요약에 `ask`가 있고 `blocked`가 아님(보조) | 나중에 볼 것 |
| 가정 검토 | `assumption` | 결정 문서의 검토 대기 가정 | 나중에 볼 것(건수) |
| 완료 보고 | `done` | `Stop`. 최근 24시간, 세션마다 마지막 하나 | 나중에 볼 것(건수) |

### "끝내면서 남긴 질문"을 둘로 나눈 까닭 (Q8)
- 시험에서 결정이 필요한 일은 8번 모두 창으로 물었고, 끝에 남은 것은 "이것도 할까요?" 같은 제안이었다([규칙 시험](../research/ask-window-test.md)). 제안은 답하지 않아도 일이 멈추지 않으므로 요구사항 4절의 "나중에 볼 것"에 맞는다.
- 지난 30일에도 끝내면서 남긴 질문 425번 가운데 멈추고 기다린 것은 146번이었다([사용 패턴](../research/wait-pattern.md)). 나누지 않으면 답할 것 목록에 제안이 두 배로 섞인다.
- **문서에 없는 도구에 기대는 정도:** 결정은 창으로 묻게 하는 규칙(W28)이 핵심이고, 마무리 요약은 규칙이 지켜지지 않았을 때를 메우는 보조다. 이 도구가 사라져도 권한, 선택 질문, 결정 문서, 실패는 그대로 나온다. 글을 보고 질문인지 짐작하지 않는다.

## 2. 저장하는 모양
```sql
CREATE TABLE session (
  id TEXT PRIMARY KEY, name TEXT, cwd TEXT, project TEXT,
  state TEXT,            -- working | waiting | resting | ended | unknown
  last_prompt TEXT, step TEXT, transcript_path TEXT,
  turn_started_at REAL, moved_at REAL, checked_at REAL);
CREATE TABLE item (
  key TEXT PRIMARY KEY,  -- 세션 ID + 종류 + 내용의 해시. 결정은 문서 경로 + 질문 번호
  kind TEXT, project TEXT, session_id TEXT, title TEXT, detail TEXT,
  questions TEXT,        -- 선택 질문의 모양(JSON). 비밀값을 가린 것. 답할 때 쓰는 원래 입력은 메모리에만 둔다
  doc_path TEXT, doc_no TEXT, merged_into TEXT,
  since REAL, urgent INTEGER DEFAULT 0, answer_in TEXT DEFAULT 'app',
  answer_why TEXT,       -- app인 이유
  answer_state TEXT,     -- sent | received | failed | saved | save_failed. 답의 글은 저장하지 않는다
  answered_in TEXT,      -- app | web
  state TEXT,            -- waiting | closed(닫힌 세션에 남음) | gone
  gone_at REAL, gone_why TEXT, notified_at REAL, notify_skip TEXT);
CREATE TABLE event (at REAL, session_id TEXT, name TEXT, note TEXT);  -- 원문 없이 이름과 시각
CREATE TABLE source (name TEXT PRIMARY KEY, ok_at REAL, fail_at REAL, why TEXT);
CREATE TABLE logo (
  project TEXT PRIMARY KEY, auto_symbol INTEGER, auto_color INTEGER,  -- 자동으로 붙인 것
  symbol INTEGER, color INTEGER, image TEXT);                         -- 지금 쓰는 것. image는 data/logos 안의 파일 이름
```
- 프로젝트 이름은 `C:\project` 바로 아래 폴더 이름이다. 그 밖의 폴더는 마지막 폴더 이름을 쓴다.
- `gone_why`, `notified_at`, `answer_why`, `answered_in`은 2주 뒤 판단(요구사항 9절)에 쓴다.

## 3. 상태가 바뀌는 규칙
| 온 것 | 세션 | 항목 |
|---|---|---|
| `UserPromptSubmit`, 사람이 쓴 글 | 일하는 중. 마지막 지시와 시작 시각을 남김 | 이 세션의 항목을 모두 지움(결정 문서 항목은 남김) |
| `UserPromptSubmit`, 자동 글(아래 설명) | 일하는 중. 마지막 지시는 그대로 | 그대로 |
| `PermissionRequest` | 기다리는 중 | 권한 요청이나 선택 질문을 만듦 |
| `PostToolUse`의 `AskUserQuestion`, `ExitPlanMode` | 일하는 중 | 그 항목을 지움. 웹에서 보낸 답과 같으면 웹에서 답한 것, 아니면 앱에서 답한 것 |
| `PostToolUse`의 `Write`, `Edit` | 일하는 중 | 결정 문서면 다시 읽고, 새 질문에 이 세션을 적음 |
| 마무리 요약 | 그대로 | `Stop`이 올 때까지 들고 있음 |
| `Stop` | 쉬는 중. `background_tasks`가 있으면 일하는 중 | 들고 있던 요약으로 `closing`, `proposal`, `done` 가운데 하나를 만듦. 세션마다 하나이고 새것이 앞엣것을 바꿈 |
| `StopFailure` | 쉬는 중 | 실패를 만듦. 이유는 6절의 표로 풀어 씀 |
| `Interrupt` | 쉬는 중 | 권한 요청과 선택 질문을 지움 |
| `SessionEnd`, 또는 상태 목록에서 두 번 이어서 안 보임 | 닫힘 | 권한 요청과 모름을 지움. 선택 질문, 멈추고 남긴 질문, 실패는 "닫힌 세션에 남은 질문"으로 옮김 |
| 상태가 `waiting`에서 벗어남 | 읽은 값대로 | 그보다 먼저 생긴 권한 요청과 선택 질문을 지움 |
| 상태가 `waiting`인데 항목이 없음(3초 뒤 다시 봐도) | 기다리는 중 | 모름을 만듦 |
| 결정 문서에 답이 생기거나 질문이 없어짐 | - | 그 결정을 지움 |

- **10초 안에 사라지기(W9):** 선택 질문은 훅으로 바로, 권한 허락은 3초 간격의 상태 읽기로 안다. 거부는 `Interrupt`로 바로 안다. 결정 문서는 5초 간격이다.
- **자동 글 가리기:** 맨 앞의 `<system-reminder>…</system-reminder>`를 떼고 본다. 남은 글이 없거나, `<task-notification`, `<side-sessions-event`, `<ci-monitor-event`로 시작하거나, 앱이 다시 켜질 때 보내는 "The app was quit while you were working."으로 시작하면 사람이 쓴 지시가 아니다.
- **닫힌 세션(Q8):** 앱을 껐다 켜면 답하지 않은 질문이 끊기고, 쉬던 세션은 열 때까지 상태 목록에 나오지 않는다([규칙 시험](../research/ask-window-test.md)). 그냥 지우면 모르고 지나간다(WP1). 답할 것에서는 빼되 "닫힌 세션에 남은 질문"으로 나중에 볼 것의 맨 위에 펼쳐 둔다. 선택 질문도 여기에 남긴다. 권한 요청은 남기지 않는다. 다시 하려면 Claude가 새로 요청하기 때문이다.
- **남은 질문이 없어지는 때:** 같은 세션 ID, 또는 같은 폴더의 같은 이름 세션에 새 지시나 새 질문이 생길 때. 아니면 7일 뒤. 다시 켠 세션은 ID가 바뀔 수 있어 이름도 함께 본다.
- 한 세션에서 권한 요청 둘이 겹치면 어느 것이 풀렸는지 알 수 없다. 상태가 `waiting`인 동안 둘 다 남긴다.

## 4. 합치기와 순서
### 합치기 (W8)
세션이 결정 문서에 질문을 올리고 창으로도 물으면 두 곳에서 잡힌다. 아래가 모두 맞을 때만 합친다.
1. 이번 차례에 **그 세션이 그 결정 문서를 고쳐서** 질문이 새로 생겼다(훅으로 확인).
2. 새로 생긴 질문 수와 창의 질문 수가 같다. 또는 창이나 마무리 글에 그 질문 번호나 제목이 그대로 있다.

합치면 세션 쪽 항목을 보이고 "결정 문서에도 있어요"를 붙인다. 세션 쪽이 사라져도 문서에 답이 없으면 결정 항목이 다시 나온다. 조건이 하나라도 안 맞으면 둘 다 보인다.

### 순서 (W7, Q8)
급하다고 표시한 것 → 권한 요청·선택 질문·모름 → **멈추고 남긴 질문** → 작업을 막는 결정 → 실패. 같은 종류는 오래된 것부터.
- 멈추고 남긴 질문을 결정 문서 앞에 둔다. 세션이 열려 있어 답하면 바로 이어지기 때문이다. 결정 문서에는 며칠 된 질문도 있어 오래된 순서로 섞으면 위를 차지한다.
- 급하다는 표시는 화면에서 켜고 끈다.

## 5. 모름 (W13)
| 모르는 것 | 보이는 글 |
|---|---|
| 세션이 기다리는데 무엇인지 놓침 | "답을 기다리고 있어요. 무엇을 묻는지는 받지 못했어요" + 종류(`waitingFor`를 풀어 쓴 것) |
| 상태 읽기가 3번 이어서 실패 | 위쪽 띠: "세션 상태를 확인하지 못하고 있어요. 마지막 확인 4분 전". 항목은 지우지 않고 "지금도 기다리는지 몰라요"를 붙임 |
| 세션이 일하다 쉬는데 훅이 하나도 안 옴 | 위쪽 띠: "앱에서 신호가 오지 않아요. 설정에 훅이 있는지 확인해 주세요" |
| 결정 문서 양식을 모름 | 나중에 볼 것: "읽지 못한 결정 문서 2개"와 경로 |

기다리는 일이 없을 때의 "기다리는 일이 없어요"는 **모르는 것이 하나도 없을 때만** 보인다. 상태를 읽지 못하거나, 신호가 끊겼거나, 처리하지 못한 신호가 있으면 "빠진 일이 있을 수 있어요"라고 한다.

## 6. 쉬운 말로 바꾸기 (W6)
| 받은 것 | 제목 |
|---|---|
| 테스트 명령(`pytest`, `npm test`, `gradlew test` 등) | 테스트를 실행해도 될까요? |
| `git push` | 원격 저장소에 올려도 될까요? |
| `rm`, `del`, `Remove-Item` | 파일을 지워도 될까요? |
| 그 밖의 `Bash`, `PowerShell` | Claude가 붙인 설명 + "을(를) 실행해도 될까요?". 설명이 없으면 "명령을 실행해도 될까요?" |
| `Write`, `Edit` | `<파일 이름>`을 고쳐도 될까요? |
| `ExitPlanMode` | 이 계획대로 진행해도 될까요? |
| `mcp__…` 그 밖의 도구 | "다른 앱의 기능을 써도 될까요?" |
| 실패 `rate_limit` | 사용 한도에 걸려 멈췄어요 |
| 실패 `server_error` | 서버 오류로 멈췄어요 |
| 실패 `authentication_failed`, `billing_error` 등 | 로그인이나 결제를 확인해야 해요 |
| 그 밖의 실패 | 오류로 멈췄어요 |

원래 명령은 제목 아래에 그대로 보인다. 선택지 이름의 `(Recommended)`, `(권장)`은 떼고 "권장" 표시로 바꾼다. 결정 문서는 "제안" 칸을 권장안으로 보인다.

## 7. 알림 (W10)
- 생긴 지 2분이 지나도 기다리는 항목을 한 번 알린다. `notified_at`을 남겨 되풀이하지 않는다.
- 같은 10초에 알릴 것이 여럿이면 하나로 묶는다.
- 글: `workout_coach: 선택 질문 1건`, 여럿이면 `workout_coach: 선택 질문 1건 / time_tracker: 권한 요청 2건`. 이 두 가지(프로젝트 이름, 종류와 건수) 말고는 넣지 않는다.
- 알리지 않는 것: 나중에 볼 것, 다른 도구가 이미 알린 결정, 서버를 켰을 때 이미 1시간 넘은 것.
- **이미 알린 결정:** `integrate_decisions`가 결정 문서의 새 차단형 질문을 바로 알린다. 그 프로젝트의 결정 항목과, 그 결정과 합친 세션 항목은 알리지 않는다. 알림에서 빠진 `ai_capabilities`의 결정은 관제탑이 알린다.
- 앱도 보고 있지 않은 세션이 끝나면 PC 알림을 띄운다. 관제탑은 PC 알림을 만들지 않는다.

## 8. 일하는 중인 세션 (W11)
- 프로젝트마다 한 줄이다. 같은 프로젝트에 둘 이상이면 가장 최근에 움직인 것을 보이고 "외 1개"를 붙인다.
- 마지막 지시: 첫 줄 80자까지. 가린 뒤 저장한다.
- 지금 하는 일: 앱 작업 목록의 진행 중인 항목(보조). 없으면 칸을 비우지 않고 "하는 일은 알 수 없음"이라고 쓴다.
- 움직인 지: 마지막 훅 시각과 대화 기록 파일의 수정 시각 가운데 늦은 것. 파일은 열지 않는다. 경로(`transcript_path`)는 훅이 주는 공식 값이다.

## 9. 앱에서 열기 (W12)
공식 링크는 찾지 못했다([외부링크] [Desktop](https://code.claude.com/docs/en/desktop)). 이 PC에서 열린 적이 있는 `claude://claude.ai/epitaxy/<앱 세션 ID>`를 쓰고, 옆에 **"이름과 폴더 복사"를 늘 함께 둔다.** 앱 세션 ID를 못 찾으면 복사만 보인다. ID는 `~/.claude/sessions/<pid>.json`에서 읽기만 한다. 둘 다 문서에 없는 방법이라 보조다.

## 10. 프로젝트 로고 (W29)
- 심볼 12개, 색 8짝을 화면 코드에 넣어 둔다. 그림과 색은 [견본](mockup.html)의 것을 쓴다.
- **자동으로 붙이기:** 프로젝트가 처음 나왔을 때 한 번 정하고 저장한다. 아직 쓰지 않은 심볼과 색을 앞에서부터 고른다. 심볼이나 색이 모자라면 가장 적게 쓴 것을 고르되, 심볼과 색의 짝은 겹치지 않게 한다(96가지). 96개를 넘으면 겹칠 수 있다.
- **바꾸기:** 심볼, 색, 이미지를 따로 바꾼다. 누르면 바로 저장되고 그 프로젝트의 모든 자리에 적용된다. 사용자가 다른 프로젝트와 같은 것을 고르면 막지 않는다.
- **이미지:** PNG, JPEG, WebP만 받는다. 화면에서 가운데를 256x256으로 잘라 PNG로 바꾼 뒤 보낸다. 서버는 PNG가 맞는지와 크기(512KB까지)를 확인하고 `data/logos/`에 자기가 지은 이름으로 저장한다. SVG는 코드가 들어갈 수 있어 받지 않는다.
- 이미지를 써도 방의 색은 고른 색 짝을 쓴다. 심볼을 다시 고르면 이미지는 쓰지 않는다.
- **처음으로:** 자동으로 붙였던 심볼과 색으로 돌아가고 이미지 파일을 지운다.
- 로고는 30일이 지나도 지우지 않는다. 이미지 파일을 읽지 못하면 심볼을 보인다.
