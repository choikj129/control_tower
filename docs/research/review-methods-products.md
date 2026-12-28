# 사람의 승인·답변 병목을 줄이는 방법: 제품, 공식 문서, 엔지니어링 글

하위 조사의 원문이다. 합친 결론과 관제탑에 맞는지는 [리뷰 병목을 줄이는 방법](review-methods.md)에 있다. 여기서 확인하지 못했다고 한 "`PermissionRequest`가 `AskUserQuestion`에서 오는지"는 이 PC의 [연결 실험](connection-test.md)에서 이미 확인했다.

조사일 2026-12-28. 출처 표기에서 `cc:`는 `https://code.claude.com/docs/en/`을 줄인 것이다(예: `cc:hooks` = https://code.claude.com/docs/en/hooks).
**[읽음]** 은 페이지를 열어 확인한 것, **[못 읽음]** 은 검색 요약이나 2차 자료로만 본 것이다. "다른 제품"과 "사람 개입 프레임워크" 두 절은 하위 조사(서브에이전트 2개)가 읽고 돌려준 내용이고, 그중 Cursor 개명과 Codex 문서 이전 두 가지만 내가 다시 열어 확인했다.

## 요약

- 공식 자료가 공통으로 말하는 방향은 "묻는 횟수를 줄이고, 남은 질문만 사람이 본다"이다. Anthropic은 사용자가 권한 창의 93%를 그냥 승인한다는 수치를 근거로 든다 [읽음].
- Claude Code에서 묻는 횟수를 줄이는 수단은 넷이다: 자동 모드(분류기), 권한 규칙(allow·ask·deny), Bash 샌드박스, 훅(`PreToolUse`·`PermissionRequest`의 결정). 네이티브 Windows에서는 Bash 샌드박스를 쓸 수 없다(WSL2 필요) [읽음].
- 자동 모드를 켜도 `ask` 규칙, `AskUserQuestion`, 사용자 상호작용이 필수인 MCP 도구는 계속 묻는다. 공식 문서는 "자동 모드 + push·PR에만 `ask` 규칙"을 사람 확인 지점으로 권한다 [읽음].
- 훅으로 바꿀 수 있는 것이 생각보다 많다: `PermissionRequest`가 규칙을 추가(`updatedPermissions`)하거나 모드를 바꿀 수 있고, `PreToolUse`가 `AskUserQuestion`의 답을 채울 수 있고, `Stop` 훅이 턴을 이어 가게 할 수 있다(연속 8회 상한) [읽음].
- 멀리서 답하는 공식 수단은 Remote Control(대화 기록이 Anthropic 서버에 저장됨)과 Channels(연구 미리보기, CLI 플래그로 시작)이다. 둘 다 "PC 밖으로 내보내지 않는다"는 조건과 맞지 않는다 [읽음].
- 다른 제품은 격리 환경(클라우드 VM·샌드박스)에서 묻지 않고 돌리고, 사람의 판단을 계획 승인 한 번과 PR 검토로 모으며, 자동 리뷰가 먼저 거른다 [추정: 하위 조사가 읽은 제품 문서들의 공통점].
- 프레임워크 쪽에서 옮길 만한 패턴은 네 가지 답(승인·수정·거절·직접 답), 묶어 답하기, 시간제한과 기본 답, 도구별 정책 자동 승인, "항상 허용"이다.
- 확인하지 못한 것: 최근 3개월 변경 기록 전체(2026-12-14~12-24 분만 읽음), `PermissionRequest`가 `AskUserQuestion`에서 발화하는지, 데스크톱 앱에서 Channels·agent view·`/fewer-permission-prompts`가 되는지.

## Claude Code 공식 기능

| 기능 | 줄이는 것 | 데스크톱 앱에서 되나 | PC 밖으로 나가는 것 | 한계 | 출처 | 읽음 여부 |
|---|---|---|---|---|---|---|
| 자동 모드(`auto`). 분류기 모델이 실행 전에 행동을 보고 위험한 것만 막는다. 순서: 권한 규칙 → 작업 폴더 안 읽기·편집 자동 승인 → 나머지는 분류기 | 일상적인 권한 창 대부분 | 된다. Code 탭 모드 선택기. 모델 요건(Opus 4.6 이상, Sonnet 4.6 이상, Haiku 5.5, Fable)이 있다. `/permissions`의 Auto mode 탭은 데스크톱에 없어 `~/.claude/settings.json`의 `autoMode`를 직접 고친다. 터미널·VS Code는 v2.1.283부터 자동 모드로 시작한다(데스크톱의 시작 모드는 폴더별로 기억한 값 또는 `defaultMode`) | 분류기가 사용자 메시지, CLAUDE.md, 도구 호출을 모델 제공자에게 보낸다(기본 분류기 모델 Sonnet 5). 세션이 이미 쓰는 경로와 같다 | `ask` 규칙, `AskUserQuestion`, `requiresUserInteraction` MCP 도구, 일부 커넥터 첫 파일 전송은 계속 묻는다. 3회 연속 또는 총 20회 막히면 다시 묻는다(값 변경 불가). `Bash(*)` 같은 넓은 allow 규칙은 자동 모드에서 꺼진다. `autoMode` 설정은 프로젝트 설정에서 읽지 않는다. 문서가 안전을 보장하지 않는다고 적는다 | `cc:permission-modes`, `cc:auto-mode-config`, `cc:desktop` | [읽음] |
| 자동 모드 설정(`autoMode.environment`·`allow`·`soft_deny`·`hard_deny`, `/auto-mode-setup`, `claude auto-mode defaults/config/critique`) | 분류기가 일상 작업을 반복해서 막는 일 | 설정 파일은 공유된다. `/auto-mode-setup`의 데스크톱 동작은 문서에서 찾지 못함 | 위와 같음 | 글로 쓴 규칙이라 결과가 결정적이지 않다. 목록마다 `"$defaults"`를 넣지 않으면 내장 규칙이 사라진다 | `cc:auto-mode-config` | [읽음] |
| 권한 규칙 `allow`·`ask`·`deny`, "Yes, and don't ask again"(Bash는 저장소 루트의 `.claude/settings.local.json`에 저장) | 같은 명령을 다시 묻는 일 | 된다(`settings.json` 공유) | 없음 | 평가 순서는 deny → ask → allow이고 구체성은 순서를 바꾸지 않는다. `ask`가 더 구체적인 `allow`보다 먼저다. 복합 명령은 모든 하위 명령이 허용돼야 한다. `git -C <dir> push`는 `Bash(git push *)`에 걸리지 않는다. Bash 규칙은 보안 경계가 아니다 | `cc:permissions`, `cc:auto-mode-config` | [읽음] |
| `/fewer-permission-prompts`. 최근 대화 기록에서 자주 쓴 읽기 전용 Bash·MCP 호출을 찾아 `.claude/settings.json` 허용 목록에 넣는다 | Manual 모드의 읽기 전용 명령 창 | 공식 문서에서 찾지 못함 | 문서에 없음 | 읽기 전용 호출만 대상 | `cc:best-practices`(문서 검색 결과로 확인) | [읽음] |
| Bash 샌드박스와 auto-allow(`sandbox.enabled`, `sandbox.autoAllowBashIfSandboxed`) | 샌드박스 안에서 도는 Bash 명령의 창 | 네이티브 Windows에서는 안 된다. macOS, Linux, WSL2만 지원 | 없음 | 문서가 보안 경계가 아니라고 적는다. Read·Edit·Write 도구, 훅, 로컬 MCP 서버는 샌드박스 밖에서 돈다. 네트워크는 허용하지 않은 호스트에서 다시 묻는다 | `cc:sandboxing`, `cc:permission-modes` | [읽음] |
| `permissions.denyInsteadOfPrompting`(v2.1.319 이상). 물어야 할 호출을 거절하고 턴을 계속한다 | 아무도 없을 때 세션이 멈춰 있는 일 | 된다(로컬·SSH 세션) | 없음 | 사용자·관리 설정에서만 읽는다. 승인이 아니라 거절이므로 일이 빠질 수 있다 | `cc:settings-reference`(문서 검색 결과로 확인) | [읽음] |
| `PreToolUse` 훅 결정: `permissionDecision` = `allow`·`deny`·`ask`·`defer`, `updatedInput`, `additionalContext` | 규칙으로 판정할 수 있는 창. `AskUserQuestion`은 `updatedInput`에 `questions`를 그대로 두고 `answers`(질문 글 → 고른 label)를 넣어 답할 수 있다 | 훅은 설정을 공유하므로 적용된다 | 훅이 보내는 곳에 따름 | `allow`는 deny·ask 규칙을 넘지 못한다. `defer`는 비대화형(`-p`)에서만 동작한다. 여러 훅이면 deny > defer > ask > allow. 자동 모드에서는 스킬·명령·서브에이전트 안 훅의 `allow`를 무시한다(v2.1.345 이상). `requiresUserInteraction` MCP 도구는 건너뛸 수 없다 | `cc:hooks`, `cc:permissions` | [읽음] |
| `PermissionRequest` 훅 결정: `decision.behavior` = `allow`·`deny`, `updatedInput`, `updatedPermissions`, `message`, `interrupt`. 입력에 `permission_suggestions`가 온다 | 권한 창에 대신 답하고, 답하면서 규칙을 더하거나(`addRules`) 모드를 바꾼다(`setMode`). 저장 위치는 `session`·`localSettings`·`projectSettings`·`userSettings` | 적용된다 | 훅이 보내는 곳에 따름 | 종료 코드 2는 결정으로 읽지 않는다. agent 훅은 쓸 수 없다. `ExitPlanMode`처럼 상호작용이 필요한 도구는 `allow`에 `updatedInput`이 있어야 한다. `AskUserQuestion`에서 발화하는지는 읽은 범위에서 확인하지 못함 | `cc:hooks`, `cc:hooks-guide` | [읽음] |
| `Notification` 훅 matcher: `permission_prompt`, `idle_prompt`, `elicitation_dialog`, `agent_needs_input`, `agent_completed` 등 | 기다림을 놓치는 일(알림만 한다) | 된다. 데스크톱과 VS Code에서는 `permission_prompt`가 요청 약 6초 뒤에 발화한다 | 훅이 보내는 곳에 따름 | 막거나 바꿀 수 없다. 즉시 반응하려면 `PermissionRequest`를 쓰라고 문서가 적는다 | `cc:hooks` | [읽음] |
| `Stop` 훅의 `decision: "block"` + `reason`, prompt 훅, `/goal` | 턴이 끝날 때마다 사람이 "계속"을 눌러야 하는 일 | 된다(`/goal`은 데스크톱에서 동작한다고 문서에 있음) | prompt 훅과 `/goal`은 조건과 대화를 작은 모델에 보낸다. command·http 훅은 보내지 않는다 | `Stop` 훅이 연속 8회 이어 가면 다음 차단을 무시하고 턴을 끝낸다(`CLAUDE_CODE_STOP_HOOK_BLOCK_CAP`). `/goal`은 권한 모드를 바꾸지 않는다 | `cc:hooks`, `cc:goal` | [읽음] |
| `asyncRewake`(command 훅 전용). 백그라운드에서 돌다가 종료 코드 2로 끝나면 쉬는 세션을 바로 깨운다 | 답이 늦게 왔을 때 사람이 세션을 다시 건드려야 하는 일 | 훅 설정은 공유되나 데스크톱 동작은 문서에 따로 없음 | 없음 | `async`와 `asyncRewake`는 `type: "command"`에만 있다. `timeout`이 적용된다 | `cc:hooks` | [읽음] |
| `PermissionDenied` 훅(자동 모드가 막았을 때, `tool_input` 전달, `retry: true`), `Elicitation` 훅(MCP 질문에 `accept`·`decline`·`cancel`로 대신 답) | 자동 모드의 차단 검토, MCP 질문 창 | 적용된다 | 훅이 보내는 곳에 따름 | 분류기 판정이 없는 거절에서는 `retry`를 무시한다 | `cc:hooks` | [읽음] |
| Remote Control과 모바일 푸시(`/config`의 "Push when actions required", "Push when Claude decides") | 자리에 없을 때의 권한 창과 `AskUserQuestion`. 휴대폰·브라우저에서 답한다 | 된다. Code 탭에서 `/remote-control`, 설정의 Remote Control 드롭다운 | 연결된 동안 대화 기록(사용자 메시지, Claude의 답, 도구 활동)이 Anthropic 서버에 저장된다. 실행과 파일은 PC에 남는다 | Pro·Max·Ultra·Team·Enterprise만, API 키 불가. 로컬 프로세스가 켜져 있어야 한다. 원격에서 Bypass 모드를 고를 수 없다. 전달된 권한 창과 질문은 답할 때까지 열려 있고, 일부 다른 대화상자는 5분 뒤 기본값으로 닫힌다(`dialogExpiry`). `CLAUDE_CLIENT_PRESENCE_FILE`로 자리에 있을 때 푸시를 생략한다 | `cc:remote-control`, `cc:mobile` | [읽음] |
| Channels(연구 미리보기): Telegram, Discord, iMessage, fakechat. 권한 릴레이(`claude/channel/permission`) | 자리에 없을 때의 도구 승인. 채팅에서 `yes <id>`로 답한다. 로컬 창과 함께 열려 있고 먼저 온 답을 쓴다 | 공식 문서에서 찾지 못함. 문서는 CLI의 `--channels` 플래그로만 설명한다 | 채널 플랫폼으로 도구 이름, 설명, 입력 미리보기가 나간다 | Bash·Write·Edit 같은 도구 승인만 전달한다. `-p`에서는 선택 질문과 계획 승인이 꺼진다. Team·Enterprise는 관리자가 켜야 한다 | `cc:channels`, `cc:channels-reference` | [읽음] |
| agent view(`claude agents`, 연구 미리보기)와 백그라운드 세션 | 여러 세션 중 누가 기다리는지 찾는 일. 상태: Working, Needs input, Idle, Completed, Failed, Stopped | 공식 문서에서 찾지 못함. 문서는 터미널 명령으로만 설명한다. `claude agents --json`으로 상태를 스크립트에서 읽을 수 있다 | 행 요약과 세션 이름 생성에 Haiku급 모델 요청을 보낸다 | 권한 창은 목록에서 답할 수 없고 세션에 붙어야 한다. 다른 터미널의 대화형 세션은 백그라운드로 보내기 전에는 안 보인다 | `cc:agent-view` | [읽음] |
| 데스크톱 앱 자체 기능: OS 알림, PR 모니터링의 Auto-fix와 Merge when ready, 예약 작업의 작업별 권한 모드와 "always allow" 저장 | 완료를 놓치는 일, CI 실패 수정, 리뷰 댓글 대응, 병합 대기 | 데스크톱 전용 | PR 기능은 `gh`로 GitHub와 통신한다 | OS 알림은 "세션이 작업을 끝냈고 그 세션을 보고 있지 않을 때"로만 적혀 있다. 입력 대기 알림은 읽은 범위에 없음. 예약 작업이 권한 창에서 멈추면 그 세션에 가서 답해야 한다 | `cc:desktop`, `cc:desktop-scheduled-tasks` | [읽음] |
| `/code-review`, `/ship`, `/steward`(v2.1.333 이상) | 리뷰 → 수정 → CI 실패 수정 → 댓글 답변의 왕복. 병합은 사람이 한다 | 된다. 데스크톱과 VS Code에서는 커밋·push 전에 Allow·Deny 카드를 보인다 | 코드 호스트와 통신한다 | watch는 세션이 열려 있고 PC가 깨어 있어야 하며 최대 7일이다. Manual·acceptEdits 모드에서는 창마다 기다린다. `git push`의 ask 규칙은 watch에도 적용된다 | `cc:ship-command` | [읽음] |
| Claude Ship: Code Review(정식), PR Steward와 Claude Approvals(공개 베타) | 팀 저장소의 리뷰, 수정, 승인 정책 판정. Approvals는 `.claude/approvals.yml`로 경로별 필요 승인 수와 Claude가 승인해도 되는 곳을 정한다 | 해당 없음(GitHub 앱) | 코드가 Anthropic 클라우드에서 처리된다 | Team·Enterprise만. 사용 크레딧으로 과금. 문서가 정책에 따라 사람 검토 없이 병합될 수 있다고 경고한다 | `cc:claude-ship`, `cc:approvals` | [읽음] |

최근 변경 기록에서 본 것(`cc:changelog`, 2.1.347(2026-12-14)~2.1.358(2026-12-24)만 [읽음], 그 이전은 [못 읽음]):
- 2.1.347: 자동 모드가 막은 행동을 Claude가 멈출 때 허용할지 묻는 창이 추가됐다(한 번 허용, 항상 허용).
- 2.1.349: Anthropic에 직접 연결한 자동 모드는 서브에이전트에서 막힌 명령을 그 서브에이전트가 끝난 뒤에 묻는다.
- 2.1.352: MCP 도구의 매개변수 하나에 deny·ask 규칙을 걸 수 있다.
- 2.1.353: 데스크톱 알림에 세션 이름과 답의 첫머리가 보인다. 질문에 답한 뒤에도 "needs input"으로 남던 문제를 고쳤다.
- 2.1.354: VS Code에 Claude가 사람을 필요로 할 때의 시스템 알림(`claudeCode.systemNotifications`)이 추가됐다.

## 다른 제품

하위 조사가 공식 문서와 자사 글만 읽고 정리했다. 아래 주소는 하위 조사가 열었다고 보고한 것이다.

| 제품 | 기다림을 알리는 방법 | 승인을 줄이는 방법 | 결과를 검토하게 하는 방법 | 출처 | 읽음 여부 |
|---|---|---|---|---|---|
| GitHub Copilot 클라우드 에이전트(문서 경로가 coding-agent에서 cloud-agent로 바뀜), Agent HQ·mission control | 끝나면 요청자에게 리뷰 요청. 에이전트 패널, 저장소 Agents 탭, GitHub Mobile, CLI에서 세션 추적 | 클라우드 샌드박스와 방화벽 허용 목록, 작업당 브랜치 하나·PR 하나. Actions 실행은 기본으로 사람이 눌러야 하고 자동으로 바꿀 수 있다 | PR과 세션 로그. `@copilot` 댓글로 수정 요청. 사람이 보기 전에 Copilot 코드 리뷰가 먼저 돈다 | docs.github.com/en/copilot/concepts/agents/coding-agent/about-coding-agent, github.blog/news-insights/company-news/welcome-home-agents/ (2025-10-28) | [읽음] |
| OpenAI Codex(developers.openai.com/codex가 learn.chatgpt.com/docs로 넘어감, 내가 재확인) | 데스크톱 앱에서 턴 완료 알림과 권한 요청·질문 알림을 따로 켜고 끈다. 상태 표시 Running, Needs input, Ready, Blocked | 샌드박스(`read-only`, `workspace-write`, `danger-full-access`)와 승인 정책(`on-request`, `never`, `granular`)을 따로 둔다. 샌드박스 안 명령은 묻지 않는다. `approvals_reviewer = auto_review`는 승인 요청을 별도 검토 에이전트가 먼저 판정한다 | 검토 화면 문서는 열지 않음 | learn.chatgpt.com/docs/agent-approvals-security, learn.chatgpt.com/docs/notifications | [읽음] |
| Cursor(cursor.com에 "Cursor is now Grok Build" 배너, 문서는 docs.grok.com으로 넘어감, 배너는 내가 재확인) | Agents Window 사이드바, 웹, 모바일, Slack, GitHub, Linear. Slack에서는 권한이 필요하면 스레드에서 그 사람에게 묻는다(2026-12-07 변경 기록) | 클라우드 에이전트는 격리 VM. 로컬은 Run Mode가 승인과 샌드박스를 정한다(세부 페이지는 못 찾음) | 별도 브랜치와 PR, 스크린샷·영상·로그. Bugbot이 PR마다 자동 리뷰하고 Autofix가 수정 브랜치를 올린다 | docs.grok.com/build/agents-window/cloud-agent, docs.grok.com/build/bugbot, cursor.com/changelog/multiplayer-slack | [읽음] |
| Google Jules("experimental" 표기) | 브라우저 알림: 작업 완료 또는 입력 필요 | 클라우드 VM에서 실행. 계획 승인 한 번만 받고, 자리를 비우면 타이머로 계획을 자동 승인한다 | 활동 피드의 작은 diff와 전체 diff 편집기, 요약. "Publish branch", "Publish PR" | jules.google/docs/, jules.google/docs/review-plan/, jules.google/docs/code/ | [읽음] |
| Devin(Cognition) | Slack·Teams 스레드 답글, 완료·실패 이모지, 상태 칩(작업 중, 막힘, 완료), DM 알림 | 자체 작업 공간에서 실행. 명령별 승인 여부는 문서에서 확인 못 함 | 초안 PR. Devin Review가 변경을 묶어 설명하고 버그를 심각도순으로 보이며 Auto-Fix를 한다 | docs.devin.ai/get-started/devin-intro, docs.devin.ai/integrations/slack, docs.devin.ai/work-with-devin/devin-review | [읽음] |
| Amp(매뉴얼 2026-09-02 갱신) | 스레드가 다음 입력을 받을 준비가 되면 앱이 알린다 | 기본이 묻지 않는 것이다. 필요한 곳만 allow·ask·reject·delegate 규칙으로 막는다 | 스레드 저장과 공유 | ampcode.com/manual, ampcode.com/notes/permissions | [읽음] |
| Conductor(제3자 도구, Mac) | 사이드바에 입력 필요, 권한 필요 표시 | Plan Mode의 계획 승인. 권한 생략 방식은 확인 못 함 | 작업 공간별 diff, PR, Checks 탭. 실패한 검사나 미해결 댓글이 남으면 병합을 막는다 | conductor.build/docs/ | [읽음] |
| Vibe Kanban(제3자 도구, 2026-04-10 종료 발표, 오픈소스만 유지) | 칸반 보드의 이슈 상태 | README에 없음 | diff에 인라인 댓글을 달아 에이전트에 전달, PR | github.com/BloopAI/vibe-kanban, vibekanban.com/blog/shutdown | [읽음] |
| Claude Squad(제3자 도구) | README에 없음 | `-y, --autoyes`(experimental)로 모든 창 자동 수락. tmux와 git worktree로 격리 | preview·diff 탭 | github.com/smtg-ai/claude-squad | [읽음] |
| Crystal(제3자 도구, 2026-02 중단, Nimbalyst로 대체) | README에 없음 | README에 없음 | worktree별 병렬 세션 비교 | github.com/stravu/crystal | [읽음] |

## 사람 개입 프레임워크의 패턴

| 패턴 | 설명 | 쓰는 곳 | 출처 |
|---|---|---|---|
| 네 가지 답 | 요청 하나에 승인, 수정, 거절, 직접 답 중 하나를 고른다 | LangChain `HumanInTheLoopMiddleware`(`approve`·`edit`·`reject`·`respond`), Agent Inbox `HumanResponse.type`(저장소는 2026-09-20 보관 처리) | docs.langchain.com/oss/python/langchain/human-in-the-loop, github.com/langchain-ai/agent-inbox [읽음] |
| 요청마다 허용할 답 제한 | 요청이 받을 수 있는 답의 종류를 같이 보내고 화면은 그 단추만 보인다 | LangChain `interrupt_on`의 `allowed_decisions`, Agent Inbox `HumanInterrupt.config` | 위와 같음 [읽음] |
| 멈춤·재개와 상태 저장 | 멈춘 상태를 저장하고 같은 식별자로 답을 넣어 이어 간다 | LangGraph `interrupt()` + `Command(resume=...)`, OpenAI Agents JS `RunState.fromString()`, CrewAI `Flow.from_pending(id).resume()` | docs.langchain.com/oss/python/langgraph/interrupts, openai.github.io/openai-agents-js/guides/human-in-the-loop/ [읽음] |
| 시간제한 | 기다림에 끝을 두고, 넘기면 실행하지 않은 것으로 끝낸다 | Inngest `step.waitForEvent(..., {timeout})`(넘기면 `null`), Temporal `workflow.wait_condition(..., timeout=)`. LangGraph에는 내장 시간제한이 없다 | inngest.com/docs/features/inngest-functions/steps-workflows/wait-for-event, docs.temporal.io/ai-cookbook/human-in-the-loop-python [읽음] |
| 기본 답 | 답이 없을 때 쓸 결과를 미리 정한다 | CrewAI `@human_feedback(..., default_outcome=...)` | docs.crewai.com/en/learn/human-feedback-in-flows [읽음] |
| 도구별 정책 자동 승인 | 도구 이름과 인자 조건으로 묻지 않고 통과시키거나 거절한다 | OpenAI `needsApproval`(불리언 또는 함수), `hostedMcpTool`의 `requireApproval`, LangChain `interrupt_on`, Vercel AI SDK `toolApproval` | openai.github.io/openai-agents-js/guides/mcp/, ai-sdk.dev/docs/ai-sdk-core/tools-and-tool-calling [읽음] |
| 항상 허용, 항상 거절 | 한 번의 답을 그 실행이 끝날 때까지 유지한다 | OpenAI `state.approve(item, {alwaysApprove: true})`, `reject(item, {alwaysReject: true})` | openai.github.io/openai-agents-js/guides/human-in-the-loop/ [읽음] |
| 거절 사유 돌려주기 | 거절하면서 글을 붙여 에이전트가 다음 행동을 고치게 한다 | OpenAI `reject(item, {message})`, Vercel `tool-approval-response.reason` | 위 두 곳 [읽음] |
| 묶어 답하기 | 한 차례에 생긴 승인 요청을 한 묶음으로 보이고 답한다. 건별 방식도 고를 수 있다 | LangChain `interrupt_mode="batched"`(기본)·`"per_call"`, LangGraph `Command(resume={interrupt_id: 값})` | LangChain·LangGraph 위 주소 [읽음] |
| 구조화 질문 양식 | 평평한 객체에 문자열·숫자·불리언·열거만 두고 기본값을 미리 채운다 | MCP `elicitation/create` form 모드(규격 2025-11-25) | modelcontextprotocol.io/specification/2025-11-25/client/elicitation [읽음] |
| 거절과 닫기 구분 | 명시적 거절(`decline`)과 답 없이 닫음(`cancel`)을 따로 다룬다 | MCP 응답 `action`: `accept`·`decline`·`cancel` | 위와 같음 [읽음] |
| 민감한 입력은 바깥 주소로 | 비밀번호와 키는 양식으로 받지 않고 주소를 열어 처리한다 | MCP URL 모드(2025-11-25에 새로 들어옴) | 위와 같음 [읽음] |
| 사람 대신 검사기 | 규칙이나 코드가 먼저 막거나 승인하고 사람에게는 남은 것만 간다 | OpenAI Agents 가드레일, JS `onApproval` 콜백 | openai.github.io/openai-agents-python/guardrails/ [읽음] |
| 바깥 채널로 알리고 답받기 | 웹훅으로 알리고 재개 주소로 답을 받는다 | CrewAI Enterprise 웹훅 + `POST /resume`. HumanLayer 옛 SDK `require_approval`·`human_as_tool`(PyPI 0.7.9, 2025-06-03에만 남음. 호스팅 서비스는 2026-12-04 종료 안내) | docs.crewai.com/en/learn/human-in-the-loop, pypi.org/project/humanlayer/, humanlayer.dev/shutdown [읽음] |

단계별 상위 전달(1차 응답자가 답하지 않으면 다음 사람·채널로 넘김)을 정의한 1차 문서는 찾지 못했다.

## 숫자로 나온 것

- 사용자는 수동 권한 창의 93%를 승인한다. 출처: Anthropic "How we built Claude Code auto mode"(2026-03-25) https://www.anthropic.com/engineering/claude-code-auto-mode [읽음], "How we contain Claude across products"(2026-05-25) https://www.anthropic.com/research/how-we-contain-claude [읽음]
- 샌드박스는 Anthropic 내부 사용에서 권한 창을 84% 줄였다. 출처: "Making Claude Code safer with sandboxing"(2025-10-20) https://www.anthropic.com/engineering/claude-code-sandboxing [읽음]
- 자동 모드 분류기(2단계): 실제 내부 트래픽 1만 건에서 잘못 막은 비율 0.4%(1단계만은 8.5%), 실제 과잉 행동 52건에서 놓친 비율 17%, 합성 유출 1,000건에서 놓친 비율 5.7%. 분류기는 사용자 메시지와 도구 호출만 보고 Claude의 글과 도구 출력은 뺀다. 출처: 위 auto mode 글 [읽음]
- 자동 모드는 3회 연속 또는 총 20회 막히면 사람에게 돌아간다. 출처: 위 글, `cc:permission-modes` [읽음]
- 완전 자동 승인으로 쓰는 세션 비율은 신규 사용자(50세션 미만) 약 20%, 숙련 사용자(750세션) 40% 초과. 턴을 끊는 비율은 신규 5%, 숙련 약 9%. 가장 복잡한 작업에서 Claude가 스스로 멈춰 묻는 횟수가 사람이 끊는 횟수의 2배를 넘는다(정확한 값은 없음). 턴 길이 중앙값 약 45초, 99.9번째 백분위는 25분 미만(2025-09 말)에서 45분 초과(2026-01 초). 공개 API 도구 호출의 80%에 안전장치, 73%에 사람 개입, 0.8%가 되돌릴 수 없어 보이는 행동. 출처: "Measuring AI agent autonomy in practice"(2026-02-18) https://www.anthropic.com/research/measuring-agent-autonomy [읽음]
- 약 40만 세션(약 23.5만 명, 2025-10~2026-04)에서 계획 결정의 약 70%는 사용자가, 실행 결정의 약 80%는 Claude가 내렸다. 프롬프트당 행동 수는 초보 약 5, 전문가 약 12. Claude가 묻는 빈도는 이 글에 없다. 출처: https://www.anthropic.com/research/claude-code-expertise (2026-06-16) [읽음]
- `Notification`의 `permission_prompt`는 약 6초 뒤 발화. `Stop` 훅은 연속 8회까지 턴을 이어 간다. 출처: `cc:hooks` [읽음]

## 로컬 대기 목록 도구에 옮길 만한 것

1. **웹에서 답하면서 "이 종류는 앞으로 허용"까지 돌려주기.** 필요한 것: `PermissionRequest` 훅 응답에 `updatedPermissions`(`type: "addRules"`, `destination: "session"` 또는 `"localSettings"`)를 넣는다. 입력의 `permission_suggestions`를 단추로 보인다. 근거: `cc:hooks`. `~/.claude/`를 쓰는 `userSettings`는 피한다 [추정: 이 도구의 "읽기만" 원칙에 비춘 판단].
2. **자동 모드 + push·PR에만 사람 확인.** 필요한 것: 모드를 `auto`로 두고 `permissions.ask`에 `Bash(git push *)`, `Bash(gh pr create *)`를 둔다. 근거: `cc:auto-mode-config`의 "Add a human checkpoint". `git -C <dir> push`처럼 규칙에 안 걸리는 형태는 `PreToolUse` 훅으로 명령 전체를 검사한다. 이렇게 하면 대기 목록에 남는 것이 선택 질문, push·PR, 자동 모드 차단 검토로 줄어든다 [추정].
3. **자동 모드가 막은 것을 목록에 올리기.** 필요한 것: `PermissionDenied` 훅으로 `tool_input`과 사유를 받는다. 다시 해도 되면 `hookSpecificOutput.retry: true`를 돌려준다(prompt·agent 훅으로는 줄 수 없고 command 훅을 쓰라고 문서에 있음. HTTP 훅에서 되는지는 확인하지 못함). 근거: `cc:hooks`, `cc:auto-mode-config`의 "Review denials".
4. **선택 질문에 시간제한과 기본 답.** 필요한 것: `PreToolUse` 훅이 `AskUserQuestion`에 `updatedInput.answers`를 채운다. 권장안이 첫 선택지이고 되돌릴 수 있는 질문에만 N분 뒤 첫 선택지를 넣는다. 근거: `cc:hooks`(답 채우기), CrewAI `default_outcome`과 Inngest 시간제한(패턴). 권한 창에는 쓰지 않는다. 시간이 지났다고 승인하면 "실패를 승인으로 다루지 않는다"와 어긋난다 [추정]. 훅 기본 제한 시간은 command·http 600초다(`cc:hooks`).
5. **턴 끝 질문 중 뻔한 것은 자동으로 이어 가기.** 필요한 것: `Stop` 훅이 `last_assistant_message`를 보고 `{"decision": "block", "reason": "..."}`을 돌려준다. 근거: `cc:hooks`. 연속 8회 상한과 `stop_hook_active`가 있다. AI를 부르지 않고 하려면 정해진 문구 일치만 쓸 수 있어 적용 범위가 좁다 [추정]. 목표가 분명한 작업은 `/goal`이 같은 일을 한다(작은 모델 호출이 생긴다, `cc:goal`).
6. **같은 종류를 묶어 한 번에 답하기.** 필요한 것: 대기 건을 도구 이름과 명령 앞부분으로 묶어 보이고, 한 번의 답을 열려 있는 각 `PermissionRequest` 응답에 나눠 돌려준다. 근거: LangChain `interrupt_mode="batched"`(패턴). Claude Code 쪽 묶음 응답 API는 문서에 없으므로 도구 안에서 구현한다 [추정].
7. **자주 승인한 읽기 전용 명령을 규칙 후보로 보이기.** 필요한 것: 도구가 쌓은 승인 기록에서 반복 명령을 뽑아 `permissions.allow` 후보 글을 보인다. 적용은 사용자가 한다. 근거: `/fewer-permission-prompts`가 같은 일을 한다(`cc:best-practices`) [추정: 도구 기록으로 대신하는 부분].
8. **놓친 기다림 잡기.** 필요한 것: `Notification` 훅 matcher `permission_prompt`·`idle_prompt`·`elicitation_dialog`를 더해 `PermissionRequest`로 못 잡은 대기(MCP 질문 창 등)를 목록에 올린다. `Elicitation` 훅은 MCP 질문에 `accept`·`decline`·`cancel`로 답할 수 있다. 근거: `cc:hooks`.
9. **답이 늦게 왔을 때 세션 깨우기.** 필요한 것: `asyncRewake` command 훅이 웹의 답을 기다리다 종료 코드 2로 끝나면 쉬는 세션이 바로 깨어난다. 근거: `cc:hooks`. HTTP 훅에는 없으므로 작은 command 훅을 따로 둔다 [추정].
10. **거절할 때 사유를 같이 돌려주기.** 필요한 것: `PermissionRequest`의 `decision.message`(거절 사유), 필요하면 `interrupt: true`. 근거: `cc:hooks`. OpenAI `reject(item, {message})`와 같은 패턴.
11. **상태 이름과 알림 종류 맞추기.** agent view의 Working, Needs input, Idle, Completed, Failed와 Codex의 Running, Needs input, Ready, Blocked를 참고해 목록의 상태를 나눈다. Codex처럼 완료 알림과 권한·질문 알림을 따로 켜고 끈다. 자리에 있을 때 알림을 생략하는 것은 `CLAUDE_CLIENT_PRESENCE_FILE`의 방식(화면 잠금 해제 때 표식 파일 생성)을 따른다 [추정: 로컬 도구에 옮기는 부분]. 근거: `cc:agent-view`, `cc:remote-control`, learn.chatgpt.com/docs/notifications.
12. **로컬 창과 웹 답의 경합 처리.** Channels 권한 릴레이는 로컬 창과 원격 요청을 함께 열어 두고 먼저 온 답을 쓰며, 요청마다 짧은 ID로 답을 짝짓는다. 웹 답과 앱 답이 겹칠 때의 규칙으로 참고한다. 근거: `cc:channels-reference`.

옮기기 어려운 것: Bash 샌드박스(네이티브 Windows 미지원), Remote Control(대화 기록이 서버에 저장), Channels(바깥 채팅 서비스로 내용이 나감, 데스크톱 지원 불명), agent view(CLI 전용으로만 문서화).

## 검색어

내가 실행한 것:
- `Anthropic engineering Claude Code auto mode classifier permission prompts`
- `Anthropic measuring AI agent autonomy in practice Claude Code`
- `Anthropic engineering Claude Code sandboxing permission prompts post` (anthropic.com, claude.com으로 제한)
- code.claude.com 문서 검색: `fewer-permission-prompts`

하위 조사(다른 제품)가 실행한 것:
- `Cursor docs moved docs.grok.com "Grok Build" cloud agents`
- `Codex agent approvals security sandbox approval policy documentation`
- `Codex app notifications when task needs approval or finishes official docs`
- `Grok Build docs agent terminal auto-run allowlist run mode sandbox`
- `Amp manual permissions tool approval settings ampcode.com`
- `Vibe Kanban sunsetting announcement`
- `Copilot coding agent pull request review request notification when finished docs.github.com`
- `Devin Review docs.devin.ai pull request review`
- `Conductor conductor.build docs notifications workspace status needs attention`

하위 조사(프레임워크)가 실행한 것:
- `HumanLayer SDK require_approval human_as_tool contact channel escalation documentation`

나머지는 검색 없이 공식 주소를 직접 열었다(code.claude.com 문서 색인 `llms.txt`에서 페이지를 골랐다).
