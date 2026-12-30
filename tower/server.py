"""화면과 훅을 받는 서버. 127.0.0.1에만 연다. 접속 규칙은 docs/design/architecture.md 5절."""
import base64
import binascii
import hmac
import json
import logging
import select
import socket
import threading
import time
from http.cookies import CookieError, SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from .store import LOGO_NAME

WEB = Path(__file__).resolve().parent.parent / "web"
STATIC = {"/": ("index.html", "text/html"), "/app.js": ("app.js", "text/javascript"), "/style.css": ("style.css", "text/css"),
          "/icon.svg": ("icon.svg", "image/svg+xml"), "/app.webmanifest": ("app.webmanifest", "application/manifest+json"),
          "/icon-192.png": ("icon-192.png", "image/png"), "/icon-512.png": ("icon-512.png", "image/png")}
MAX_HOOK, MAX_PAGE = 32 * 1024 * 1024, 1024 * 1024
COOKIE = "tower"
log = logging.getLogger("tower")


class Server(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = False                  # Windows에서 같은 포트를 둘이 여는 것을 막는다

    def __init__(self, app):
        self.app = app
        super().__init__(("127.0.0.1", app.port), Handler)

    def server_bind(self):
        if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        super().server_bind()

    def handle_error(self, request, client_address):
        log.info("연결이 끊김")


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    server_version, sys_version = "tower", ""
    timeout = 60

    def log_message(self, *a):
        pass

    # --- 응답 ----------------------------------------------------------------------
    def reply(self, code, body=b"", kind="application/json", headers=()):
        if isinstance(body, (dict, list)):
            body = json.dumps(body, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", kind + ("" if kind.startswith("image/") else "; charset=utf-8"))
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Security-Policy",
                         "default-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'")
        for k, v in headers:
            self.send_header(k, v)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def refuse(self, code=403, text="허락하지 않은 요청"):
        self.close_connection = True
        self.reply(code, {"error": text})

    # --- 확인 ----------------------------------------------------------------------
    @property
    def app(self):
        return self.server.app

    @property
    def origin(self):
        return f"http://127.0.0.1:{self.app.port}"

    def same(self, given, name):
        return hmac.compare_digest(str(given or "").encode("utf-8"), self.app.tokens[name].encode("utf-8"))

    def local(self):
        return self.headers.get("Host") == f"127.0.0.1:{self.app.port}"

    def cookie(self):
        try:
            c = SimpleCookie(self.headers.get("Cookie") or "").get(COOKIE)
        except CookieError:
            c = None
        return self.same(c.value if c else "", "page")

    def body(self, limit):
        try:
            n = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            n = -1
        if not 0 <= n <= limit or self.headers.get("Transfer-Encoding"):
            return None
        return self.rfile.read(n)

    # --- 보기 ----------------------------------------------------------------------
    def do_GET(self):
        if not self.local():
            return self.refuse()
        url = urlsplit(self.path)
        if url.path == "/" and "t" in (q := parse_qs(url.query)):
            if not self.same(q["t"][0], "page"):
                return self.refuse()
            cookie = f"{COOKIE}={self.app.tokens['page']}; HttpOnly; SameSite=Strict; Path=/; Max-Age=31536000"
            return self.reply(303, headers=[("Location", "/"), ("Set-Cookie", cookie)])
        if not self.cookie():
            return self.reply(403, "이 주소로는 열 수 없어요. 터미널에서 python -m tower open 을 실행해 주세요.".encode("utf-8"),
                              "text/plain")
        if url.path in STATIC:
            name, kind = STATIC[url.path]
            return self.reply(200, (WEB / name).read_bytes(), kind)
        if url.path == "/state":
            return self.reply(200, self.app.view())
        if url.path == "/talk":
            found = self.app.talk(parse_qs(url.query).get("session", [""])[0])
            return self.reply(200, found) if found else self.refuse(404, "읽을 수 없는 대화")
        name = url.path.removeprefix("/logo/")
        if url.path.startswith("/logo/") and LOGO_NAME.match(name):
            try:
                return self.reply(200, (self.app.store.logos / name).read_bytes(), "image/png")
            except OSError:
                pass
        self.refuse(404, "없는 주소")

    # --- 훅과 바꾸는 요청 --------------------------------------------------------------
    def do_POST(self):
        if not self.local():
            return self.refuse()
        if self.path.startswith("/hook"):
            if self.headers.get("Origin") is not None or not self.same(self.headers.get("X-Tower-Token"), "hook"):
                return self.refuse()
            raw = self.body(MAX_HOOK)
            if raw is None:
                return self.refuse(413, "너무 큼")
            if self.path == "/hook":
                self.tell(raw, ("UserPromptSubmit",))                         # 저장이나 계산을 기다리게 하지 않는다
                return self.app.put(raw)
            if self.path == "/hook/load":
                return self.tell(raw, ("PostToolUse", "PostToolUseFailure"))
            if self.path == "/hook/wrap":
                why = self.app.ask_again(raw)
                return self.reply(200, {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                                               "permissionDecisionReason": why}} if why else b"")
            if self.path == "/hook/ask":
                return self.ask(raw)
            return self.refuse(404, "없는 주소")
        if self.path == "/control/stop":         # `python -m tower stop`. 브라우저에서는 부를 수 없다
            if self.headers.get("Origin") is not None or not self.same(self.headers.get("X-Tower-Token"), "page"):
                return self.refuse()
            self.body(MAX_PAGE)
            self.reply(200, {"ok": True})
            return threading.Thread(target=self.server.shutdown, daemon=True).start()
        if self.headers.get("Origin") != self.origin or not self.cookie():
            return self.refuse()
        raw = self.body(MAX_PAGE)
        try:
            data = json.loads(raw)
            if not isinstance(data, dict):
                raise ValueError
        except (TypeError, ValueError):
            return self.refuse(400, "읽을 수 없는 요청")
        if self.path == "/urgent":
            return self.reply(200, {"ok": self.app.set_urgent(str(data.get("key")), data.get("on"))})
        if self.path == "/logo":
            return self.logo(data)
        if self.path == "/answer":
            try:
                return self.reply(200, self.app.answer(data))
            except ValueError:
                return self.refuse(400, "읽을 수 없는 답")
        self.refuse(404, "없는 주소")

    def tell(self, raw, events):
        """훅에 답한다. 이 세션에 전할 과부하 글이 있을 때만 싣고, 보통은 빈 답이다(resource-watch.md 5절)."""
        event, text, told = self.app.load_note(raw, events)
        try:
            self.reply(200, {"hookSpecificOutput": {"hookEventName": event, "additionalContext": text}} if text else b"")
            told(True)
        except OSError:
            self.close_connection = True
            told(False)

    def ask(self, raw):
        """선택 질문의 답을 기다리는 훅. 웹에서 답하거나 놓아줄 때까지 연결을 붙잡는다(web-answer.md 2절)."""
        hold = self.app.ask(raw)
        if not hold:
            return self.reply(200)
        try:
            while not hold.done.wait(0.2) and not self.app.stop.is_set():
                if self.gone():
                    break
                if time.monotonic() > hold.until:
                    self.app.too_long(hold)
            if self.gone():
                raise ConnectionError
            self.reply(200, hold.body)
        except OSError:
            self.close_connection = True
            self.app.cut(hold)
        finally:
            hold.closed.set()

    def gone(self):
        """앱이 연결을 끊었나"""
        try:
            return bool(select.select([self.connection], [], [], 0)[0]) and self.connection.recv(1, socket.MSG_PEEK) == b""
        except OSError:
            return True

    def logo(self, data):
        project = data.get("project")
        with self.app.lock:
            known = isinstance(project, str) and project in self.app.view()["logos"]
        if not known:
            return self.reply(400, {"ok": False, "why": "모르는 프로젝트예요"})
        try:
            image = None
            if data.get("image") is not None:
                image = base64.b64decode(str(data["image"]), validate=True)
            self.app.store.set_logo(project, data.get("symbol"), data.get("color"), image, data.get("reset") is True, data.get("tint"))
        except (ValueError, binascii.Error, OSError) as e:
            why = str(e) if type(e) is ValueError else "이미지를 저장하지 못했어요"
            return self.reply(400, {"ok": False, "why": why})
        self.reply(200, {"ok": True, "logo": self.app.store.logo_of(project)})
