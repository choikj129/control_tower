"""연결 실험용 서버. 127.0.0.1에만 연다. 받은 훅과 시각을 남기고, 미리 정한 답을 돌려준다.

훅이 부르는 주소
  POST /hook/permission  권한 요청(PermissionRequest)에 답한다
  POST /hook/question    선택 질문(PermissionRequest 또는 PreToolUse)에 답한다
  POST /observe          기록만 하고 바로 빈 응답을 준다
  POST /wait             쉬는 세션 깨우기: waiter.py가 답을 기다린다
실험하는 쪽이 부르는 주소
  POST /control/plan     {"permission": [...], "question": [...], "wake": [...]} 답할 순서를 정한다
  GET  /control/state    남은 계획과 기다리는 연결을 본다
  POST /control/stop     서버를 끈다

계획의 한 칸
  permission: {"do": "allow" | "deny" | "hold", "delay": 초}
  question:   {"pick": [번호...], "delay": 초} | {"text": "직접 쓴 답", "delay": 초} | {"do": "hold"}
              {"answers": [[번호...] | "직접 쓴 답", ...], "delay": 초}  질문마다 다르게 답한다
              {"do": "release"}  앱에서 답하면 빈 응답으로 연결을 끝낸다
              {"do": "freeze", "delay": 초}  그동안 서버 전체가 응답하지 않는다(멈춘 척)
              {"do": "die"}  5초 뒤 서버가 갑자기 꺼진다
  wake:       {"text": "답", "delay": 초}
계획이 비어 있으면 판단하지 않고 앱의 원래 흐름에 맡긴다. hold는 답하지 않고 끊길 때까지 기다린다.
"""
import json
import os
import select
import shutil
import socket
import subprocess
import threading
import time
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

PORT = 8791
HERE = Path(__file__).resolve().parent
LOG = HERE / "logs" / "events.jsonl"
SAFE_COMMANDS = {"python --version"}  # 서버가 허락할 수 있는 명령은 이것뿐이다
LOCK = threading.RLock()
PLAN = {"permission": [], "question": [], "wake": []}
WAITERS = {}      # session_id -> [지금 기다리는 waiter의 번호, 답할 칸]
CANCEL_AT = {}    # session_id -> 새 지시나 세션 끝이 온 시각
PENDING = {}      # 요청 번호 -> 설명
SESSIONS = {}     # session_id -> 마지막으로 훅이 온 시각
COUNTER = [0]
ANSWERED_AT = {}  # session_id -> 앱이 질문의 답을 받은 시각
FROZEN = [0.0]    # 이 시각까지 아무 요청에도 답하지 않는다


def log(kind, **kw):
    row = {"at": datetime.now().isoformat(timespec="milliseconds"), "kind": kind, **kw}
    with LOCK, LOG.open("a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")


def take(name):
    with LOCK:
        return PLAN[name].pop(0) if PLAN[name] else None


def client_gone(conn):
    try:
        r, _, _ = select.select([conn], [], [], 0)
        return bool(r) and conn.recv(1, socket.MSG_PEEK) == b""
    except OSError:
        return True


def permission_answer(ev, step):
    if step["do"] == "allow":
        ti = ev.get("tool_input") or {}
        if ev.get("tool_name") not in ("Bash", "PowerShell") or str(ti.get("command", "")).strip() not in SAFE_COMMANDS:
            return None, "시험 명령이 아니어서 앱에 맡김"
        decision = {"behavior": "allow"}
    else:
        decision = {"behavior": "deny", "message": "사용자가 관제탑 웹에서 거부함(연결 실험)"}
    return {"hookSpecificOutput": {"hookEventName": "PermissionRequest", "decision": decision}}, step["do"]


def question_answer(ev, step):
    ti = ev.get("tool_input") or {}
    answers = {}
    for k, q in enumerate(ti.get("questions") or []):
        labels = [o["label"] for o in q.get("options") or []]
        if "answers" in step:
            one = step["answers"][k] if k < len(step["answers"]) else [1]
            answers[q["question"]] = one if isinstance(one, str) else ", ".join(labels[i - 1] for i in one if i <= len(labels))
        elif "text" in step:
            answers[q["question"]] = step["text"]
        else:
            picks = step["pick"] if q.get("multiSelect") else step["pick"][:1]
            answers[q["question"]] = ", ".join(labels[i - 1] for i in picks if i <= len(labels))
    updated = {**ti, "answers": answers}
    if ev.get("hook_event_name") == "PreToolUse":
        out = {"hookEventName": "PreToolUse", "permissionDecision": "allow", "updatedInput": updated}
    else:
        out = {"hookEventName": "PermissionRequest", "decision": {"behavior": "allow", "updatedInput": updated}}
    return {"hookSpecificOutput": out}, answers


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *a):
        pass

    def reply(self, code, obj=None):
        body = b"" if obj is None else json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def allowed(self):
        # 브라우저의 다른 웹 페이지가 보내는 요청에는 Origin이 붙는다. 이 실험은 브라우저를 쓰지 않으므로 모두 막는다.
        ok = self.headers.get("Host") == f"127.0.0.1:{PORT}" and self.headers.get("Origin") is None
        if not ok:
            log("rejected", path=self.path, host=self.headers.get("Host"), origin=self.headers.get("Origin"))
            self.close_connection = True
            self.reply(403)
        return ok

    def do_GET(self):
        if not self.allowed():
            return
        if self.path == "/control/state":
            with LOCK:
                self.reply(200, {"plan": PLAN, "pending": PENDING, "waiters": WAITERS})
        else:
            self.reply(404)

    def do_POST(self):
        raw = self.rfile.read(int(self.headers.get("Content-Length") or 0))
        while time.time() < FROZEN[0]:
            time.sleep(0.2)
        if not self.allowed():
            return
        try:
            ev = json.loads(raw.decode("utf-8") or "{}")
        except ValueError:
            return self.reply(400)
        if self.path == "/control/plan":
            with LOCK:
                PLAN.update({k: list(v) for k, v in ev.items() if k in PLAN})
            log("plan", **{k: v for k, v in ev.items() if k in PLAN})
            return self.reply(200, PLAN)
        if self.path == "/control/stop":
            log("server_stop")
            self.reply(200, {})
            threading.Thread(target=self.server.shutdown, daemon=True).start()
            return
        with LOCK:
            COUNTER[0] += 1
            n = COUNTER[0]
        sid = ev.get("session_id")
        if sid:
            SESSIONS[sid] = time.time()
        if self.path == "/observe":
            return self.observe(n, sid, ev)
        if self.path == "/wait":
            return self.wait(n, sid, ev)
        if self.path in ("/hook/permission", "/hook/question"):
            return self.decide(n, sid, ev, self.path.rsplit("/", 1)[1])
        self.reply(404)

    def observe(self, n, sid, ev):
        name = ev.get("hook_event_name")
        if name in ("UserPromptSubmit", "SessionEnd"):
            CANCEL_AT[sid] = time.time()
        if name == "PostToolUse" and ev.get("tool_name") == "AskUserQuestion":
            ANSWERED_AT[sid] = time.time()
        log("observe", n=n, session=sid, event=name, data={k: v for k, v in ev.items()
            if k not in ("session_id", "hook_event_name", "transcript_path", "cwd")}, cwd=ev.get("cwd"))
        self.reply(200)

    def hold(self, n, desc, seconds, stop=lambda: None):
        """seconds 동안(None이면 끝없이) 기다린다. 끊기거나 멈출 이유가 생기면 그 이유를 돌려준다."""
        start = time.time()
        PENDING[n] = desc
        try:
            while seconds is None or time.time() - start < seconds:
                if client_gone(self.connection):
                    return "client_gone"
                why = stop()
                if why:
                    return why
                time.sleep(0.1)
            return None
        finally:
            PENDING.pop(n, None)

    def decide(self, n, sid, ev, kind):
        t0 = time.time()
        step = take(kind)
        log("hook_in", n=n, session=sid, event=ev.get("hook_event_name"), tool=ev.get("tool_name"),
            mode=ev.get("permission_mode"), input=ev.get("tool_input"), fields=sorted(ev), step=step, cwd=ev.get("cwd"))
        if step is None:
            log("hook_out", n=n, result="계획이 없어 앱에 맡김")
            return self.reply(200)
        if step.get("do") in ("release", "freeze", "die"):
            return self.fault(n, sid, step, t0)
        why = self.hold(n, f"{kind} {ev.get('tool_name')}", None if step.get("do") == "hold" else step.get("delay", 0))
        waited = round(time.time() - t0, 2)
        if why:
            log("hook_gone", n=n, waited=waited, why=why)
            self.close_connection = True
            return
        body, note = (permission_answer if kind == "permission" else question_answer)(ev, step)
        try:
            self.reply(200, body)
            log("hook_out", n=n, waited=waited, result=note)
        except OSError as e:
            log("hook_gone", n=n, waited=waited, why=type(e).__name__)

    def fault(self, n, sid, step, t0):
        """앱에서 답한 뒤 연결 끝내기, 서버 멈춤, 서버 꺼짐을 흉내 낸다. 답은 하지 않는다."""
        if step["do"] == "die":
            time.sleep(5)
            log("server_die", n=n)
            os._exit(1)
        if step["do"] == "freeze":
            FROZEN[0] = t0 + step["delay"]
            time.sleep(step["delay"])
        why = self.hold(n, step["do"], 600, lambda: "앱에서 답함" if ANSWERED_AT.get(sid, 0) > t0 else None)
        waited = round(time.time() - t0, 2)
        try:
            if why == "client_gone":
                raise ConnectionError
            self.reply(200)
            log("hook_out", n=n, waited=waited, result=f"빈 응답으로 끝냄({why})")
        except OSError:
            self.close_connection = True
            log("hook_gone", n=n, waited=waited, why=why)

    def wait(self, n, sid, ev):
        t0 = time.time()
        with LOCK:
            # 같은 세션에서 다시 끝났으면(응답 규칙 훅이 한 번 더 답하게 한 경우 등) 앞 기다림의 답을 이어받는다
            old = WAITERS.pop(sid, None)
            step = old[1] if old else take("wake")
            if step:
                WAITERS[sid] = [n, step]
        log("wait_in", n=n, session=sid, stop_hook_active=ev.get("stop_hook_active"), step=step, inherited=bool(old))
        if step is None:
            log("wait_out", n=n, result="기다릴 답이 없어 바로 끝냄")
            return self.reply(200, {"action": "exit"})
        def stop():
            if (WAITERS.get(sid) or [None])[0] != n:
                return "새 기다림으로 바뀜"
            if CANCEL_AT.get(sid, 0) > t0:
                return "새 지시나 세션 끝"

        why = self.hold(n, f"wake {sid}", step.get("delay", 0), stop)
        waited = round(time.time() - t0, 2)
        with LOCK:
            if (WAITERS.get(sid) or [None])[0] == n:
                del WAITERS[sid]
        if why == "client_gone":
            log("wait_gone", n=n, waited=waited)
            self.close_connection = True
            return
        out = {"action": "exit"} if why else {"action": "wake", "text": "사용자가 관제탑 웹에서 답함: " + step["text"]}
        try:
            self.reply(200, out)
            log("wait_out", n=n, waited=waited, result=why or step["text"])
        except OSError as e:
            log("wait_gone", n=n, waited=waited, why=type(e).__name__)


def watch_status():
    """시험 세션에서 최근 5분 안에 훅이 왔으면 `claude agents --json`의 상태 변화를 남긴다."""
    exe = shutil.which("claude")
    last = {}
    while True:
        time.sleep(1)
        live = {s for s, t in list(SESSIONS.items()) if time.time() - t < 300}
        if not live or not exe:
            continue
        try:
            r = subprocess.run([exe, "agents", "--json"], capture_output=True, timeout=20,
                               creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            rows = {a.get("sessionId"): a for a in json.loads(r.stdout.decode("utf-8"))}
        except (OSError, ValueError, subprocess.SubprocessError) as e:
            now = {s: ("error", type(e).__name__) for s in live}
        else:
            now = {s: (rows[s].get("status"), rows[s].get("waitingFor")) if s in rows else ("없음", None) for s in live}
        for s, v in now.items():
            if last.get(s) != v:
                last[s] = v
                log("status", session=s, status=v[0], waitingFor=v[1])


if __name__ == "__main__":
    LOG.parent.mkdir(exist_ok=True)
    srv = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    srv.daemon_threads = True
    log("server_start", port=PORT)
    threading.Thread(target=watch_status, daemon=True).start()
    srv.serve_forever()
