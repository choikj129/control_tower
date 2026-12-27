"""최근 작업과 예약 작업(W21, W33, docs/design/data-and-rules.md 11절). 세션마다 마지막에 한 일 하나를 묶는다.
한 일은 규칙(rules.py)이 훅에서 받아 세션에 적는다. 여기의 past()는 관제탑이 꺼져 있던 동안을 채우는 보조다."""
import json
import re
import time
from datetime import datetime
from pathlib import Path

from . import text as T
from .rules import DAY, project_of

TRANSCRIPTS = Path.home() / ".claude" / "projects"
SPAN = 7 * DAY
_SCRATCH = re.compile(r"^scratch-\d{4}-\d\d-\d\d-")
NO_PROJECT = "프로젝트 없음"
_WHEN = re.compile(r"^\s*(?:【([^】]{1,40})】)?\s*(.*)$", re.S)     # "【매일 24시】개발 노트 정리"처럼 이름 앞에 적은 때
_LINK = re.compile(r"\[([^\]\n]{1,200})\]\([^)\n]{1,500}\)")


def past(folder, now, rest=0.01):
    """대화 기록에서 세션 ID -> 마지막에 한 일. 읽기만 하고, 양식은 공식 문서에 없어 모르는 줄은 건너뛴다."""
    out = {}
    try:
        files = list(Path(folder).glob("*/*.jsonl"))
    except OSError:
        return out
    for f in files:
        try:
            if now - f.stat().st_mtime < SPAN:
                found = _read(f, now)
                if found:
                    out[f.stem] = found
        except OSError:
            continue
        time.sleep(rest)                         # 훅에 답하는 일이 먼저다
    return out


def _read(path, now):
    s = {"name": "", "cwd": "", "asked_at": None, "last_prompt": "", "did": "", "did_at": None,
         "task": "", "ran_at": None}
    wrapped = False
    with open(path, "rb") as lines:
        for raw in lines:
            title = b'"type":"custom-title"' in raw[:200]
            human = b'"type":"user"' in raw and (b'"kind":"human"' in raw or b'"scheduled-trigger"' in raw)
            reply = b'"type":"assistant"' in raw and (b'__wrap_up"' in raw or b'"type":"text"' in raw)
            if not (title or human or reply):
                continue
            try:
                d = json.loads(raw)
                if title:
                    s["name"] = T.first_line(T.mask(str(d.get("customTitle") or "")), 80) or s["name"]
                    continue
                if d.get("isSidechain") or d.get("isMeta"):
                    continue
                if d.get("entrypoint") not in (None, "claude-desktop"):
                    return None                  # 명령줄로 돌린 세션
                at = datetime.fromisoformat(d["timestamp"].replace("Z", "+00:00")).timestamp()
                s["cwd"] = s["cwd"] or str(d.get("cwd") or "")
                if now - at > SPAN:
                    continue
                message = d["message"]
                parts = message["content"] if isinstance(message["content"], list) else [{"type": "text", "text": message["content"]}]
                words = "\n".join(str(p.get("text") or "") for p in parts if p.get("type") == "text")
                origin = d.get("origin") or {}
                if d["type"] == "user" and origin.get("subkind") == "scheduled-trigger":
                    if T.scheduled(words):
                        s.update(task=T.scheduled(words), ran_at=at)
                        wrapped = False
                elif d["type"] == "user" and origin.get("kind") == "human":
                    if T.by_user(words):
                        s.update(asked_at=at, last_prompt=T.first_line(T.mask(T.human_prompt(words)), 80))
                        wrapped = False
                elif d["type"] == "assistant":
                    recap = next((str(p["input"].get("recap") or "") for p in parts
                                  if p.get("type") == "tool_use" and str(p.get("name")).endswith("__wrap_up")), "")
                    if recap.strip():
                        s.update(did=T.mask(recap.strip()), did_at=at)
                        wrapped = True
                    elif words.strip() and not wrapped and (s["asked_at"] or s["ran_at"]) and message.get("stop_reason") == "end_turn":
                        s.update(did=T.first_line(T.mask(words), 200), did_at=at)
            except (ValueError, KeyError, TypeError, AttributeError):
                continue
    return s if s["asked_at"] or s["ran_at"] else None


def _all(sessions, old):
    """두 곳에서 온 것을 세션마다 하나로 맞춘다. 한 일은 나중 것을 쓴다."""
    for sid in {*sessions, *old}:
        s, p = sessions.get(sid) or {}, old.get(sid) or {}
        if s.get("desktop") is False:
            continue
        new = s if (s.get("did_at") or 0) >= (p.get("did_at") or 0) else p
        both = {k: s.get(k) or p.get(k) or "" for k in ("name", "cwd", "last_prompt", "task")}
        yield {**both, "sid": sid, "project": s.get("project") or project_of(both["cwd"]), "working": s.get("state") == "working",
               "asked": max(s.get("asked_at") or 0, p.get("asked_at") or 0), "ran": max(s.get("ran_at") or 0, p.get("ran_at") or 0),
               "did": plain(new.get("did")), "did_at": new.get("did_at") or 0, "moved": s.get("moved_at") or 0,
               "link": link(s.get("host_id"))}


def _group(key, project, jobs, **more):
    jobs.sort(key=lambda j: -j["moved"])
    return {"key": key, "project": project, "moved": jobs[0]["moved"], "working": any(j["working"] for j in jobs),
            "jobs": jobs[:200], **more}


def _project(name):
    return NO_PROJECT if _SCRATCH.match(name) else name


def rooms(sessions, old, now):
    """최근 작업: 사용자가 지시한 세션을 프로젝트마다 한 줄. sessions는 지금 들고 있는 세션, old는 past()의 결과다."""
    by = {}
    for s in _all(sessions, old):
        if now - s["asked"] >= SPAN:
            continue
        at = s["did_at"] or s["asked"]
        by.setdefault(_project(s["project"]), []).append({
            "sid": s["sid"], "session": s["name"], "cwd": s["cwd"], "at": at, "working": s["working"], "link": s["link"],
            "moved": max(at, s["moved"] if s["working"] else 0),
            "text": s["did"] or (f"마지막 지시: {s['last_prompt']}" if s["last_prompt"] else "끝낸 일이 아직 없어요")})
    return sorted((_group("recent:" + p, p, jobs) for p, jobs in by.items()), key=lambda r: -r["moved"])


def routines(sessions, old, now):
    """예약 작업: 예약 이름마다 한 줄, 돈 때마다 하나. 때는 시작한 때다."""
    by = {}
    for s in _all(sessions, old):
        if not s["task"] or now - s["ran"] >= SPAN:
            continue
        ended = s["did"] and s["did_at"] >= s["ran"]
        by.setdefault(s["task"], []).append((s, {
            "sid": s["sid"], "session": s["name"], "cwd": s["cwd"], "at": s["ran"], "moved": s["ran"], "working": s["working"], "link": s["link"],
            "text": s["did"] if ended else "지금 돌고 있어요" if s["working"] else "끝낸 기록이 없어요. 앱에서 확인해 주세요"}))
    out = []
    for task, runs in by.items():
        last = max(runs, key=lambda r: r[1]["at"])[0]
        when, title = _WHEN.match(last["name"]).groups()
        out.append(_group("routine:" + task, _project(last["project"]), [j for _, j in runs], title=title or task, when=when or ""))
    return sorted(out, key=lambda r: -r["moved"])


def plain(text):
    """화면은 글자를 그대로 보이므로 굵게, 코드, 링크 표시를 뺀다."""
    return _LINK.sub(r"\1", str(text or "")).replace("**", "").replace("`", "")


def link(host):
    return f"claude://claude.ai/epitaxy/{host}" if str(host).startswith("local_") else ""
