# 1단계 설계: 전역 설정에 더할 것

상태: 승인(2026-12-23, Q10·Q11, 답을 기다리는 훅은 Q14). **2026-12-23에 세 가지를 모두 넣었다**(WN8). 원래 있던 훅 27칸은 같은 자리에 그대로이고, 다른 설정과 전역 `CLAUDE.md`의 다른 글도 달라지지 않았다. 되돌리는 방법은 [사용 안내](../guide/usage.md)에 있다.
원래 있던 훅과 글은 한 줄도 바꾸지 않고 더하기만 한다. 넣는 글의 원본은 모두 [harness/](../../harness/README.md)에 있고, 이 문서와 다르면 원본을 따른다.

| 바꿀 곳 | 더하는 것 | 넣는 때 |
|---|---|---|
| `~/.claude/settings.json` | 훅 12칸(아래 1절) | 8칸은 서버가 다 만들어지고, 꺼진 상태와 멈춘 상태의 시험을 통과한 뒤. 답을 기다리는 두 칸(`Bash`는 2026-12-28에 더함)은 [웹에서 답하기](web-answer.md) 8절의 시험도 통과한 뒤. 과부하를 알리는 두 칸은 따로 승인받고 넣는다 |
| `~/.claude/CLAUDE.md` | 선택 질문 창으로 묻게 하는 규칙(2절) | 위와 같은 날. 비교가 흐려지지 않게 한다 |
| `~/.claude/skills/kickoff/SKILL.md` | [지시를 돕는 스킬](kickoff-skill.md) | 위와 같은 날 |

## 1. 훅
각 이벤트의 목록 **맨 뒤에** 한 칸씩 더한다. `<훅 토큰>`은 이 PC에서 만든 무작위 값으로 바꾼다. 문서와 git에는 적지 않는다.
```json
{
  "PermissionRequest": [
    {"hooks": [H]},
    {"matcher": "AskUserQuestion", "hooks": [W]},
    {"matcher": "Bash", "hooks": [W]}
  ],
  "PostToolUse": [
    {"matcher": "AskUserQuestion|ExitPlanMode|Write|Edit", "hooks": [H]},
    {"matcher": "mcp__ccd_turn__(wrap_up|update_plan)", "hooks": [H]},
    {"matcher": "Bash|PowerShell", "hooks": [L]}
  ],
  "PostToolUseFailure": [{"matcher": "Bash|PowerShell", "hooks": [L]}],
  "UserPromptSubmit": [{"hooks": [H]}],
  "Stop": [{"hooks": [H]}],
  "StopFailure": [{"hooks": [H]}],
  "Interrupt": [{"hooks": [H]}],
  "SessionEnd": [{"hooks": [H]}]
}
```
`H`는 모두 같다. `W`는 웹의 답을 기다리는 두 칸, `L`은 과부하를 알리는 두 칸이다.
```json
{"type": "http", "url": "http://127.0.0.1:8780/hook", "timeout": 2, "headers": {"X-Tower-Token": "<훅 토큰>"}}
```
```json
{"type": "http", "url": "http://127.0.0.1:8780/hook/ask", "timeout": 3600, "headers": {"X-Tower-Token": "<훅 토큰>"}}
```
```json
{"type": "http", "url": "http://127.0.0.1:8780/hook/load", "timeout": 1, "headers": {"X-Tower-Token": "<훅 토큰>"}}
```

**모든 프로젝트의 앱 세션에 생기는 일**
- 관제탑이 켜져 있으면 지시, 권한 요청, 질문, 차례의 마지막 글이 이 PC의 관제탑에 전해진다. 밖으로 나가지 않는다.
- 꺼져 있으면 훅이 바로 실패하고 세션은 평소처럼 이어진다. 대화 기록 파일에는 연결 실패가 남는다(연결 실험에서 본 것).
- 연결은 되는데 답이 없는 고장이면 위 도구를 쓸 때마다 최대 2초 늦는다.
- 명령(`Bash`, `PowerShell`)이 끝날 때마다 과부하의 원인인지 묻는다. 원인인 세션만 줄여 달라는 글을 과부하마다 한 번 받는다. 관제탑이 멈춘 고장이면 명령마다 최대 1초 늦는다.
- 선택 질문에서는 관제탑이 최대 55분 동안 웹의 답을 기다린다. 앱의 창은 그동안에도 떠 있고 먼저 답한 쪽이 적용된다. 데스크톱 앱이 아닌 세션(터미널 등)은 기다리지 않는다.

## 2. 선택 질문 창 규칙
`~/.claude/CLAUDE.md`의 "사용자 검토 사항" 절 뒤에 `harness/claude-md/ask-rule.md`의 글을 그대로 더한다.
```markdown
## 결정을 물을 때
- 사용자가 답해야만 일을 이어 갈 수 있으면, 글로 질문을 남기고 끝내지 말고 그 자리에서 선택 질문 창(`AskUserQuestion`)으로 묻는다. 답을 받으면 같은 차례에서 이어 간다.
- 결정 문서(`docs/decision.md`)에 올리는 질문이면 문서에 먼저 쓰고 이어서 창으로 묻는다. "올리고 멈춘다"는 창을 띄우고 답을 기다린다는 뜻이다. 답을 받으면 문서에도 반영한다.
- 창의 글만 읽고 고를 수 있게 쓴다. 선택지는 2~4개, 권장안을 맨 앞에 둔다.
- 일을 마친 뒤에 물을 것도 마무리 질문(`wrap_up`의 질문과 단추)이나 글로 남기지 말고 창으로 묻는다. push·PR·merge 승인, 다음 단계의 선택이 그렇다. 마무리 상자에는 요약만 쓴다.
- 답이 없어도 되는 것은 묻지 않는다. 완료 보고, 해도 그만인 제안, 비차단형 가정은 질문이 아닌 문장으로 보고에 적는다.
- 창을 쓸 수 없거나 사용자가 창을 닫으면 글로 남기고 멈춘다.
```
- 전역 규칙의 "차단형은 decision.md에 올리고 멈춘다"와 부딪치지 않게, 문서에 먼저 쓰고 이어서 창으로 묻는다고 적었다.
- 2026-12-28에 일을 마친 뒤의 질문도 창으로 묻게 바꿨다. 마무리 질문은 웹에서 고른 답을 세션에 바로 전하지 못하기 때문이다. 바꾼 글은 아직 시험하지 않았다.
- 처음 글의 시험 결과는 [규칙 시험](../research/ask-window-test.md)에 있다. 시험은 프로젝트의 `CLAUDE.md`에 넣고 했다. 전역에 넣었을 때도 같은지는 구현 단계에서 다른 프로젝트 하나로 확인한다.

## 3. 휴대폰 알림
`integrate_decisions`가 쓰는 ntfy 주제를 함께 쓴다(Q11). 휴대폰에서 새로 할 일이 없다. 구현할 때 그 값을 이 프로젝트의 `config.local.json`(git에 올리지 않음)에 옮겨 적는다.

## 4. 넣는 순서와 되돌리는 방법
1. `settings.json`과 `CLAUDE.md`를 `~/.claude/backups/control-tower/`에 복사한다.
2. `python -m tower install`이 더할 내용을 보여 주고, 확인을 받은 뒤 더한다. JSON을 다시 읽어 원래 훅이 하나도 달라지지 않았는지 비교해 보인다.
3. 되돌리기: `python -m tower uninstall`이 주소가 `http://127.0.0.1:8780/hook`, `/hook/ask`, `/hook/load`인 훅, 더한 규칙 글, `kickoff` 스킬만 지운다. 다른 훅은 건드리지 않는다. 그 뒤에 사용자가 고친 내용이 있을 수 있어 백업을 통째로 덮어쓰지 않는다.
4. 급할 때는 관제탑을 끄기만 해도 된다. 세션은 평소처럼 움직인다.
