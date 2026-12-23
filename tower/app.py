"""규칙, 저장, 살피기, 알림을 이어 돌린다. 화면과 훅의 요청은 server.py가 받아 여기를 부른다."""
import json
import logging
import queue
import secrets
import threading
import time
from pathlib import Path

from . import answer, notify, watch
from .rules import DAY, KIND_NAME, Board, digest
from .store import Store

BASE = Path(__file__).resolve().parent.parent
PORT = 8780
log = logging.getLogger("tower")


class App:
    def __init__(self, data=BASE / "data", port=PORT, config=None, root="C:\\project", read_agents=watch.agents,
                 read_entries=watch.entries, docs=None, clock=time.time):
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
        self.docs_read = False
        self.notify_try = {"at": 0, "times": 0}
        self.notify_failed = False
        self.threads = []
        sessions, items = self.store.load()
        self.board.restore(sessions, items, clock())
        self.store.save(self.board)

    # --- 켜고 끄기 -----------------------------------------------------------------
    def start(self):
        for f in (self._signals, self._agents, self._docs, self._phone):
            t = threading.Thread(target=f, name=f.__name__, daemon=True)
            t.start()
            self.threads.append(t)

    def close(self):
        self.stop.set()
        self.poke.set()
        self.inbox.put(None)
        for t in self.threads:
            t.join(6)
        with self.lock:
            self.store.save(self.board)
        self.store.close()

    # --- 훅 -----------------------------------------------------------------------
    def put(self, raw):
        self.inbox.put((raw, self.clock()))

    def _signals(self):
        while True:
            got = self.inbox.get()
            if got is None:
                return
            self.signal(*got)

    def signal(self, raw, at):
        try:
            ev = json.loads(raw) if isinstance(raw, (bytes, str)) else raw
            with self.lock:
                read = self.board.handle(ev, at)
                self.store.save(self.board)
            self.store.event(at, str(ev.get("session_id")), str(ev.get("hook_event_name")), str(ev.get("tool_name") or ""))
        except Exception as e:                   # 신호 하나가 잘못돼도 나머지는 이어 간다. 내용은 남기지 않는다
            self.board.bad_signals += 1
            log.warning("처리하지 못한 신호: %s", type(e).__name__)
            return
        if ev.get("hook_event_name") == "PermissionRequest":
            self.poke.set()
        for path in read:
            self.docs.forget(path)
        if read:
            self.look_docs()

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
            rows = self.read_agents()
            found = self.read_entries()
        except watch.ReadFailed as e:
            with self.lock:
                self.board.agents_failed(str(e), self.clock())
                self.store.save(self.board)
            return
        except Exception as e:
            log.warning("상태 읽기 오류: %s", type(e).__name__)
            with self.lock:
                self.board.agents_failed("상태를 읽다가 오류가 났어요", self.clock())
            return
        with self.lock:
            self.entry_map = found
            self.board.agents(rows, asked, self.clock(), found)
            for s in self.board.sessions.values():
                if s["state"] == "working":
                    s["moved_at"] = max(s["moved_at"] or 0, watch.moved(s["transcript_path"]))
            self.store.save(self.board)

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

    def look_docs(self):
        with self.lock:
            for path, project, parsed, error in self.docs.changed():
                self.board.doc(path, project, parsed, self.clock(), error, first=not self.docs_read)
            self.docs_read = True
            self.store.save(self.board)

    def sweep(self):
        with self.lock:
            now = self.clock()
            items, sessions = self.board.sweep(now)
            self.store.save(self.board)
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
            self.store.save(self.board)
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
                self.store.save(self.board)
        else:
            self.notify_failed = False
            with self.lock:
                self.board.notified(due, now)
                self.store.save(self.board)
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
            names = {x["project"] for x in waiting + closed + works} | {m["project"] for g in later for m in g["msgs"]}
            source = b.source.get("agents") or {}
            return {"now": now, "items": waiting, "closed": closed, "works": works, "later": later, "unsure": b.unsure(),
                    "ready": source.get("ok_at") is not None or b.unsure(), "alerts": self._alerts(now),
                    "logos": {p: self.store.logo_of(p) for p in sorted(names)},
                    "gone": {i["key"]: i["answer_state"] for i in b.items.values()   # 열려 있는 대화방이 끝난 모습을 보이게
                             if i["state"] == "gone" and i["answer_state"] and now - (i["gone_at"] or 0) < 600}}

    def _item(self, i):
        s = self.board.sessions.get(i["session_id"]) or {}
        host = s.get("host_id") or ""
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
                "answer_in": i["answer_in"], "why": i["answer_why"], "answer_state": i["answer_state"], "state": i["state"],
                "gone_at": i["gone_at"], "doc_path": i["doc_path"], "doc_no": i["doc_no"], "hash": view_hash(i),
                "link": f"claude://claude.ai/epitaxy/{host}" if host.startswith("local_") else ""}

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
        if self.notify_failed:
            out.append(["휴대폰 알림을 보내지 못했어요.", "이 화면에서 확인해 주세요."])
        return out

    def set_urgent(self, key, on):
        with self.lock:
            i = self.board.items.get(key)
            if not i or i["state"] != "waiting":
                return False
            self.board._set(i, urgent=int(bool(on)))
            self.store.save(self.board)
            return True

    # --- 웹에서 답하기 ------------------------------------------------------------------
    def answer(self, data):
        """화면이 보낸 답. 누른 순간의 항목을 다시 확인하고 한 번만 처리한다."""
        with self.lock:
            i = self.board.items.get(str(data.get("key")))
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
            return {"state": "app", "why": "앱에서 답해 주세요"}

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
