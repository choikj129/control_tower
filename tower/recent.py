"""최근 작업(W21, docs/design/data-and-rules.md 11절). 세션마다 마지막에 한 일 하나를 프로젝트로 묶는다.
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
    s = {"name": "", "cwd": "", "asked_at": None, "last_prompt": "", "did": "", "did_at": None}
    wrapped = False
    with open(path, "rb") as lines:
        for raw in lines:
            title = b'"type":"custom-title"' in raw[:200]
            human = b'"type":"user"' in raw and b'"kind":"human"' in raw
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
                if d["type"] == "user" and (d.get("origin") or {}).get("kind") == "human":
                    if T.by_user(words):
                        s.update(asked_at=at, last_prompt=T.first_line(T.mask(T.human_prompt(words)), 80))
                        wrapped = False
                elif d["type"] == "assistant":
                    recap = next((str(p["input"].get("recap") or "") for p in parts
                                  if p.get("type") == "tool_use" and str(p.get("name")).endswith("__wrap_up")), "")
                    if recap.strip():
                        s.update(did=T.mask(recap.strip()), did_at=at)
                        wrapped = True
                    elif words.strip() and not wrapped and s["asked_at"] and message.get("stop_reason") == "end_turn":
                        s.update(did=T.first_line(T.mask(words), 200), did_at=at)
            except (ValueError, KeyError, TypeError, AttributeError):
                continue
    return s if s["asked_at"] else None


def rooms(sessions, old, now):
    """프로젝트마다 한 줄. sessions는 지금 들고 있는 세션, old는 past()의 결과다."""
    by = {}
    for sid in {*sessions, *old}:
        s, p = sessions.get(sid) or {}, old.get(sid) or {}
        if s.get("desktop") is False:
            continue
        asked = max(s.get("asked_at") or 0, p.get("asked_at") or 0)
        new = s if (s.get("did_at") or 0) >= (p.get("did_at") or 0) else p
        working, at = s.get("state") == "working", new.get("did_at") or asked
        if now - asked >= SPAN:
            continue
        prompt = s.get("last_prompt") or p.get("last_prompt") or ""
        cwd = s.get("cwd") or p.get("cwd") or ""
        name = s.get("project") or project_of(cwd)
        host = s.get("host_id") or ""
        by.setdefault(NO_PROJECT if _SCRATCH.match(name) else name, []).append({
            "session": s.get("name") or p.get("name") or "", "cwd": cwd, "at": at, "working": working,
            "moved": max(at, (s.get("moved_at") or 0) if working else 0),
            "text": plain(new.get("did")) or (f"마지막 지시: {prompt}" if prompt else "끝낸 일이 아직 없어요"), "link": link(host)})
    out = []
    for name, jobs in by.items():
        jobs.sort(key=lambda j: -j["moved"])
        out.append({"key": "recent:" + name, "project": name, "moved": jobs[0]["moved"],
                    "working": any(j["working"] for j in jobs), "jobs": jobs[:50]})
    return sorted(out, key=lambda r: -r["moved"])


def plain(text):
    """화면은 글자를 그대로 보이므로 굵게, 코드, 링크 표시를 뺀다."""
    return _LINK.sub(r"\1", str(text or "")).replace("**", "").replace("`", "")


def link(host):
    return f"claude://claude.ai/epitaxy/{host}" if str(host).startswith("local_") else ""
