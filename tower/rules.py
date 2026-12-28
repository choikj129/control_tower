"""자료를 다루는 규칙(docs/design/data-and-rules.md). 파일, 시계, 네트워크를 쓰지 않는다. 시각은 모두 받아서 쓴다."""
import hashlib
import json
import re
from pathlib import PureWindowsPath

from . import text as T

NOW_KINDS = {"permission": 1, "question": 1, "unknown": 1, "closing": 2, "proposal": 3, "decision": 4, "failure": 5}
KIND_NAME = {"permission": "권한 요청", "question": "선택 질문", "unknown": "알 수 없는 기다림", "closing": "멈추고 남긴 질문", "proposal": "마무리 질문",
             "decision": "작업을 막는 결정", "failure": "실패로 멈춤"}
LEFTOVER = ("question", "closing", "proposal", "failure")     # 세션이 닫혀도 남기는 것
REST = ("closing", "proposal")                   # 차례를 끝내면서 물은 것. 세션이 이미 쉬고 있다
DAY = 86400
NOTIFY_AFTER = 1800
WHY_RESTART = "관제탑을 다시 켜기 전에 온 질문이라 앱에서만 답할 수 있어요"
WHY_LONG = "오래 기다려서 이제 앱에서만 답할 수 있어요"
WHY_KIND = "답은 앱에서 해요"
WHY_UNREAD = "결정 문서를 읽지 못해서 앱에서 답해요"
WHY_DOC = "결정 문서에 앱에서만 승인할 일이 있어 앱에서 답해요"


def digest(*parts):
    return hashlib.sha256(json.dumps(parts, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()[:16]


def project_of(cwd, root="C:\\project"):
    path, base = PureWindowsPath(str(cwd or "")), PureWindowsPath(root)
    try:
        rest = path.relative_to(base).parts
        if rest:
            return rest[0]
    except ValueError:
        pass
    if len(path.parts) == 3 and path.parts[1].lower() == "users":
        return "홈 폴더"                         # 폴더 이름이 곧 Windows 계정 이름이라 알림에 담지 않는다
    return path.name or "알 수 없는 폴더"


def norm(path):
    return str(PureWindowsPath(str(path or ""))).lower()


class Board:
    """세션과 항목을 들고 있다가 신호가 올 때마다 규칙대로 바꾼다. 바뀐 것은 dirty에 모인다."""

    def __init__(self, root="C:\\project"):
        self.root = root
        self.sessions, self.items = {}, {}
        self.docs = {}                           # 경로 -> {project, assumptions, error}
        self.source = {}                         # 이름 -> {ok_at, fail_at, why, fails}
        self.dirty_sessions, self.dirty_items = set(), set()
        self.bad_signals = 0
        self.no_summary = 0
        self.silent = set()                      # 일하다 쉬는데 훅이 하나도 안 온 세션
        self.started_at = None
        self.alive = set()                       # 훅의 연결이 살아 있는 세션. 닫혔을 리 없다
        self.seq = 0

    # --- 저장된 것 되살리기 ---------------------------------------------------
    def restore(self, sessions, items, now):
        self.started_at = now
        for s in sessions:
            self.sessions[s["id"]] = {**self._blank(s["id"]), **s}
        for i in items:
            self.items[i["key"]] = i
            if i["state"] == "waiting" and (i["kind"] == "question" or i["kind"] == "permission" and i["answer_in"] == "web"):
                self.only_app(i, WHY_RESTART)
                if i.get("answer_state") == "sent":
                    self._set(i, answer_state="failed")
            if i["state"] == "waiting" and now - i["since"] > 3600 and not i.get("notified_at"):
                self._set(i, notify_skip="old")  # 꺼져 있는 동안 오래된 것을 켜자마자 알리지 않는다
            if i["state"] == "waiting" and i["kind"] != "decision":
                i["seen_waiting"] = True         # 꺼져 있는 동안 풀렸으면 첫 상태 읽기에서 지운다

    @staticmethod
    def _blank(sid):
        return {"id": sid, "name": "", "cwd": "", "project": "", "state": "unknown", "last_prompt": "", "step": "",
                "transcript_path": "", "turn_started_at": None, "moved_at": None, "checked_at": None,
                "asked_at": None, "did": "", "did_at": None, "task": "", "ran_at": None}

    def only_app(self, item, why):
        """기다리던 연결이 끝났다. 이제 앱에서만 답한다."""
        self._set(item, answer_in="app", answer_why=why)
        if item["kind"] == "permission":
            self._set(item, questions=[])        # 허용·거부는 웹에서 답할 수 있을 때만 보인다

    def _touch(self, s):
        self.dirty_sessions.add(s["id"])

    def _set(self, item, **kw):
        if any(item.get(k) != v for k, v in kw.items()):
            item.update(kw)
            self.dirty_items.add(item["key"])

    def _of(self, sid, *kinds, state="waiting"):
        return [i for i in self.items.values() if i["session_id"] == sid and i["state"] == state
                and (not kinds or i["kind"] in kinds)]

    def _add(self, now, kind, project, sid, title, content, **kw):
        self.seq += 1
        key = kw.pop("key", None) or f"{sid}:{kind}:{digest(content)}:{int(now * 1000)}{self.seq % 1000:03d}"
        item = {"key": key, "kind": kind, "project": project, "session_id": sid or "", "title": T.mask(title), "detail": {},
                "questions": [], "doc_path": "", "doc_no": "", "merged_into": "", "since": now, "urgent": 0,
                "answer_in": "app", "answer_why": "", "answer_state": "", "answered_in": "", "state": "waiting",
                "gone_at": None, "gone_why": "", "notified_at": None, "notify_skip": "", "content": digest(content)}
        item.update({k: T.mask(v) if k in ("detail", "questions") else v for k, v in kw.items()})
        self.items[key] = item
        self.dirty_items.add(key)
        return item

    def _gone(self, item, now, why, answered=""):
        if item["state"] == "gone":
            return
        if item["kind"] == "permission" and item.get("answer_state") == "sent":
            got = why in ("status", "turn_ended")        # 권한은 답을 돌려받지 못한다. 기다림이 풀린 것으로 안다
            self._set(item, answer_state="received" if got else "failed")
            answered = "web" if got else answered
        self._set(item, state="gone", gone_at=now, gone_why=why, answered_in=answered or item.get("answered_in", ""),
                  merged_into="")
        for d in self.items.values():
            if d["merged_into"] == item["key"]:  # 답은 받았고 세션이 문서에 옮겨 적기 전이다. 이번 차례가 끝날 때까지 숨긴다
                self._set(d, merged_into="", settled=item["session_id"] if why in ("answered", "new_prompt", "status") else "")

    def _unsettle(self, sid):
        """차례가 끝났는데도 문서에 답이 없으면 결정 항목을 다시 보인다."""
        for d in self.items.values():
            if d.get("settled") == sid:
                self._set(d, settled="")

    # --- 세션 -----------------------------------------------------------------
    def session(self, sid, cwd="", now=None):
        s = self.sessions.get(sid)
        if s is None:
            s = self.sessions[sid] = self._blank(sid)
            self._touch(s)
        if cwd and not s["cwd"]:                 # 작업 도중 바뀔 수 있어 처음 폴더를 쓴다
            s.update(cwd=str(cwd), project=project_of(cwd, self.root))
            self._touch(s)
        return s

    def _state(self, s, state):
        if s["state"] != state:
            s["state"] = state
            self._touch(s)

    # --- 훅 -------------------------------------------------------------------
    def handle(self, ev, now):
        """훅 하나를 처리한다. 다시 읽을 결정 문서의 경로 목록을 돌려준다."""
        name, sid = ev.get("hook_event_name"), ev.get("session_id")
        if not name or not sid:
            raise ValueError("이벤트 이름이나 세션이 없음")
        s = self.session(sid, ev.get("cwd"), now)
        s["moved_at"] = s["heard_at"] = now
        s["missing"] = 0
        if ev.get("cwd"):
            s["now_cwd"] = str(ev["cwd"])
        self.silent.discard(sid)
        if ev.get("transcript_path"):
            s["transcript_path"] = str(ev["transcript_path"])
        if ev.get("session_title"):
            s["name"] = T.first_line(T.mask(str(ev["session_title"])), 80)
        self._touch(s)
        data = ev.get("tool_input") if isinstance(ev.get("tool_input"), dict) else {}
        tool = str(ev.get("tool_name") or "")
        read = []
        if name == "UserPromptSubmit":
            self._prompt(s, ev, now)
        elif name == "PermissionRequest":
            self._request(s, tool, data, now)
        elif name == "PostToolUse":
            read = self._tool_done(s, tool, data, ev.get("tool_response"), now)
        elif name == "Stop":
            self._stop(s, ev, now)
        elif name == "StopFailure":
            self._fail(s, ev, now)
        elif name == "Interrupt":
            self._state(s, "resting")
            for i in self._of(sid, "permission", "question", "unknown"):
                self._gone(i, now, "interrupt", "app")
            self._unsettle(sid)
        elif name == "SessionEnd":
            self.close(sid, now)
        self.merge()
        return read

    def _prompt(self, s, ev, now):
        said = T.human_prompt(ev.get("prompt"))
        s["wrap"] = None
        task = T.scheduled(ev.get("prompt"))
        if task:
            s["task"], s["ran_at"] = task, now
        s["counts"] = bool(task) or T.by_user(ev.get("prompt"))
        self._state(s, "working")
        if not said:
            return
        if s["counts"] and not task:
            s["asked_at"] = now
        s["turn_started_at"] = now
        s["last_prompt"] = T.first_line(T.mask(said), 80)
        s["step"], s["plan"] = "", None
        for i in list(self.items.values()):
            if i["session_id"] == s["id"] and i["state"] != "gone" and i["kind"] != "decision":
                self._gone(i, now, "new_prompt", "app" if i["kind"] in ("question", "closing", "proposal") else "")
        self._forget_leftover(s, now)

    def _forget_leftover(self, s, now):
        """다시 켠 세션은 ID가 바뀔 수 있어, 같은 폴더의 같은 이름 세션에 남은 질문도 지운다."""
        for i in list(self.items.values()):
            if i["state"] != "closed":
                continue
            old = self.sessions.get(i["session_id"]) or {}
            same = old.get("cwd") and norm(old["cwd"]) == norm(s["cwd"]) and old.get("name") and old["name"] == s["name"]
            if i["session_id"] == s["id"] or same:
                self._gone(i, now, "reopened")

    def _request(self, s, tool, data, now):
        self._state(s, "waiting")
        for i in self._of(s["id"], "unknown"):
            self._gone(i, now, "known")
        s["wait_unknown"] = None
        return self.request_item(s, tool, data, now)

    def request_item(self, s, tool, data, now):
        """두 훅(기록, 답 기다림)이 모두 부르므로 이미 있으면 그것을 돌려준다."""
        return self.ask_item(s, data, now) if tool == "AskUserQuestion" else self._permission(s, tool, data, now)

    def _permission(self, s, tool, data, now):
        content = digest([tool, data])
        for i in self._of(s["id"], "permission"):
            if i["content"] == content:
                return i
        plan = str(data.get("plan") or "") if tool == "ExitPlanMode" else ""
        said = str(data.get("description") or "")
        return self._add(now, "permission", s["project"], s["id"], T.permission_title(tool, data), [tool, data],
                         detail={"code": T.permission_code(tool, data)[:4000], "tool": tool,
                                 "background": (f"Claude의 설명: {said}" if said else plan)[:8000]}, answer_why=WHY_KIND)

    def ask_item(self, s, data, now):
        """선택 질문. 두 훅(기록, 답 기다림)이 모두 부르므로 이미 있으면 그것을 돌려준다."""
        asked = [q for q in data.get("questions") or [] if isinstance(q, dict)]
        content = digest(asked)
        for i in self._of(s["id"], "question"):
            if i["content"] == content:
                return i
        self._forget_leftover(s, now)
        shown = []
        for q in asked:
            options = []
            for o in q.get("options") or []:
                label, rec = T.split_recommended(o.get("label"))
                options.append({"label": label, "description": str(o.get("description") or ""), "recommended": rec})
            shown.append({"question": str(q.get("question") or ""), "header": str(q.get("header") or ""),
                          "multi": bool(q.get("multiSelect")), "options": options})
        title = shown[0]["question"] if shown else "무엇을 묻는지 읽지 못했어요"
        return self._add(now, "question", s["project"], s["id"], title, asked, questions=shown, answer_why=ask_only(asked) or WHY_KIND)

    def _tool_done(self, s, tool, data, response, now):
        if tool in ("AskUserQuestion", "ExitPlanMode") or not self._of(s["id"], "permission", "question"):
            self._state(s, "working")
        if tool in ("AskUserQuestion", "ExitPlanMode"):
            if tool == "ExitPlanMode":
                for i in self._of(s["id"], "permission"):
                    if i["detail"].get("tool") == tool:
                        self._gone(i, now, "answered", "app")
                return []
            asked = [q for q in data.get("questions") or [] if isinstance(q, dict)]
            mine = self._of(s["id"], "question")
            hit = [i for i in mine if i["content"] == digest(asked)] or mine[:1]
            for i in hit:
                self.answered(i, find_answers(data, response), now)
            return []
        if tool in ("Write", "Edit"):
            path = str(data.get("file_path") or "")
            if PureWindowsPath(path).name.lower() == "decision.md":
                s.setdefault("edited", {})[norm(path)] = s.get("turn_started_at") or now
                return [path]
            return []
        if tool.endswith("__wrap_up"):
            s["wrap"] = {"ask": str(data.get("ask") or ""), "recap": str(data.get("recap") or ""),
                         "blocked": data.get("blocked") is True,
                         "options": [str(a["label"]) for a in data.get("actions") or [] if isinstance(a, dict) and a.get("label")]}
        elif tool.endswith("__update_plan"):
            self._plan(s, data)
        return []

    def answered(self, item, answers, now):
        """세션이 답을 받았다. 웹에서 보낸 답과 같으면 웹에서 답한 것으로 센다."""
        web = item.get("answer_state") in ("sent", "failed") and item.get("sent_digest") == digest(answers)
        if web:
            self._set(item, answer_state="received")
        elif item.get("answer_state") in ("sent", "failed"):
            self._set(item, answer_state="already")
        self._gone(item, now, "answered", "web" if web else "app")

    def _plan(self, s, data):
        if isinstance(data.get("items"), list):
            s["plan"] = [[str(i.get("content") or ""), str(i.get("status") or "pending")] for i in data["items"]
                         if isinstance(i, dict)]
        plan = s.get("plan")
        if not plan:
            return
        if data.get("advance"):
            at = next((n for n, x in enumerate(plan) if x[1] == "in_progress"), None)
            if at is not None:
                plan[at][1] = "completed"
            nxt = next((x for x in plan if x[1] == "pending"), None)
            if nxt:
                nxt[1] = "in_progress"
        for n in data.get("done") or []:
            if isinstance(n, int) and 0 < n <= len(plan):
                plan[n - 1][1] = "completed"
        n = data.get("start")
        if isinstance(n, int) and 0 < n <= len(plan):
            plan[n - 1][1] = "in_progress"
        s["step"] = T.first_line(T.mask(next((x[0] for x in plan if x[1] == "in_progress"), "")), 80)

    def _stop(self, s, ev, now):
        busy = bool(ev.get("background_tasks"))
        self._state(s, "working" if busy else "resting")
        self._unsettle(s["id"])
        for i in self._of(s["id"], "permission", "question", "unknown"):
            self._gone(i, now, "turn_ended")
        wrap = s.get("wrap")
        if s.get("desktop"):
            self.no_summary = 0 if wrap else self.no_summary + 1
        last = str(ev.get("last_assistant_message") or "")
        # 최근 작업과 예약 작업(W21, W33): 앱이 스스로 보낸 글로 돈 차례는 요약을 남겼을 때만 적는다
        did = T.mask(wrap["recap"].strip()) if wrap else ""
        if not did and not busy and s.get("counts"):
            did = T.first_line(T.mask(last), 200)
        if did:
            s["did"], s["did_at"] = did, now
            self._touch(s)
        if wrap and (wrap["blocked"] or wrap["ask"]):
            kind, title = "closing" if wrap["blocked"] else "proposal", wrap["ask"] or T.first_line(T.mask(wrap["recap"]), 200)
        elif busy:
            return
        else:
            kind, title = "done", T.first_line(T.mask(wrap["recap"] if wrap else last), 200) or "차례를 마쳤어요"
        old = self._of(s["id"], "closing", "proposal", "done")
        content = [kind, title]
        if any(i["content"] == digest(content) for i in old):
            return
        if kind == "done" and any(i["kind"] != "done" for i in old):
            return                               # 남긴 질문은 새 지시나 새 질문이 올 때까지 둔다
        for i in old:
            self._gone(i, now, "replaced")
        wrap = wrap or {"recap": "", "options": []}
        options = [{"label": o, "description": "", "recommended": n == 0} for n, o in enumerate(wrap["options"])]
        qs = [{"question": title, "header": "", "multi": False, "options": options}] if kind != "done" else []
        self._add(now, kind, s["project"], s["id"], title, content, questions=qs, answer_why=WHY_KIND,
                  detail={"background": f"Claude가 마지막에 남긴 요약: {wrap['recap']}" if wrap["recap"] else "",
                          "last": T.mask(last)[-4000:] if kind != "done" else ""})

    def _fail(self, s, ev, now):
        self._state(s, "resting")
        self._unsettle(s["id"])
        for i in self._of(s["id"], "permission", "question", "unknown", "failure"):
            self._gone(i, now, "turn_ended")
        error = str(ev.get("error") or "")
        self._add(now, "failure", s["project"], s["id"], T.FAILURES.get(error, "오류로 멈췄어요"), [error, now],
                  detail={"code": str(ev.get("last_assistant_message") or ev.get("error_details") or error)[:2000],
                          "background": "앱에서 그 세션을 열어 확인해 주세요."}, answer_why=WHY_KIND)

    def close(self, sid, now, why="closed"):
        s = self.sessions.get(sid)
        if not s:
            return
        self._state(s, "ended")
        self._unsettle(sid)
        s["wait_unknown"] = None
        for i in self._of(sid):
            if i["kind"] in LEFTOVER:
                self._set(i, state="closed", answer_in="app", merged_into="")
            elif i["kind"] in ("permission", "unknown"):
                self._gone(i, now, why)

    # --- 상태 읽기 --------------------------------------------------------------
    def agents(self, rows, asked_at, now, entries=None):
        """`claude agents --json`의 결과를 견준다. asked_at은 읽기 시작한 시각이다."""
        entries = entries or {}
        seen = set()
        for r in rows:
            sid = r.get("sessionId")
            if not sid:
                continue
            seen.add(sid)
            s = self.session(sid, r.get("cwd"), now)
            s["listed"], s["missing"], s["checked_at"] = True, 0, now
            if sid in entries:
                s["desktop"] = entries[sid].get("entrypoint") == "claude-desktop"
                s["host_id"] = entries[sid].get("hostSessionId") or ""
            if r.get("name") and s["name"] != r["name"]:
                s["name"] = T.mask(str(r["name"]))
                self._touch(s)
            if s["moved_at"] is None and isinstance(r.get("startedAt"), (int, float)):
                s["moved_at"] = r["startedAt"] / 1000
            self._compare(s, r.get("status"), r.get("waitingFor"), asked_at, now)
        for sid, s in self.sessions.items():
            if sid in seen or sid in self.alive or s["state"] == "ended":
                continue
            s["missing"] = s.get("missing", 0) + 1
            # 상태 목록에 나온 적이 없는 세션은 훅이 끊긴 지 10분이 지나야 닫힌 것으로 본다
            if s["missing"] >= 2 and (s.get("listed") or self._restored(s) or now - (s["moved_at"] or 0) > 600):
                self.close(sid, now)
        self.merge()
        self.source_ok("agents", now)            # 끝까지 처리했을 때만 읽은 것으로 친다

    def _restored(self, s):
        return self.started_at is not None and (s["moved_at"] or 0) < self.started_at

    def _compare(self, s, status, waiting_for, asked_at, now):
        sid = s["id"]
        if status == "waiting":
            self._state(s, "waiting")
            found = self._of(sid, "permission", "question")
            for i in found:
                i["seen_waiting"] = True
            if found or self._of(sid, "unknown"):
                s["wait_unknown"] = None
            elif s.get("wait_unknown") is None:
                s["wait_unknown"] = asked_at
            elif now - s["wait_unknown"] >= 3:
                name = T.WAITING_FOR.get(waiting_for, "")
                self._add(s["wait_unknown"], "unknown", s["project"], sid, "무엇을 묻는지는 받지 못했어요", [waiting_for, now],
                          detail={"waiting_for": name, "background": "관제탑이 꺼져 있었거나 신호를 놓쳐서 내용이 없어요."},
                          answer_why=WHY_KIND)
                s["wait_unknown"] = None
            return
        s["wait_unknown"] = None
        for i in self._of(sid, "permission", "question", "unknown"):
            # 요청 직후에는 상태가 늦게 바뀐다. 기다리는 것을 본 적이 있거나 5초가 지났을 때만 풀린 것으로 본다
            if i.get("seen_waiting") or i["kind"] == "unknown" or asked_at - i["since"] > 5:
                if i["answer_state"] == "sent" and (asked_at <= i.get("sent_at", 0) if i["kind"] == "permission" else now - i.get("sent_at", 0) <= 10):
                    continue                     # 곧 올 PostToolUse로 받았는지 확인한다
                self._gone(i, now, "status", "" if i["answer_state"] else "app")
        if status == "busy":
            if s["state"] != "working":
                self._state(s, "working")
            if s.get("busy_seen") is None:
                s["busy_seen"] = asked_at
        elif status == "idle":
            if asked_at - (s.get("heard_at") or 0) > 5:      # 새 지시 직후에는 상태가 늦게 바뀐다
                self._unsettle(sid)
            began, quiet = s.get("busy_seen"), False
            if began is not None and (s.get("heard_at") or 0) < began and s.get("desktop"):
                # 일하는 것을 본 뒤 쉬는 것까지 봤는데 훅이 하나도 없었다. 한 번 더 보고 정한다
                quiet = not s.get("quiet")
                if not quiet:
                    self.silent.add(sid)
            s["quiet"] = quiet
            if not quiet:
                s["busy_seen"] = None
            if s["state"] in ("working", "waiting", "unknown", "ended"):
                self._state(s, "resting")

    def agents_failed(self, why, now):
        self.source_fail("agents", why, now)

    def source_ok(self, name, now):
        self.source[name] = {"ok_at": now, "fail_at": None, "why": "", "fails": 0}

    def source_fail(self, name, why, now):
        old = self.source.get(name) or {"ok_at": None, "fails": 0}
        self.source[name] = {"ok_at": old["ok_at"], "fail_at": now, "why": why, "fails": old["fails"] + 1}

    def unsure(self):
        """세 번 이어서 상태를 읽지 못했나"""
        return (self.source.get("agents") or {}).get("fails", 0) >= 3

    # --- 결정 문서 ----------------------------------------------------------------
    def doc(self, path, project, parsed, now, error="", first=False):
        """결정 문서를 읽은 결과. parsed가 None이면 문서가 없거나(error 없음) 읽지 못한 것이다."""
        key = norm(path)
        if parsed is None and not error:
            self.docs.pop(key, None)
        else:
            self.docs[key] = {"path": str(path), "project": project, "error": error,
                              "assumptions": [a["title"] for a in (parsed or {}).get("assumptions", [])]}
        if parsed is None and error:
            return                               # 잠깐 읽지 못한 것으로 있던 질문을 지우지 않는다
        now_open = {}
        for q in (parsed or {}).get("questions", []):
            now_open.setdefault(q["no"], []).append(q)
        for i in list(self.items.values()):
            if i["kind"] == "decision" and i["state"] == "waiting" and norm(i["doc_path"]) == key and i["doc_no"] not in now_open:
                self._gone(i, now, "answered", "web" if i.get("answer_state") == "saved" else "app")
        for no, qs in now_open.items():
            q, k = qs[0], f"{key}#Q{no}"
            only = why = why_only(q["title"], q["raw"])
            if len(qs) > 1 or not q["answerable"]:
                why = "답을 적을 곳을 정하지 못했어요. 문서에 직접 적어 주세요"
            shown = [{"question": q["title"], "header": "", "multi": False, "options": [
                {"label": f"{o['mark']}. {o['label']}" if o["mark"] else o["label"], "description": "",
                 "recommended": o["recommended"]} for o in q["options"]]}]
            back = "\n".join(x for x in (q["background"], f"제안: {q['proposal']}" if q["proposal"] else "", *q["more"]) if x)
            old = self.items.get(k)
            fields = {"title": T.mask(q["title"]), "questions": T.mask(shown), "content": digest(q["raw"], q["title"]),
                      "detail": {"background": T.mask(back), "app_only": only}, "answer_in": "app" if why else "web", "answer_why": why}
            if old and old["state"] == "waiting":
                self._set(old, **fields)
                continue
            # 켜져 있는 동안 올라온 것은 본 때부터 센다. 세션이 적은 시각은 틀릴 수 있다. 켤 때 이미 있던 것만 적힌 시각을 쓴다
            # 날짜만 있으면 0시로 읽힌다. 오늘 만든 것이면 지금부터 센다
            made = q["made"] if first and q["made"] and q["made"] <= now - (DAY if q["day_only"] else 0) else now
            item = self._add(made, "decision", project, "", q["title"], q["raw"], key=k, doc_path=str(path), doc_no=no)
            self._set(item, **fields)
            if first and now - made > 3600:
                self._set(item, notify_skip="old")
            item["found_at"] = now
            for s in self.sessions.values():     # 이번 차례에 이 문서를 고친 세션이 올린 질문이다
                turn = s.get("edited", {}).get(key)
                if not first and turn is not None and turn == (s.get("turn_started_at") or turn):
                    item["by"], item["by_turn"] = s["id"], turn
            if not first and not item.get("by"):
                self._guess(item, now)
        self.merge()

    def _guess(self, item, now):
        """스크립트로 고친 문서는 훅으로 누가 고쳤는지 모른다. 그때 그 프로젝트에서 움직이던 세션이 하나뿐이면 그 세션으로 본다.
        합칠 때만 쓴다. 앱에서만 승인할 일을 막는 데(risky_doc)는 쓰지 않는다."""
        near = [s for s in self.sessions.values() if s["project"] == item["project"]
                and (s["state"] in ("working", "waiting") or now - (s.get("heard_at") or 0) <= 10)]
        if len(near) == 1:
            item["guess"], item["guess_turn"] = near[0]["id"], near[0].get("turn_started_at")

    # --- 합치기 -------------------------------------------------------------------
    def merge(self):
        for i in list(self.items.values()):
            if i["kind"] == "decision" and i["merged_into"]:
                host = self.items.get(i["merged_into"])
                if not host or host["state"] != "waiting" or i["state"] != "waiting":
                    self._set(i, merged_into="")
        for host in list(self.items.values()):
            if host["kind"] not in ("question", "closing", "proposal") or host["state"] != "waiting":
                continue
            turn = (self.sessions.get(host["session_id"]) or {}).get("turn_started_at")
            open_ = [d for d in self.items.values() if d["kind"] == "decision" and d["state"] == "waiting"
                     and d["merged_into"] in ("", host["key"])]
            for d in open_:                      # 편집 도구가 아닌 길로 쓴 문서는 누가 올렸는지 모른다. 질문 글이 비슷할 때만 합친다
                if not d.get("by") and d["project"] == host["project"] and d.get("found_at", 0) >= (turn or host["since"]) \
                        and any(alike(d["title"], q["question"]) for q in host["questions"]):
                    self._set(d, merged_into=host["key"])
            new = [d for d in open_ if not d.get("settled") and (host["session_id"], turn) in (      # 이미 답한 것은 세지 않는다
                (d.get("by"), d.get("by_turn")), (d.get("guess"), d.get("guess_turn")))]
            if not new:
                continue
            same = len(new) == len(host["questions"])
            for d in new:
                if same or self._names(host, d):
                    self._set(d, merged_into=host["key"])

    # --- 보여 줄 것 -----------------------------------------------------------------
    def waiting(self):
        """지금 답할 것. 순서: 급함, 종류, 오래된 것."""
        now_items = [i for i in self.items.values() if i["state"] == "waiting" and i["kind"] in NOW_KINDS and not i["merged_into"]
                     and (not i.get("settled") or self.unsure())]        # 세션 상태를 모르면 숨기지 않는다
        return sorted(now_items, key=lambda i: (not i["urgent"], NOW_KINDS[i["kind"]], i["since"], i["key"]))

    def risky_doc(self, item):
        """이 질문이 결정 문서의 앱에서만 승인할 일을 묻는 것일 수 있으면 그 이유. 누가 올렸는지 확실하지 않으면 막는다.
        세션 폴더의 문서는 app.py가 답하기 직전에 직접 읽어 따로 본다."""
        s = self.sessions.get(item["session_id"]) or {}
        risky = [d for d in self.items.values() if d["kind"] == "decision" and d["state"] == "waiting" and d["detail"].get("app_only")]
        for d in risky:
            if d["merged_into"] == item["key"]:
                return d["detail"]["app_only"]
        root, cwd = PureWindowsPath(self.root), PureWindowsPath(s.get("cwd") or self.root)
        everywhere = cwd == root or cwd in root.parents       # 여러 프로젝트를 함께 다루는 세션
        for d in risky:
            fresh = not d.get("by") and d.get("found_at", 0) >= (s.get("turn_started_at") or 0)
            if everywhere or fresh or d.get("by") == item["session_id"] or d["project"].lower() == item["project"].lower() \
                    or self._names(item, d):
                return WHY_DOC
        return ""

    @staticmethod
    def _names(host, d):
        """질문이 결정의 번호나 제목을 말하나"""
        words = " ".join([host["title"], host["detail"].get("last", ""), host["detail"].get("background", "")] +
                         [q["question"] + " " + q["header"] for q in host["questions"]])
        return bool(re.search(rf"\bQ{d['doc_no']}(?!\d)", words)) or d["title"] in words

    def in_doc(self, item):
        return any(d["merged_into"] == item["key"] for d in self.items.values())

    def closed(self):
        return sorted((i for i in self.items.values() if i["state"] == "closed"), key=lambda i: i["since"])

    def later(self, now):
        """나중에 볼 것 가운데 닫힌 세션의 질문이 아닌 것: 종류마다 (프로젝트, 글, 원문) 목록"""
        def of(kind, limit):
            rows = [i for i in self.items.values() if i["kind"] == kind and i["state"] == "waiting" and now - i["since"] < limit]
            return [(i["project"], i["title"], "") for i in sorted(rows, key=lambda i: -i["since"])]
        docs, left = sorted(self.docs.values(), key=lambda d: d["project"]), {}
        for d in docs:                           # 본 폴더와 worktree의 문서를 한 프로젝트로 센다
            if d["assumptions"]:
                left[d["project"]] = left.get(d["project"], 0) + len(d["assumptions"])
        out = [("assumption", "가정 검토", [(p, n, "") for p, n in left.items()]),
               ("done", "완료 보고", of("done", DAY)),
               ("unreadable", "읽지 못한 결정 문서", [(d["project"], d["error"], d["path"]) for d in docs if d["error"]])]
        return [x for x in out if x[2]]

    def working(self, outer=None):
        """세션마다 (세션, 하위 실행들, 움직인 때)(W51). outer는 {안쪽 세션: 그것을 띄운 세션}이다.
        세션이 띄운 Claude 실행은 그 세션 아래에 넣는다(W49). 띄운 세션이 쉬고 있어도 하위 실행이 돌면 보인다."""
        by = {}
        for s in self.sessions.values():
            if s["state"] != "working" or not s["project"]:
                continue
            main = self.sessions.get((outer or {}).get(s["id"], ""))
            main = main if main and main is not s and main["state"] != "ended" and main["project"] else None
            kids = by.setdefault((main or s)["id"], (main or s, []))[1]
            if main:
                kids.append(s)
        when = lambda s: s["moved_at"] or 0
        rows = [(s, sorted(kids, key=lambda k: -when(k)), max(map(when, [s, *kids]))) for s, kids in by.values()]
        return sorted(rows, key=lambda r: -r[2])

    # --- 알림 ---------------------------------------------------------------------
    def due(self, now):
        """지금 알려야 하는 항목. 부르는 쪽이 보낸 뒤 notified()를 부른다."""
        return [i for i in self.waiting() if not i["notified_at"] and not i["notify_skip"]
                and now - max(i["since"], i.get("found_at", 0)) >= NOTIFY_AFTER]

    def notified(self, items, now):
        for i in items:
            self._set(i, notified_at=now)

    def not_notified(self, items):
        """세 번 보내지 못했다. 그만둔다."""
        for i in items:
            self._set(i, notify_skip="failed")

    # --- 정리 ---------------------------------------------------------------------
    def sweep(self, now):
        """7일 지난 남은 질문을 지우고, 30일 지난 것을 버린다. 버린 항목과 세션의 이름을 돌려준다."""
        for i in list(self.items.values()):
            if i["state"] == "closed" and now - i["since"] > 7 * DAY:
                self._gone(i, now, "expired")
            if i["state"] == "waiting" and ((i["kind"] == "done" and now - i["since"] > DAY)
                                            or (i["kind"] == "proposal" and now - i["since"] > 7 * DAY)):
                self._gone(i, now, "expired")
        items = [k for k, i in self.items.items() if i["state"] == "gone"
                 and now - (i["since"] if i["gone_why"] == "expired" else i["gone_at"] or 0) > 30 * DAY]
        for k in items:
            del self.items[k]
        used = {i["session_id"] for i in self.items.values()}
        sessions = [k for k, s in self.sessions.items() if s["state"] == "ended" and k not in used
                    and now - (s["moved_at"] or 0) > 30 * DAY]
        for k in sessions:
            del self.sessions[k]
        return items, sessions


def alike(title, question):
    """같은 것을 묻는 글인가. 제목의 낱말이 질문에 거의 다 있는지 본다. 어미가 달라도 되게 앞 두 글자만 견준다."""
    a, b = ({w[:2].lower() for w in re.findall(r"[가-힣A-Za-z0-9]{2,}", x)} for x in (title, question))
    return len(a & b) >= 3 and len(a & b) >= 0.7 * len(a)


def why_only(*texts):
    what = T.app_only(*texts)
    return f"{what}은 앱에서만 답할 수 있어요" if what else ""


def ask_only(asked):
    """선택 질문 창에 앱에서만 승인할 일이 있으면 그 이유. 질문, 머리말, 선택지와 설명을 모두 본다."""
    return why_only(*(x for q in asked for x in (q.get("question"), q.get("header"), *(
        y for o in q.get("options") or [] if isinstance(o, dict) for y in (o.get("label"), o.get("description"), o.get("preview"))))))


def find_answers(data, response):
    """끝난 질문의 답. 입력과 결과 가운데 있는 쪽을 쓴다."""
    for x in (response, data):
        if isinstance(x, dict) and isinstance(x.get("answers"), dict):
            return x["answers"]
    return {}
