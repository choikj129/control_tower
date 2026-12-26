"""규칙, 저장, 살피기, 알림을 이어 돌린다. 화면과 훅의 요청은 server.py가 받아 여기를 부른다."""
import json
import logging
import queue
import secrets
import sqlite3
import threading
import time
from pathlib import Path

from . import answer, notify, recent, watch
from .rules import DAY, KIND_NAME, REST, WHY_DOC, WHY_KIND, WHY_LONG, WHY_RESTART, WHY_UNREAD, Board, digest, why_only
from .store import Store
from .text import clean

BASE = Path(__file__).resolve().parent.parent
PORT = 8780
HOLD = 55 * 60                                   # 훅의 제한 시간(60분)보다 먼저 끝낸다
CONFIRM = 10
WAKE = 4 * 3600 - 5 * 60                         # 쉬는 세션을 깨우는 훅의 제한 시간(4시간)보다 먼저 끝낸다
SETTLE = 5                                       # 차례가 끝난 신호와 깨우는 훅은 어느 쪽이 먼저 올지 모른다
log = logging.getLogger("tower")


class App:
    def __init__(self, data=BASE / "data", port=PORT, config=None, root="C:\\project", read_agents=watch.agents,
                 read_entries=watch.entries, docs=None, clock=time.time, transcripts=None):
        self.data, self.port, self.clock = Path(data), port, clock
        self.store = Store(self.data)
        self.config = load_config() if config is None else config
        self.tokens = load_tokens(self.data)
        self.board = Board(root)
        self.lock = threading.RLock()
        self.inbox = queue.Queue()
        self.read_agents, self.read_entries = read_agents, read_entries
        self.docs = docs or watch.Docs(root)
        self.stop, self.poke = threading.Event(), threading.Event()
        self.entry_map = {}
        self.transcripts, self.old_jobs = transcripts, {}
        self.held = {}                           # 항목 -> 답을 기다리는 훅의 연결
        self.wakes = {}                          # 세션 -> 아직 항목을 찾지 못한, 깨우려고 기다리는 연결
        self.docs_read = False
        self.notify_try = {"at": 0, "times": 0}
        self.notify_failed = self.save_failed = False
        self.threads = []
        sessions, items = self.store.load()
        self.board.restore(sessions, items, clock())
        self._save()

    # --- 켜고 끄기 -----------------------------------------------------------------
    def start(self):
        for f in (self._signals, self._agents, self._docs, self._phone):
            t = threading.Thread(target=f, name=f.__name__, daemon=True)
            t.start()
            self.threads.append(t)
        threading.Thread(target=self._past, name="_past", daemon=True).start()

    def _save(self):
        """저장하지 못해도 화면과 훅은 이어 간다. 못 적은 것은 다음에 다시 적는다."""
        try:
            self.store.save(self.board)
            self.save_failed = False
        except Exception as e:
            self.save_failed = True
            log.warning("저장하지 못함: %s", type(e).__name__)

    def close(self):
        self.stop.set()
        with self.lock:
            waiting = [*self.held.values(), *self.wakes.values()]
            for w in self.wakes.values():
                w.free()
            for key in list(self.held):
                self._let_go(key, WHY_RESTART)
        for w in waiting:                        # 빈 응답이 나갈 때까지 잠깐 기다린다
            w.closed.wait(1)
        self.poke.set()
        self.inbox.put(None)
        for t in self.threads:
            t.join(6)
        with self.lock:
            self._save()
        self.store.close()

    # --- 훅 -----------------------------------------------------------------------
    def put(self, raw, hold=None):
        self.inbox.put((raw, self.clock(), hold))

    def ask(self, raw):
        """답을 기다리는 훅. 붙잡을 것이면 Hold를, 아니면 None을 준다. 확실하지 않으면 붙잡지 않는다."""
        try:
            ev = json.loads(raw)
            json.dumps(ev["tool_input"], ensure_ascii=False).encode("utf-8")   # 되돌려 줄 수 없는 글이면 붙잡지 않는다
            if self.stop.is_set() or not answer.can_hold(ev) \
                    or self.read_entries().get(ev["session_id"], {}).get("entrypoint") != "claude-desktop":
                return None
            hold = answer.Hold(ev, time.monotonic() + HOLD)
        except Exception as e:
            log.warning("붙잡지 않은 질문: %s", type(e).__name__)
            return None
        self.put(None, hold)                     # 앞서 온 신호를 모두 처리한 다음에 붙잡는다
        return hold

    def wait(self, raw):
        """차례를 끝낸 세션을 깨우려고 기다리는 훅. 남긴 질문이 없으면 몇 초 안에 빈 응답으로 놓아준다."""
        try:
            ev = json.loads(raw)
            sid = ev["session_id"]
            if self.stop.is_set() or ev.get("hook_event_name") != "Stop" or not isinstance(sid, str) \
                    or self.read_entries().get(sid, {}).get("entrypoint") != "claude-desktop":
                return None
        except Exception as e:
            log.warning("붙잡지 않은 깨우기: %s", type(e).__name__)
            return None
        now = time.monotonic()
        wake = answer.Wake(sid, now, now + WAKE)
        with self.lock:
            if self.stop.is_set():
                return None
            if old := self.wakes.pop(sid, None):
                old.free()
            self.wakes[sid] = wake
            self._settle()
            self._save()
        return wake

    def _signals(self):
        while True:
            got = self.inbox.get()
            if got is None:
                return
            self.signal(*got)

    def signal(self, raw, at, hold=None):
        try:
            ev = hold.ev if hold else clean(json.loads(raw) if isinstance(raw, (bytes, str)) else raw)
            with self.lock:
                if hold and hold.done.is_set():
                    return
                read = self.board.handle(ev, at)
                if hold:
                    self._attach(hold, at)
                self._settle()
                self._save()
            if not hold:                         # 같은 질문이 `/hook`으로도 와서 두 번 세지 않는다
                try:
                    self.store.event(at, str(ev.get("session_id")), str(ev.get("hook_event_name")), str(ev.get("tool_name") or ""))
                except sqlite3.Error as e:       # 신호는 처리했다. 센 기록만 하나 빠진다
                    log.warning("기록하지 못한 사건: %s", type(e).__name__)
        except Exception as e:                   # 신호 하나가 잘못돼도 나머지는 이어 간다. 내용은 남기지 않는다
            if hold:
                with self.lock:
                    self.held.pop(hold.key, None)
                    hold.free()
            self.board.bad_signals += 1
            log.warning("처리하지 못한 신호: %s", type(e).__name__)
            return
        if ev.get("hook_event_name") == "PermissionRequest":
            self.poke.set()
        for path in read:
            self.docs.forget(path)
        if read:
            try:
                self.look_docs()
            except Exception as e:               # 5초마다 다시 읽는다
                log.warning("결정 문서 읽기 오류: %s", type(e).__name__)

    # --- 살피기 ---------------------------------------------------------------------
    def _agents(self):
        while not self.stop.is_set():
            self.look_agents()
            with self.lock:
                hot = any(i["state"] == "waiting" and i["kind"] in ("permission", "question", "unknown")
                          for i in self.board.items.values()) or \
                    any(s.get("wait_unknown") or s["state"] == "waiting" for s in self.board.sessions.values())
            self.poke.wait(3 if hot else 30)
            self.poke.clear()

    def look_agents(self):
        asked = self.clock()
        try:
            rows = clean(self.read_agents())
            found = clean(self.read_entries())
        except watch.ReadFailed as e:
            with self.lock:
                self.board.agents_failed(str(e), self.clock())
                self._save()
            return
        except Exception as e:
            return self._agents_broken(e)
        with self.lock:
            try:
                self.entry_map = found
                self.board.alive = {w.sid for w in self.held.values() if not isinstance(w, answer.Wake)}
                self.board.agents(rows, asked, self.clock(), found)
                for s in self.board.sessions.values():
                    if s["state"] == "working":
                        s["moved_at"] = max(s["moved_at"] or 0, watch.moved(s["transcript_path"]))
                self._settle()
            except Exception as e:
                return self._agents_broken(e)
            self._save()

    def _agents_broken(self, e):
        log.warning("상태 읽기 오류: %s", type(e).__name__)
        with self.lock:
            self.board.agents_failed("상태를 읽다가 오류가 났어요", self.clock())

    def _docs(self):
        swept = 0
        while not self.stop.is_set():
            try:
                self.look_docs()
                if self.clock() - swept > DAY:
                    swept = self.clock()
                    self.sweep()
            except Exception as e:
                log.warning("결정 문서 읽기 오류: %s", type(e).__name__)
            self.stop.wait(5)

    def _past(self):
        """켤 때 한 번, 꺼져 있던 동안의 최근 작업을 채운다. 못 읽어도 나머지는 그대로다."""
        if not self.transcripts:
            return
        try:
            self.old_jobs = clean(recent.past(self.transcripts, self.clock()))
        except Exception as e:
            log.warning("대화 기록 읽기 오류: %s", type(e).__name__)

    def look_docs(self):
        with self.lock:
            for path, project, parsed, error in self.docs.changed():
                self.board.doc(path, project, parsed, self.clock(), error, first=not self.docs_read)
            self.docs_read = True
            self._settle()
            self._save()

    def sweep(self):
        with self.lock:
            now = self.clock()
            items, sessions = self.board.sweep(now)
            self._save()
            self.store.drop(items, sessions, now - 30 * DAY)

    # --- 알림 -----------------------------------------------------------------------
    def _phone(self):
        while not self.stop.wait(10):
            try:
                self.tell_phone()
            except Exception as e:
                log.warning("알림 오류: %s", type(e).__name__)

    def tell_phone(self):
        now = self.clock()
        if self.notify_try["times"] and now - self.notify_try["at"] < 60:
            return
        with self.lock:
            due = self.board.due(now)
            self._save()
        if not due:
            self.notify_try = {"at": 0, "times": 0}
            return
        try:
            notify.send(self.config, notify.count(due))
        except notify.NotSent as e:
            self.notify_try = {"at": now, "times": self.notify_try["times"] + 1}
            log.warning("알림을 보내지 못함: %s", e)
            if self.notify_try["times"] < 3:
                return
            self.notify_failed = True
            with self.lock:
                for i in due:
                    self.board._set(i, notify_skip="failed")
                self._save()
        else:
            self.notify_failed = False
            with self.lock:
                self.board.notified(due, now)
                self._save()
        self.notify_try = {"at": 0, "times": 0}

    # --- 화면에 줄 것 -----------------------------------------------------------------
    def view(self):
        with self.lock:
            b, now = self.board, self.clock()
            waiting, closed = [self._item(i) for i in b.waiting()], [self._item(i) for i in b.closed()]
            works = [{"key": "work:" + s["project"], "project": s["project"], "session": s["name"], "said": s["last_prompt"],
                      "doing": s["step"], "moved": s["moved_at"], "others": more} for s, more in b.working()]
            later = [{"key": "later:" + k, "kind": k, "name": name, "n": sum(m[1] for m in rows) if k == "assumption" else len(rows),
                      "msgs": [{"project": p, "text": f"검토할 가정이 {t}건 있어요" if k == "assumption" else t, "code": c}
                               for p, t, c in rows[:30]],
                      "count": [[p, t] for p, t, _ in rows] if k == "assumption" else None} for k, name, rows in b.later(now)]
            rooms = recent.rooms(b.sessions, self.old_jobs, now)
            routines = recent.routines(b.sessions, self.old_jobs, now)
            names = {x["project"] for x in waiting + closed + works + rooms + routines} | {m["project"] for g in later for m in g["msgs"]}
            source = b.source.get("agents") or {}
            return {"now": now, "items": waiting, "closed": closed, "works": works, "later": later, "recent": rooms, "routines": routines, "unsure": b.unsure(),
                    "ready": source.get("ok_at") is not None or b.unsure(),
                    "sure": not (b.unsure() or b.silent or b.no_summary >= 20 or b.bad_signals), "alerts": self._alerts(now),
                    "logos": {p: self.store.logo_of(p) for p in sorted(names)},
                    "gone": {i["key"]: i["answer_state"] for i in b.items.values()   # 열려 있는 대화방이 끝난 모습을 보이게
                             if i["state"] == "gone" and i["answer_state"] and now - (i["gone_at"] or 0) < 600}}

    def _item(self, i):
        s = self.board.sessions.get(i["session_id"]) or {}
        host = s.get("host_id") or ""
        where, why = i["answer_in"], i["answer_why"]
        if i["kind"] in REST and i["state"] == "waiting" and where != "web":   # 깨울 수 없으면 붙여 넣을 답을 복사해 준다
            only = rest_only(i) or self.board.risky_doc(i) or (why if why not in ("", WHY_KIND, WHY_LONG) else "")
            where, why = ("app", only) if only else ("copy", "")
        notes = []
        if self.board.in_doc(i):
            notes.append("결정 문서에도 있어요")
        if i["kind"] == "unknown":
            what = i["detail"].get("waiting_for")
            notes.append("답을 기다리고 있어요." + (f" 앱에는 {what}으로 나와요." if what else "") + " 세션을 열어 확인해 주세요")
        return {"key": i["key"], "kind": i["kind"], "name": KIND_NAME.get(i["kind"], ""), "project": i["project"],
                "session": s.get("name", ""), "cwd": s.get("cwd", ""), "title": i["title"], "code": i["detail"].get("code", ""),
                "background": i["detail"].get("background", ""), "notes": notes, "since": i["since"], "urgent": bool(i["urgent"]),
                "questions": i["questions"] or [{"question": i["title"], "header": "", "multi": False, "options": []}],
                "answer_in": where, "why": why, "answer_state": i["answer_state"], "state": i["state"],
                "gone_at": i["gone_at"], "doc_path": i["doc_path"], "doc_no": i["doc_no"], "hash": view_hash(i),
                "link": recent.link(host)}

    def _alerts(self, now):
        b, out = self.board, []
        source = b.source.get("agents") or {}
        if b.unsure():
            ok = source.get("ok_at")
            when = f"마지막으로 확인한 때는 {ago(now - ok)} 전이에요. " if ok else "아직 한 번도 확인하지 못했어요. "
            out.append(["세션 상태를 확인하지 못하고 있어요.", when + "이미 답한 일이 남아 있을 수 있어요. 이유: " + source.get("why", "")])
        if b.silent:
            out.append(["앱에서 신호가 오지 않아요.", "설정에 훅이 있는지 확인해 주세요. 빠진 일이 있을 수 있어요."])
        if b.no_summary >= 20:
            out.append(["남긴 질문을 알아내지 못하고 있어요.", "세션이 끝내면서 남긴 질문은 앱에서 확인해 주세요."])
        if b.bad_signals:
            out.append([f"처리하지 못한 신호 {b.bad_signals}건.", "빠진 일이 있을 수 있어요."])
        if self.save_failed:
            out.append(["기록을 저장하지 못하고 있어요.", "관제탑을 다시 켜면 목록이 예전으로 돌아갈 수 있어요. 디스크를 확인해 주세요."])
        if self.notify_failed:
            out.append(["휴대폰 알림을 보내지 못했어요.", "이 화면에서 확인해 주세요."])
        return out

    def set_urgent(self, key, on):
        with self.lock:
            i = self.board.items.get(key)
            if not i or i["state"] != "waiting":
                return False
            self.board._set(i, urgent=int(bool(on)))
            self._save()
            return True

    # --- 웹에서 답하기 ------------------------------------------------------------------
    def answer(self, data):
        """화면이 보낸 답. 누른 순간의 항목을 다시 확인하고 한 번만 처리한다."""
        self.look_docs()                         # 방금 문서에 올라온 결정까지 보고 정한다
        with self.lock:
            i = self.board.items.get(str(data.get("key")))
            if i and i["state"] == "closed":
                return {"state": "app", "why": "세션이 닫혔어요. 앱에서 세션을 열어 답해 주세요"}
            if not i or i["state"] != "waiting" or i["answer_state"]:
                return {"state": "already", "why": "앱에서 이미 답했어요"}
            if i["answer_in"] != "web" or i["merged_into"]:
                return {"state": "app", "why": i["answer_why"] or "앱에서 답해 주세요"}
            if data.get("hash") != view_hash(i):
                return {"state": "changed", "why": "질문이 바뀌었어요. 다시 읽고 답해 주세요"}
            given = answer.read_picks(i["questions"], data.get("answers"))
            if answer.forbidden(given):
                return {"state": "app_only", "why": "이 내용은 앱에서 답해 주세요. 보내지 않았어요"}
            if i["kind"] == "decision":
                return self._save_doc(i, given[0])
            hold = self.held.get(i["key"])
            if hold and (why := (rest_only(i) if i["kind"] in REST else "") or self._risk(i)):
                self._let_go(i["key"], why)
                self._save()
                return {"state": "app", "why": why}
            return self._send(i, hold, given) if hold else {"state": "app", "why": "앱에서 답해 주세요"}

    def _attach(self, hold, now):
        """질문 항목에 기다리는 연결을 잇는다. 한 세션에서 하나만 붙잡는다."""
        i = self.board.ask_item(self.board.sessions[hold.sid], hold.ev["tool_input"], now)
        for key in [k for k, w in self.held.items() if w.sid == hold.sid]:
            self._let_go(key, WHY_KIND)
        if why := self._risk(i):
            self.board._set(i, answer_in="app", answer_why=why)
            return hold.free()
        hold.key = i["key"]
        self.held[hold.key] = hold
        self.board._set(i, answer_in="web", answer_why="", answer_state="")

    def _risk(self, item):
        """결정 문서에만 적힌 위험한 일을 묻는 것일 수 있나. 세션 폴더와 그 위 폴더, 그 저장소의 모든 worktree,
        같은 프로젝트의 세션들이 고친 문서를 지금 읽어 본다. 확실하지 않으면 막는다."""
        if why := self.board.risky_doc(item):
            return why
        s = self.board.sessions.get(item["session_id"]) or {}
        folders = [Path(c) for c in {s.get("cwd"), s.get("now_cwd")} if c]
        if not folders:
            return WHY_KIND
        root = Path(self.board.root)
        try:
            near = {p for f in folders for p in (f, *f.parents)} | {root / item["project"]}
            if any(f == root or f in root.parents for f in folders):
                near |= {p for p in root.iterdir() if p.is_dir()}       # 여러 프로젝트를 함께 다루는 세션
            paths = {t / "docs" / "decision.md" for p in near for t in watch.trees(p)}
        except (OSError, ValueError):
            return WHY_UNREAD
        for other in self.board.sessions.values():
            if other is s or other.get("project") == item["project"]:
                paths |= {Path(p) for p in other.get("edited", {})}
        for path in paths:
            if not path.is_file():
                continue
            parsed, error = watch.Docs.read(path)
            if error:
                return f"{WHY_UNREAD} ({path})"
            if any(why_only(q["title"], q["raw"]) for q in parsed["questions"]):
                return f"{WHY_DOC} ({path})"     # worktree의 문서는 목록에 없어서 어디인지 알린다
        return ""

    def _let_go(self, key, why=""):
        """빈 응답으로 연결을 끝낸다. 질문이 아직 남아 있으면 앱에서만 답하게 한다."""
        self.held.pop(key).free()
        i = self.board.items.get(key)
        if i and i["state"] == "waiting":
            self.board._set(i, answer_in="app", answer_why=why or WHY_KIND)

    def _settle(self):
        """풀린 질문의 연결을 끝낸다. 결정 문서의 앱에서만 승인할 일을 묻는 것일 수 있으면 놓는다."""
        for sid, wake in list(self.wakes.items()):
            i = next((x for x in self.board.items.values() if x["session_id"] == sid and x["kind"] in REST
                      and x["state"] == "waiting" and not x["answer_state"]), None)
            if wake.done.is_set() or (not i and time.monotonic() - wake.born > SETTLE):
                self.wakes.pop(sid).free()
            elif i:
                del self.wakes[sid]
                if why := rest_only(i) or self._risk(i):
                    self.board._set(i, answer_in="app", answer_why=why)
                    wake.free()
                    continue
                if old := self.held.pop(i["key"], None):
                    old.free()
                wake.key = i["key"]
                self.held[wake.key] = wake
                self.board._set(i, answer_in="web", answer_why="")
        for key in list(self.held):
            i = self.board.items.get(key)
            if not i or i["state"] != "waiting":
                self._let_go(key)
            elif why := self.board.risky_doc(i):
                self._let_go(key, why)

    def too_long(self, hold):
        with self.lock:
            if self.held.get(hold.key) is hold:
                self._let_go(hold.key, WHY_LONG)
                self._save()
            hold.free()

    def cut(self, hold):
        """훅의 연결이 끊겼다. 이미 답을 넘겼으면 전하지 못한 것으로 본다."""
        with self.lock:
            if self.held.get(hold.key) is hold:
                self._let_go(hold.key)
            elif hold.body:
                self._failed(hold.key, hold)
            hold.free()
            if not self.stop.is_set():
                self._save()

    def _send(self, item, hold, given):
        body, said = hold.reply(item, given)
        del self.held[item["key"]]
        self.board._set(item, answer_state="sent", sent_digest=digest(said), sent_at=self.clock(), sent_by=hold)
        self._save()
        hold.free(body)
        t = threading.Timer(CONFIRM, self._late, (item["key"], hold))
        t.daemon = True
        t.start()
        return {"state": "sent"}

    def _late(self, key, hold):
        with self.lock:
            if not self.stop.is_set():
                self._failed(key, hold)
                self._save()

    def _failed(self, key, hold):
        i = self.board.items.get(key)
        if i and i["answer_state"] == "sent" and i.get("sent_by") is hold:
            self.board._set(i, answer_state="failed")

    def _save_doc(self, item, given):
        try:
            answer.save_to_doc(item["doc_path"], item["doc_no"], item["content"], given)
        except answer.NotSaved as e:
            self.docs.forget(item["doc_path"])
            return {"state": "save_failed", "why": f"문서에 저장하지 못했어요. {e}"}
        self.board._set(item, answer_state="saved")
        self.docs.forget(item["doc_path"])
        self.look_docs()
        return {"state": "saved"}


def rest_only(item):
    """차례를 끝내면서 물은 것에 앱에서만 승인할 일이 있으면 그 이유. 함께 남긴 요약까지 본다."""
    return why_only(item["detail"].get("background", ""), *(x for q in item["questions"] or [] for x in (
        q["question"], *(o["label"] for o in q["options"]))))


def view_hash(item):
    """화면에 보인 질문의 글로 만든 값. 답하기 직전에 바뀌었는지 견준다."""
    return digest(item["title"], item["questions"], item["detail"].get("background", ""), item.get("content"))


def ago(seconds):
    m = max(0, int(seconds // 60))
    return "1분" if m < 1 else f"{m}분" if m < 60 else f"{m // 60}시간" if m < 1440 else f"{m // 1440}일"


def load_config(path=BASE / "config.local.json"):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def load_tokens(data):
    """화면용과 훅용 접속 토큰. 처음 한 번 만들고 이 PC에만 둔다."""
    path = Path(data) / "tokens.json"
    try:
        t = json.loads(path.read_text(encoding="utf-8"))
        if len(t["page"]) >= 32 and len(t["hook"]) >= 32:
            return t
    except (OSError, ValueError, KeyError, TypeError):
        pass
    t = {"page": secrets.token_urlsafe(32), "hook": secrets.token_urlsafe(32)}
    path.write_text(json.dumps(t), encoding="utf-8")
    return t
