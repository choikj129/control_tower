# 로컬 하네스 설정

관제탑이 제대로 움직이려면 이 PC의 Claude Code 전역 설정(`~/.claude/`, Windows에서는 `%USERPROFILE%\.claude\`)에 훅, 지침, 스킬이 있어야 한다. 이 폴더에 그 원본이 있다. 설치 전체의 순서는 [README](../README.md#설치하기)를 따른다.

전역 설정이므로 **모든 프로젝트의 새 세션**에 적용된다.

## 무엇을 어디에 넣나

| 이 폴더의 파일 | 들어갈 곳 | 하는 일 | 없으면 | 넣는 방법 |
|---|---|---|---|---|
| [hooks.json](hooks.json) | `~/.claude/settings.json`의 `hooks` | 세션에서 생긴 일을 관제탑에 알리고 웹의 답을 세션에 돌려준다. 마무리 상자의 질문은 창으로 다시 묻게 한다(13칸) | 무엇을 묻는지 모르고, 선택 질문에 웹에서 답할 수 없다 | `install` |
| [claude-md/ask-rule.md](claude-md/ask-rule.md) | `~/.claude/CLAUDE.md` | 결정이 필요하면 글로 끝내지 않고 선택 질문 창으로 묻게 한다 | 질문이 글로만 남아 목록에 나오지 않을 수 있다 | `install` |
| [skills/kickoff/SKILL.md](skills/kickoff/SKILL.md) | `~/.claude/skills/kickoff/SKILL.md` | `/kickoff <할 일>`: 일을 시작하기 전에 빠진 것만 묻는다 | 관제탑은 그대로 움직인다 | `install` |
| [decision.md](decision.md) | `~/.claude/decision.md` | 결정 문서(`docs/decision.md`)의 양식. 관제탑이 읽을 수 있는 모양이다 | 결정 문서의 질문이 목록에 나오지 않는다. 선택 질문은 그대로 나온다 | 직접(선택) |
| [claude-md/decision-rule.md](claude-md/decision-rule.md) | `~/.claude/CLAUDE.md` | 위 양식으로 결정 문서를 쓰게 한다 | 위와 같다 | 직접(선택) |
| [claude-md/push-rule.md](claude-md/push-rule.md) | `~/.claude/CLAUDE.md` | push를 말로 묻지 않고 push 명령의 권한 창 하나로 승인받게 한다. push·PR·병합 명령을 따로 실행하게 한다 | 같은 push를 말로 한 번, 권한 창으로 한 번 묻는다. 다른 일과 섞인 명령은 앱에서 답한다 | 직접(선택) |

`install`은 저장소 폴더에서 실행하는 `python -m tower install`이다. 이미 있는 설정은 바꾸지 않고 더하기만 한다. 원본은 `~/.claude/backups/control-tower/`에 복사한다.

## 결정 문서 규칙 넣기 (선택)

프로젝트마다 `docs/decision.md`에 질문을 모아 두고 웹에서 답하려면 넣는다. 선택 질문만 쓸 것이면 건너뛴다.

1. 양식을 복사한다. 같은 이름의 파일이 이미 있으면 덮어쓰지 말고 내용을 견줘 합친다.
   ```powershell
   if (Test-Path "$HOME\.claude\decision.md") { "이미 있어요. 직접 견줘 합쳐 주세요." } else { New-Item -ItemType Directory -Force "$HOME\.claude" | Out-Null; Copy-Item harness\decision.md "$HOME\.claude\decision.md" }
   ```
2. [claude-md/decision-rule.md](claude-md/decision-rule.md)의 글을 `~/.claude/CLAUDE.md`에 붙여 넣는다. 파일이 없으면 만든다. 비슷한 규칙이 이미 있으면 하나만 남긴다.

## push·PR·병합을 웹에서 허용하기 (선택)

웹에서 허용하거나 거부할 수 있는 것은 push·PR 만들기·병합만 하는 명령이다. [claude-md/push-rule.md](claude-md/push-rule.md)의 세 줄을 `~/.claude/CLAUDE.md`에 붙여 넣으면 세션이 이 명령을 따로 실행해 웹에서 답할 수 있는 경우가 늘어난다. 강제 push는 앱에서만 답한다.

**먼저 볼 것.** 이 규칙은 push를 말로 묻지 않고 권한 창을 승인으로 삼는다. `~/.claude/settings.json`의 `permissions.ask`에 `Bash(git push *)` 같은 규칙이 있어 push마다 권한 창이 뜰 때만 넣는다. 그 규칙이 없으면 승인 없이 push될 수 있으므로 첫 두 줄은 빼고 마지막 줄만 넣는다. 까닭과 잰 값은 [질문 수](../docs/research/question-pattern.md)에 있다.

## 내게 맞게 고치기

| 고칠 것 | 방법 |
|---|---|
| 질문 창 규칙, `kickoff` 스킬 | ① `python -m tower uninstall` ② 이 폴더의 파일 고치기 ③ `python -m tower install` |
| 결정 문서 규칙과 등급 기준, push 규칙 | `~/.claude/`에 넣은 것을 바로 고친다. `install`과 `uninstall`은 이것을 건드리지 않는다 |
| 훅 | `kickoff`와 같은 순서. 아래 "바꾸면 안 되는 것"을 지킨다 |

- **지우고 나서 고친다.** 관제탑은 더한 글을 원본과 견줘 알아본다. 먼저 고치면 옛 규칙이 남은 채 새 규칙이 또 들어가고, 스킬은 바뀌지 않는다.
- `git pull`로 이 폴더가 바뀔 때도 같다: `uninstall` → `git pull` → `install`.
- `~/.claude/`의 규칙이나 스킬을 직접 고쳤으면 `uninstall`이 지우지 않고 남겨 둔다. 직접 지운다.

**바꾸면 안 되는 것**
- `hooks.json`의 주소(`http://127.0.0.1:8780/...`)와 `<훅 토큰>` 자리. 주소로 관제탑의 훅을 알아본다. 토큰은 PC마다 달라 `install`이 채운다.
- `hooks.json`의 제한 시간. 앞의 두 종류(1초, 2초)를 늘리면 관제탑이 멈췄을 때 세션이 그만큼 늦어진다. `/hook/ask`의 3600초를 줄이면 웹에서 답할 수 있는 시간이 줄어든다.
- `decision.md` 양식의 제목(`### Q<번호>. 제목`), 항목 이름(`- 배경:`, `- 제안:`, `- 선택지:`), `※ 답변:`. 관제탑이 이 모양을 읽는다.

## 직접 넣기

`install`을 쓰지 않고 손으로 넣을 때만 본다.

1. 설정 파일을 백업한다.
2. 관제탑을 한 번 켜면 `data/tokens.json`이 생긴다. 그 안의 `hook` 값이 훅 토큰이다. 이 값은 git이나 대화에 올리지 않는다.
3. `hooks.json`의 이벤트마다 그 목록의 칸을 `~/.claude/settings.json`의 같은 이벤트 목록 **맨 뒤에** 더하고, `<훅 토큰>`을 위의 값으로 바꾼다. 이미 있는 훅은 지우지 않는다.
4. `claude-md/ask-rule.md`의 글을 `~/.claude/CLAUDE.md`에 붙여 넣는다.
5. `skills/kickoff/SKILL.md`를 `~/.claude/skills/kickoff/SKILL.md`로 복사한다.

## 확인하고 되돌리기

- **확인:** 앱에서 새 세션을 열고 `선택 질문 창으로 점심 메뉴를 물어봐`라고 시킨다. 관제탑의 "기다리는 일"에 그 질문이 나오면 된다.
- **되돌리기:** `python -m tower uninstall`은 훅, 질문 창 규칙, `kickoff` 스킬만 지운다. 결정 문서 규칙, push 규칙, `~/.claude/decision.md`는 직접 지운다.
- 급하면 관제탑을 끄기만 해도 된다. 세션은 평소처럼 움직인다.

## 참고

- 훅의 형식과 이벤트: [Hooks](https://code.claude.com/docs/en/hooks)
- `~/.claude/`의 설정 파일: [Settings](https://code.claude.com/docs/en/settings)
- 데스크톱 앱과 명령줄이 설정을 함께 쓴다: [Desktop](https://code.claude.com/docs/en/desktop#coming-from-the-cli)
- 더한 까닭과 세션에 생기는 일: [전역 설정에 더할 것](../docs/design/global-settings.md)
