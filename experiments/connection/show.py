"""서버 기록을 읽기 쉽게 보여 준다. 사용: python -X utf8 show.py 15:45[:00]"""
import json
import sys
from pathlib import Path

for line in (Path(__file__).parent / "logs" / "events.jsonl").open(encoding="utf-8"):
    d = json.loads(line)
    at, kind, x = d["at"][11:], d["kind"], d.get("data") or {}
    if at < sys.argv[1] or kind == "plan":
        continue
    s = (d.get("session") or "")[:6]
    if kind == "observe":
        text = x.get("tool_response") or x.get("last_assistant_message") or x.get("prompt") or x.get("message") or x.get("error") or x.get("reason") or ""
        print(at, s, "OBS", d["event"], x.get("permission_mode"), x.get("tool_name") or "", x.get("notification_type") or "",
              {k: x[k] for k in ("source", "reason", "via", "is_interrupt") if k in x}, repr(text)[:400])
    else:
        print(at, s, kind, {k: v for k, v in d.items() if k not in ("at", "kind", "session", "fields", "cwd")})
