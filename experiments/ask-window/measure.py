"""시험 세션의 대화 기록에서 지시마다 창으로 물었는지, 글로 남기고 끝냈는지 센다.

사용: python -X utf8 measure.py 2026-12-23T16:30
시험 폴더의 세션만 읽는다(지어낸 자료뿐이다).
"""
import json
import sys
from datetime import datetime
from pathlib import Path

DIR = Path.home() / ".claude" / "projects" / "C--project-control-tower-experiments-connection-sandbox"
since = datetime.fromisoformat(sys.argv[1]).astimezone()


def t(e):
    return datetime.fromisoformat(e["timestamp"].replace("Z", "+00:00")).astimezone()


for f in sorted(DIR.glob("*.jsonl"), key=lambda p: p.stat().st_mtime):
    rows = []
    for line in f.open(encoding="utf-8"):
        e = json.loads(line)
        if e.get("timestamp") and not e.get("isSidechain") and t(e) >= since:
            rows.append(e)
    if not rows:
        continue
    print("\n== 세션", f.stem[:8])
    asked = {}
    for e in rows:
        c = (e.get("message") or {}).get("content")
        blocks = [{"type": "text", "text": c}] if isinstance(c, str) else c or []
        at = t(e).strftime("%H:%M:%S")
        for b in blocks:
            kind = b.get("type")
            if e["type"] == "user" and kind == "text" and not e.get("isMeta"):
                print(f"\n{at} [지시] {b['text'][:90]!r} 모드={e.get('permissionMode')}")
            elif kind == "tool_use" and b["name"] == "AskUserQuestion":
                asked[b["id"]] = t(e)
                for q in b["input"]["questions"]:
                    print(f"{at}   [창] {q['question'][:110]} / {[o['label'] for o in q['options']]}")
            elif kind == "tool_use" and b["name"].endswith("wrap_up"):
                i = b["input"]
                print(f"{at}   [마무리] 질문={i.get('ask')!r} 멈춤={i.get('blocked')}")
            elif kind == "tool_result" and b.get("tool_use_id") in asked:
                sec = (t(e) - asked.pop(b["tool_use_id"])).total_seconds()
                print(f"{at}   [창의 답] {sec:.0f}초 뒤 오류={b.get('is_error', False)} {str(b.get('content'))[:160]}")
            elif e["type"] == "assistant" and kind == "text":
                print(f"{at}   [글 끝] …{b['text'][-90:]!r}")
