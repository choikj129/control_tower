# 관제탑 (control_tower)

Claude 데스크톱 앱에서 여러 프로젝트를 동시에 진행할 때, **내 답을 기다리는 일만** 한 화면에 모아 알리고 웹에서 한 답을 그 세션에 돌려주는 로컬 도구입니다.

세션이 여러 개면 어느 세션이 질문을 남기고 멈췄는지 하나씩 열어 봐야 합니다. 관제탑은 이 확인을 대신해 리뷰 병목을 줄입니다. AI를 부르지 않고, 판단은 모두 정해 둔 규칙으로 합니다.

> 개인용으로 만든 도구입니다. 1단계를 만들어 2주 동안 직접 써 보는 중입니다(2026-12-24 ~ 2027-01-07).

**기다리는 일**: 답을 기다리는 질문을 모아 보고, 골라서 바로 답합니다. 아래에는 지금 일하는 세션이 나옵니다.

![기다리는 일 탭: 왼쪽에 답을 기다리는 질문과 일하는 중인 세션 목록, 오른쪽에 선택지와 답 보내기 단추](docs/images/waiting.png)

**최근 작업**: 최근 7일에 프로젝트마다 무엇을 했는지 봅니다.

![최근 작업 탭: 왼쪽에 프로젝트 목록, 오른쪽에 날짜별로 한 일](docs/images/recent.png)

**PC 사용량**: 어느 세션이 CPU와 메모리를 많이 쓰는지 봅니다.

![PC 사용량 화면: 왼쪽에 많이 쓰는 세션 목록, 오른쪽에 PC 전체의 CPU와 메모리, 지난 과부하 기록](docs/images/usage.png)

화면의 프로젝트와 내용은 모두 지어낸 예시입니다.

## 주요 기능

| 기능 | 설명 |
|---|---|
| 기다리는 일 | 권한 요청, 선택 질문, 멈추고 남긴 질문, 결정 문서(`docs/decision.md`)의 질문을 프로젝트에 상관없이 한 목록에 모읍니다. 다른 작업 폴더(worktree)의 결정 문서에 새로 생긴 질문도 나옵니다 |
| 일하는 중 | 지금 일하는 세션을 프로젝트, 세션 이름, 하는 일로 보여 줍니다. 세션이 띄운 다른 Claude 실행은 그 아래에 묶습니다 |
| 웹에서 답하기 | 선택 질문의 답과 push·PR·병합 명령의 허용·거부는 세션에 바로 전하고, 결정 문서의 답은 문서에 적습니다. 세션이 남기고 멈춘 질문과 마무리 질문은 답을 복사하고 앱의 세션을 열어 주며, 붙여 넣기는 직접 합니다 |
| 앱에서만 승인 | 그 밖의 권한 요청과 배포·외부 공개, 결제, 계정·권한, 영구 삭제(강제 push 포함)는 웹에서 승인하지 않고 앱에서 답하게 합니다. push·PR·merge를 묻는 질문은 웹에서 답할 수 있습니다 |
| 휴대폰 알림 | 30분 넘게 답이 없으면 [ntfy](https://ntfy.sh)로 한 번 알립니다 |
| 최근 작업 | 최근 7일에 지시한 프로젝트마다 마지막에 한 일과 대화를 보여 줍니다 |
| 예약 작업 | 최근 7일에 돈 예약 작업의 시각과 결과를 보여 줍니다 |
| PC 사용량 | PC 전체와 세션마다의 CPU·메모리, 돌고 있는 프로그램을 보여 줍니다 |
| 과부하 알림 | CPU 85%나 메모리 90%가 30초 이어지면 원인과 함께 화면과 휴대폰으로 알리고, 원인 세션에는 동시에 도는 작업을 줄이고 이유를 보고하라고 전합니다 |

## 동작 방식

```text
[Claude 앱의 세션들]                 [관제탑 127.0.0.1:8780]            [나]
   ├─ 훅: 생긴 일을 알림 ───────────▶ 모으고 순서를 정함 ────────────▶ 웹 화면
   │                                  30분 넘게 기다리면 ────────────▶ 휴대폰 알림
   ├─ 훅: 선택 질문의 답을 기다림 ◀── 답을 돌려줌 ◀─────────────────── 웹에서 답함
   └─ 훅: 명령을 끝냄 ◀───────────── 과부하면 원인 세션에 알림 ──────▶ 화면, 휴대폰 알림
 결정 문서(docs/decision.md) ◀─ 읽기, 답 쓰기 ─▶
```

관제탑이 꺼져 있어도 앱의 세션은 평소처럼 움직입니다. 자세한 흐름은 [관제탑은 어떻게 움직이나](docs/guide/how-it-works.md)에 있습니다.

## 설치하기

### 1. 필요한 것

| 필요한 것 | 확인 | 비고 |
|---|---|---|
| Windows | - | 다른 운영체제에서는 켜지지 않습니다 |
| Python 3.11 이상 | `python --version` | 3.11에서 확인했습니다. 따로 설치할 패키지는 없습니다 |
| Claude 데스크톱 앱 | - | 웹에서 선택 질문에 답하기는 데스크톱 앱의 세션만 됩니다 |
| Claude Code 명령줄 | `claude --version` | 관제탑이 `claude agents --json`으로 세션 상태를 읽습니다. 없으면 [공식 설치 안내](https://code.claude.com/docs/en/setup)를 따릅니다. 2.1.346에서 확인했습니다 |
| Git | `git --version` | 저장소를 받을 때와, 다른 작업 폴더(worktree)의 결정 문서를 읽을 때 씁니다 |
| Chrome (선택) | - | 없으면 기본 브라우저로 열립니다 |

아래 명령은 모두 **Claude 앱 밖의 PowerShell 창**에서 실행합니다.

### 2. 받기

```powershell
git clone https://github.com/choikj129/control_tower.git
```

```powershell
cd control_tower
```

받은 폴더에서 계속 실행되므로, 옮기지 않을 곳에 받습니다.

### 3. 내 PC에 맞게 설정하기

프로젝트를 모아 둔 폴더가 `C:\project`이고 휴대폰 알림이 필요 없으면 건너뜁니다. 아니면 저장소 폴더에 `config.local.json`을 만들고 필요한 것만 적습니다. 이 파일은 git에 올라가지 않습니다.

```json
{
  "projects_root": "D:/work",
  "ntfy_server": "https://ntfy.sh",
  "ntfy_topic": "남이 짐작하기 어려운 주제 이름",
  "load": {"cpu": 85, "memory": 90, "seconds": 30, "share": 25}
}
```

| 항목 | 뜻 | 적지 않으면 |
|---|---|---|
| `projects_root` | 프로젝트 폴더들을 모아 둔 폴더의 전체 경로. 바로 아래 폴더 하나를 프로젝트 하나로 보고 `docs/decision.md`를 읽습니다. 경로는 `/`로 적습니다(`\`를 쓰려면 `\\`로) | `C:\project` |
| `ntfy_topic` | [ntfy](https://ntfy.sh) 앱에서 구독할 주제. 이름을 아는 사람은 누구나 볼 수 있으므로 짐작하기 어렵게 짓습니다 | 휴대폰 알림을 보내지 않습니다 |
| `ntfy_server` | 알림 서버 | `https://ntfy.sh` |
| `load` | 과부하 기준. [사용 안내](docs/guide/usage.md#과부하-기준-바꾸기)에 설명이 있습니다 | 위의 값 |

설정을 바꾸면 관제탑을 껐다 켜야 적용됩니다.

### 4. 로컬 하네스에 더하기

Claude Code의 전역 설정(`~/.claude/`)에 훅, 지침, 스킬을 더합니다. **모든 프로젝트의 새 세션**에 적용됩니다. 원본 파일과 각각의 역할, 고치는 방법은 [harness/README.md](harness/README.md)에 있습니다.

```powershell
python -m tower install
```

더할 내용을 먼저 보여 주고 `y`를 눌러야 더합니다. 이미 있는 설정은 바꾸지 않으며, 원본은 `~/.claude/backups/control-tower/`에 복사됩니다.

| 더하는 것 | 원본 | 들어가는 곳 |
|---|---|---|
| 훅 12칸 | [harness/hooks.json](harness/hooks.json) | `~/.claude/settings.json` |
| 선택 질문 창으로 묻게 하는 지침 | [harness/claude-md/ask-rule.md](harness/claude-md/ask-rule.md) | `~/.claude/CLAUDE.md` |
| `kickoff` 스킬 | [harness/skills/kickoff/SKILL.md](harness/skills/kickoff/SKILL.md) | `~/.claude/skills/kickoff/SKILL.md` |

프로젝트의 결정 문서(`docs/decision.md`)에 올린 질문도 모아 보려면 [결정 문서 규칙 넣기](harness/README.md#결정-문서-규칙-넣기-선택)를 이어서 합니다. push 명령을 웹에서 허용하는 일이 많으면 [push 규칙](harness/README.md#pushpr병합을-웹에서-허용하기-선택)도 넣습니다. 이 둘은 `install`이 더하지 않습니다.

### 5. 켜고 확인하기

```powershell
python -m tower
```

이 창을 닫으면 관제탑도 꺼집니다. 다른 PowerShell 창을 열어 저장소 폴더에서 화면을 엽니다.

```powershell
python -m tower open
```

Claude 앱에서 **새 세션**을 열고 `선택 질문 창으로 점심 메뉴를 물어봐`라고 시킵니다. "기다리는 일"에 질문이 나오고, 웹에서 고른 답을 세션이 받으면 설치가 끝난 것입니다. 나오지 않으면 [이상할 때](docs/guide/usage.md#이상할-때)를 봅니다.

## 사용하기

1. Windows에 로그인할 때 저절로 켜지게 하려면 한 번만 등록합니다. 그만두려면 `off`를 씁니다.
   ```powershell
   python -m tower autostart on
   ```
2. 일은 평소처럼 Claude 앱에서 시킵니다. 여러 단계의 일은 `/kickoff <할 일>`로 시작하면 빠진 것을 먼저 묻습니다.
3. 관제탑의 "기다리는 일"에서 질문을 골라 답합니다. 앱에서 먼저 답해도 됩니다.
   - 선택 질문의 답은 세션에 바로 전해집니다.
   - 결정 문서의 답은 문서에 저장됩니다. 화면이 주는 문장을 그 세션에 붙여 넣어야 이어집니다.
   - push·PR·병합만 하는 명령은 웹에서 허용하거나 거부할 수 있습니다. 그 밖의 권한 요청은 앱에서 답합니다.

| 명령 | 하는 일 |
|---|---|
| `python -m tower` | 켜기 |
| `python -m tower open` | 화면 열기 |
| `python -m tower stop` | 끄기 |
| `python -m tower autostart on` / `off` / `show` | 로그인할 때 켜기 등록, 해제, 내용 보기 |
| `python -m tower install` / `uninstall` | 전역 설정에 더하기, 더한 것만 지우기 |

자세한 것은 [사용 안내](docs/guide/usage.md)에 있습니다.

## 새 버전 받기

하네스 파일이 바뀌었을 수 있으므로 아래 순서로 합니다. 지우지 않고 받으면 옛 지침이 남을 수 있습니다.

```powershell
python -m tower stop
```

```powershell
python -m tower uninstall
```

```powershell
git pull
```

```powershell
python -m tower install
```

```powershell
python -m tower
```

## 지우기

`stop`, `autostart off`, `uninstall`을 차례로 실행한 뒤 저장소 폴더를 지웁니다. 직접 넣은 규칙은 [직접 지웁니다](harness/README.md#확인하고-되돌리기).

## 개인정보와 보안

- 서버는 `127.0.0.1`에만 열려 다른 기기에서 접속할 수 없습니다.
- PC 밖으로 나가는 것은 휴대폰 알림뿐이고, 프로젝트 이름, 종류, 질문의 제목만 담습니다. 과부하 알림에는 질문 대신 사용량 숫자, 세션 이름, 원인인 프로그램의 이름과 개수를 담습니다.
- 모은 자료는 `data/`에 저장되고 git에 올라가지 않습니다.

## 폴더 구조

| 위치 | 내용 |
|---|---|
| `tower/` | 서버: 훅 받기, 순서와 알림 규칙, 저장(SQLite), 답 전하기, 사용량 재기 |
| `harness/` | 로컬 하네스에 넣을 훅, 지침, 스킬, 결정 문서 양식의 원본 |
| `web/` | 화면(HTML, CSS, JavaScript) |
| `tests/` | 자동 시험 |
| `experiments/` | 만들기 전에 한 연결 시험 |
| `docs/` | 요구사항, 설계, 사용 안내, 조사 결과 |

## 시험

```powershell
python -X utf8 -m unittest
```

임시 폴더와 빈 포트만 쓰고 전역 설정은 건드리지 않습니다.

## 문서

- [로컬 하네스 설정](harness/README.md): 훅, 지침, 스킬을 넣고 고치고 되돌리기
- [사용 안내](docs/guide/usage.md): 켜고 끄기, 이상할 때, 알려진 한계
- 요구사항: [기다리는 일](docs/requirements/waiting-list-requirements.md), [PC 사용량과 과부하 알림](docs/requirements/resource-watch-requirements.md)
- [구조](docs/design/architecture.md)
- [웹에서 답하기](docs/design/web-answer.md)
- [PC 사용량과 과부하 알림의 설계](docs/design/resource-watch.md)
