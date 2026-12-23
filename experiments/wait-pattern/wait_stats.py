"""지난 30일 세션 기록에서 기다림을 종류별로 센다. 숫자만 출력하고 원문은 출력하지 않는다."""
import json, statistics as st
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path.home() / ".claude" / "projects"
SINCE = datetime.now(timezone.utc) - timedelta(days=30)


def ts(e):
    v = e.get("timestamp")
    return datetime.fromisoformat(v.replace("Z", "+00:00")) if v else None


def human(e):
    if e.get("type") != "user" or e.get("isMeta") or e.get("isSidechain") or e.get("isCompactSummary"):
        return False
    c = (e.get("message") or {}).get("content")
    if isinstance(c, list):
        if any(isinstance(b, dict) and b.get("type") == "tool_result" for b in c):
            return False
        c = " ".join(b.get("text", "") for b in c if isinstance(b, dict))
    c = (c or "").lstrip()
    return bool(c) and not c.startswith(("<task-notification", "<side-sessions-event", "<ci-monitor", "<local-command", "[Request interrupted", "<command-name>", "Caveat:"))


modes, entry, tools_all = Counter(), Counter(), Counter()
ask, gaps = [], defaultdict(list)
denied = 0
SEEN = set()
hooks = Counter()
sessions = 0
for f in sorted(ROOT.glob("*/*.jsonl"), key=lambda p: p.stat().st_mtime):
    if datetime.fromtimestamp(f.stat().st_mtime, timezone.utc) < SINCE:
        continue
    es = []
    for line in f.open(encoding="utf-8", errors="replace"):
        try:
            es.append(json.loads(line))
        except ValueError:
            pass
    es = [e for e in es if ts(e) and ts(e) >= SINCE and not e.get("isSidechain")]
    es = [e for e in es if e.get("uuid") not in SEEN]
    SEEN.update(e["uuid"] for e in es if e.get("uuid"))
    if not es or next((e.get("entrypoint") for e in es if e.get("entrypoint")), "?") != "claude-desktop":
        continue
    sessions += 1
    for e in es:
        a = e.get("attachment") or {}
        if a.get("hookEvent"):
            hooks[a["hookEvent"]] += 1
    entry[next((e.get("entrypoint") for e in es if e.get("entrypoint")), "?")] += 1
    pend = {}
    last_t, wrap = None, None
    for e in es:
        t = ts(e)
        c = (e.get("message") or {}).get("content")
        if e.get("type") == "assistant" and isinstance(c, list):
            for b in c:
                if isinstance(b, dict) and b.get("type") == "tool_use":
                    tools_all[b["name"]] += 1
                    if b["name"] == "AskUserQuestion":
                        pend[b["id"]] = t
                    if b["name"].endswith("__wrap_up"):
                        i = b.get("input") or {}
                        wrap = "blocked" if i.get("blocked") else "ask" if i.get("ask") else "recap"
            last_t = t
        elif human(e):
            if e.get("permissionMode"):
                modes[e["permissionMode"]] += 1
            if last_t:
                gaps[wrap or "no_wrap"].append((t - last_t).total_seconds() / 60)
            last_t, wrap = None, None
        elif e.get("type") == "user" and isinstance(c, list):
            for b in c:
                if isinstance(b, dict) and b.get("type") == "tool_result":
                    if b.get("tool_use_id") in pend:
                        ask.append((t - pend.pop(b["tool_use_id"])).total_seconds() / 60)
                    s = b.get("content")
                    s = s if isinstance(s, str) else json.dumps(s, ensure_ascii=False)
                    if b.get("is_error") and "doesn't want to proceed" in (s or ""):
                        denied += 1


def show(name, xs):
    a = [x for x in xs if 0 <= x <= 240]
    if not a:
        print(name, "n=", len(xs)); return
    print(f"{name}: n={len(xs)} (4시간 초과 {sum(x > 240 for x in xs)}) 중앙값 {st.median(a):.1f}분, "
          f"30분 초과 {sum(x > 30 for x in a)}건 {sum(x > 30 for x in a) / len(a):.0%}, 합계 {sum(a) / 60:.1f}시간, 30분 초과분 합계 {sum(x for x in a if x > 30) / 60:.1f}시간")


print("세션", sessions, dict(entry))
print("지시 때 권한 모드", dict(modes))
print("도구 호출", sum(tools_all.values()), "AskUserQuestion", tools_all["AskUserQuestion"], "사용자 거부", denied)
show("선택 질문 답까지", ask)
for k, v in gaps.items():
    show("차례 끝→다음 지시 [" + k + "]", v)
show("남긴 질문 합계 [blocked+ask]", gaps["blocked"] + gaps["ask"])
show("전체", [x for v in gaps.values() for x in v])
print("기록에 남은 훅 이벤트", dict(hooks))
