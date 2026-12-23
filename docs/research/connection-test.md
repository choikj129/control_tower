# 연결 실험 (0단계)

상태: **진행 중**(2026-12-23 시작). 앱에서 한 실험은 아직 없다.
기준은 [요구사항](../requirements/waiting-list-requirements.md) 5절의 0단계 표, 방법은 [설명서](../planning/waiting-list-service.md) 8절이다.
환경: Windows 11, Claude Code 2.1.346, Python 3.11.1, 시험 서버 `127.0.0.1:8791`.

## 결과 요약
| 확인할 것 | 결과 | 근거 |
|---|---|---|
| 서버가 꺼져도 앱이 평소처럼 움직임(WN1) | 앱 시험 전 | |
| 쉬는 세션을 답으로 깨움(W3) | 앱 시험 전 | |
| 권한 요청에 바깥에서 허용·거부(W1) | 앱 시험 전 | |
| 선택 질문에 바깥에서 답(W2) | 앱 시험 전 | |
| 기다리는 동안 앱의 창이 바로 뜨고 앱에서 먼저 답할 수 있음(W4) | 앱 시험 전 | |
| 앱에서 답한 것을 10초 안에 알아냄(W9) | 앱 시험 전 | |
| `claude agents --json`에 기다림이 나옴 | 앱 시험 전 | |

## 준비물
| 파일 | 하는 일 |
|---|---|
| `experiments/connection/sandbox/` | 앱에서 여는 시험 폴더. 훅은 이 안의 `.claude/settings.json`에만 있다(git에 올리지 않음) |
| `experiments/connection/configure.py` | 실험에 맞는 훅을 켠다. `off`는 설정을 지운다 |
| `experiments/connection/server.py` | 받은 훅과 시각을 `logs/events.jsonl`에 남기고 정한 답을 준다. 허락할 수 있는 명령은 `python --version`뿐이다 |
| `experiments/connection/plan.py` | 답할 순서를 넣거나 서버를 끈다 |
| `experiments/connection/waiter.py` | 쉬는 세션을 깨우는 `Stop` 훅 |

## 순서
| 차례 | 실험 | 훅 | 답할 순서 | 사용자가 앱에서 할 일 |
|---|---|---|---|---|
| 1 | 서버가 꺼진 상태 | `outage` | 없음 | 권한 허락, 질문에 답 |
| 2 | 쉬는 세션 깨우기 5번 | `wake` | `wake5` | 글 한 번 붙여 넣고 기다림 |
| 3 | 권한에 바깥에서 답 5번 | `permission` | `permission5` | 글 한 번 붙여 넣고 창을 건드리지 않음 |
| 4 | 권한에 앱에서 먼저 답 | `permission` | `permission-hold` | 창이 바로 뜨는지 보고 허락과 거부 |
| 5 | 질문에 바깥에서 답 5번 | `question-request` | `question5` | 글 한 번 붙여 넣고 창을 건드리지 않음 |
| 6 | 질문에 앱에서 먼저 답 | `question-request` | `question-hold` | 창이 바로 뜨는지 보고 답 |
| 7 | 5와 6을 다른 길로 | `question-pre` | 위와 같음 | 위와 같음 |

## 시험 세션에서 함께 도는 전역 훅
결과가 이상하면 이 영향인지 먼저 본다. 전역 설정은 바꾸지 않는다.
| 훅 | 이벤트 | 주의 |
|---|---|---|
| Orca | 거의 모든 이벤트(`PermissionRequest`, `PreToolUse`, `Stop` 포함) | 기다리게 하는 훅이고 제한 시간 10초 |
| 응답 규칙 검사 | `Stop` | 답이 규칙에 어긋나면 한 번 더 답하게 한다. 깨우기 실험에서 차례가 하나 더 생길 수 있다 |
| `integrate_decisions`의 기록 | `PermissionRequest`, `PreToolUse`(질문), `Stop` 등 | 뒤에서 돌아 늦추지 않는다 |

## 미리 한 점검 (앱이 아님)
2026-12-23 15:20. `claude -p`로 전역 훅 없이 돌렸다. 설정과 응답 모양이 맞는지만 본 것이라 **통과 근거로 쓰지 않는다.**
| 점검 | 결과 |
|---|---|
| 꺼진 서버로 연결 | 1~27ms 만에 실패. 세션은 오류 없이 끝남. 다만 `SessionEnd` 훅이 실패했다는 안내 한 줄이 나옴 |
| 권한 허락 1번, 거부 1번 | 둘 다 반영. 거부 이유도 Claude에게 전달됨 |
| 깨우기 1번 | 한글 답을 바르게 읽음. 다음 `Stop`에서 기다릴 답이 없어 끝났고 되풀이되지 않음 |
| 하위 폴더의 설정 읽기 | git 저장소의 하위 폴더인데도 읽힘 |
| 다른 웹 페이지인 척한 요청(`Origin`, `Host`) | 403으로 막음 |

## 앱 실험 기록
아직 없다.
