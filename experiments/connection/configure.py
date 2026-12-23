"""시험 폴더의 .claude/settings.json을 실험에 맞게 바꾼다. 답하는 훅은 한 번에 하나만 켠다.

사용: python configure.py permission | question-request | question-pre | web-answer | wake | final | outage | observe | off
final은 question-pre와 wake를 함께 켠다. 서로 다른 이벤트라 결과가 섞이지 않는다.
outage는 답하는 훅을 모두 켠다. 서버를 끈 채로 앱이 평소처럼 움직이는지 볼 때만 쓴다.
off는 시험용 설정 파일을 지운다. 기록만 하는 훅(observe)은 답을 하지 않으므로 모든 실험에 함께 켠다.
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
TARGET = HERE / "sandbox" / ".claude" / "settings.json"
URL = "http://127.0.0.1:8791"
OBSERVE = ["UserPromptSubmit", "PostToolUse", "PostToolUseFailure", "Stop", "StopFailure",
           "Interrupt", "Notification", "SessionEnd"]


def http(path, timeout):
    return {"type": "http", "url": URL + path, "timeout": timeout}


def build(mode):
    hooks = {e: [{"hooks": [http("/observe", 5)]}] for e in OBSERVE}
    answering = {
        "permission": ("PermissionRequest", {"matcher": "Bash|PowerShell", "hooks": [http("/hook/permission", 600)]}),
        "question-request": ("PermissionRequest", {"matcher": "AskUserQuestion", "hooks": [http("/hook/question", 600)]}),
        "web-answer": ("PermissionRequest", {"matcher": "AskUserQuestion", "hooks": [http("/hook/question", 3600)]}),
        "question-pre": ("PreToolUse", {"matcher": "AskUserQuestion", "hooks": [http("/hook/question", 600)]}),
        "wake": ("Stop", {"hooks": [{"type": "command", "command": sys.executable, "args": [str(HERE / "waiter.py")],
                                     "asyncRewake": True, "timeout": 3600}]}),
    }
    if mode not in (*answering, "final", "outage", "observe"):
        sys.exit(__doc__)
    for name, (event, entry) in answering.items():
        if mode == name or (mode == "outage" and name != "web-answer") or (mode == "final" and name in ("question-pre", "wake")):
            hooks.setdefault(event, []).append(entry)
    return {"permissions": {"ask": ["Bash(python --version)", "PowerShell(python --version)"]}, "hooks": hooks}


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) == 2 else ""
    if mode == "off":
        TARGET.unlink(missing_ok=True)
        print("시험용 설정을 지웠다")
    else:
        text = json.dumps(build(mode), ensure_ascii=False, indent=2) + "\n"
        TARGET.parent.mkdir(parents=True, exist_ok=True)
        TARGET.write_text(text, encoding="utf-8", newline="\n")
        print("켠 실험:", mode, "→", TARGET)
