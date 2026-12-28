"""서버, 저장, 알림, 로고의 자동 시험. 실제 서버를 빈 포트에 띄우고 지어낸 자료만 쓴다."""
import base64
import http.client
import json
import re
import sqlite3
import struct
import tempfile
import threading
import time
import unittest
import zlib
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from unittest import mock

from tests.test_rules import ask, doc, ev, request, row
from tower import notify, watch
from tower.app import ROOT, App, load_config, projects_root
from tower.server import Server
from tower.store import Store, check_png, pick


class Config(unittest.TestCase):
    def test_projects_root(self):
        """W53: 적은 폴더의 결정 문서를 읽고, 적지 않았거나 틀린 값이면 기본값을 쓴다"""
        with tempfile.TemporaryDirectory() as tmp:
            made = Path(tmp) / "work" / "shop" / "docs" / "decision.md"
            made.parent.mkdir(parents=True)
            made.write_text("## 질문\n\n### Q1. 정할 것\n\n※ 답변:\n", encoding="utf-8")
            file = Path(tmp) / "config.local.json"
            file.write_text(json.dumps({"projects_root": (Path(tmp) / "work").as_posix()}), encoding="utf-8-sig")
            app = App(Path(tmp) / "data", free_port(), load_config(file), read_agents=lambda: [], read_entries=dict)
            try:
                self.assertEqual([p for p, _ in app.docs.paths().values()], ["shop"])
                self.assertEqual(Path(app.board.root), Path(tmp) / "work")
            finally:
                app.store.close()
            with self.assertLogs("tower", "WARNING"):
                for text in ('{"projects_root": "C:\\work"}', "[]"):       # 역슬래시를 하나만 쓴 파일, 모양이 다른 파일
                    file.write_text(text, encoding="utf-8")
                    self.assertEqual(load_config(file), {})
                for wrong in ("work", "", 3):
                    self.assertEqual(projects_root({"projects_root": wrong}), ROOT)
        self.assertEqual(projects_root({}), ROOT)


def png(w=2, h=2):
    def chunk(n, b):
        return struct.pack(">I", len(b)) + n + b + struct.pack(">I", zlib.crc32(n + b))
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress((b"\0" + b"\1\2\3" * w) * h)) + chunk(b"IEND", b""))


def free_port():
    import socket
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class Running(unittest.TestCase):
    """빈 폴더와 빈 포트로 띄운 관제탑"""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.root = Path(self.tmp.name) / "project"
        self.root.mkdir()
        self.rows, self.entry, self.config = [], {}, {}
        self.boot()

    def boot(self):
        self.app = App(Path(self.tmp.name) / "data", free_port(), self.config, str(self.root), lambda: self.rows,
                       lambda: self.entry, watch.Docs(self.root, {}))
        self.server = Server(self.app)
        self.app.start()
        threading.Thread(target=self.server.serve_forever, args=(0.02,), daemon=True).start()

    def down(self):
        self.server.shutdown()
        self.server.server_close()
        self.app.close()

    def tearDown(self):
        self.down()
        self.tmp.cleanup()

    def call(self, method, path, body=None, timeout=5, **headers):
        c = http.client.HTTPConnection("127.0.0.1", self.app.port, timeout=timeout)
        headers = {k.replace("_", "-"): v for k, v in headers.items()}
        c.putrequest(method, path, skip_host="Host" in headers)
        raw = b"" if body is None else body if isinstance(body, bytes) else json.dumps(body).encode()
        for k, v in {**headers, "Content-Length": str(len(raw))}.items():
            c.putheader(k, v)
        c.endheaders(raw)
        r = c.getresponse()
        out = r.read()
        c.close()
        return r.status, out, r

    def hook(self, event, path="/hook", **kw):
        return self.call("POST", path, event, X_Tower_Token=self.app.tokens["hook"], **kw)

    def page(self, method, path, body=None, **kw):
        h = {"Cookie": "tower=" + self.app.tokens["page"]}
        if method == "POST":
            h["Origin"] = f"http://127.0.0.1:{self.app.port}"
        return self.call(method, path, body, **{**h, **kw})

    def state(self):
        return json.loads(self.page("GET", "/state")[1])

    def until(self, want, seconds=5):
        end = time.time() + seconds
        while time.time() < end:
            s = self.state()
            if want(s):
                return s
            time.sleep(0.05)
        self.fail("기다리던 상태가 되지 않음")


class Access(Running):
    def test_wrong_requests(self):
        """WN3: 다른 Host, Origin, 틀린 토큰은 403"""
        good = {"X_Tower_Token": self.app.tokens["hook"]}
        me = f"http://127.0.0.1:{self.app.port}"
        for want, args, kw in [
            (200, ("POST", "/hook", ev("Stop")), good),
            (403, ("POST", "/hook", ev("Stop")), {}),
            (403, ("POST", "/hook", ev("Stop")), {"X_Tower_Token": "x"}),
            (403, ("POST", "/hook", ev("Stop")), {"X_Tower_Token": self.app.tokens["page"]}),
            (403, ("POST", "/hook", ev("Stop")), {**good, "Origin": "https://evil.example"}),
            (403, ("POST", "/hook", ev("Stop")), {**good, "Host": "evil.example"}),
            (403, ("POST", "/hook", ev("Stop")), {**good, "Host": f"localhost:{self.app.port}"}),
            (403, ("GET", "/state"), {}),
            (403, ("GET", "/state"), {"Cookie": "tower=x"}),
            (403, ("GET", "/state"), {"Cookie": "tower=" + self.app.tokens["hook"]}),
            (403, ("GET", "/?t=x"), {}),
            (403, ("GET", "/app.js"), {}),
            (403, ("POST", "/control/stop"), {}),
            (403, ("POST", "/control/stop"), {"Origin": me, "Cookie": "tower=" + self.app.tokens["page"]}),
        ]:
            self.assertEqual(self.call(*args, **kw)[0], want, (args[1], kw))
        self.assertEqual(self.page("POST", "/urgent", {}, Origin="https://evil.example")[0], 403)
        self.assertEqual(self.page("POST", "/urgent", {}, Origin="null")[0], 403)
        self.assertEqual(self.page("POST", "/urgent", {}, Cookie="")[0], 403)
        self.assertEqual(self.page("GET", "/logo/../tokens.json")[0], 404)
        self.assertEqual(self.page("GET", "/logo/..%2Ftokens.json")[0], 404)

    def test_first_open(self):
        code, _, r = self.call("GET", "/?t=" + self.app.tokens["page"])
        self.assertEqual((code, r.getheader("Location")), (303, "/"))
        self.assertIn("HttpOnly", r.getheader("Set-Cookie"))
        self.assertIn("SameSite=Strict", r.getheader("Set-Cookie"))
        self.assertIn("default-src 'self'", r.getheader("Content-Security-Policy"))

    def test_tab_icon(self):
        """W32: 화면이 가리키는 탭 아이콘을 그림으로 돌려준다"""
        href = re.search(rb'<link rel="icon" href="([^"]+)"', self.page("GET", "/")[1])[1].decode()
        code, body, r = self.page("GET", href)
        self.assertEqual((code, r.getheader("Content-Type")), (200, "image/svg+xml"))
        self.assertTrue(body.startswith(b"<svg"))

    def test_installable(self):
        """W36: 앱 정보 파일과 아이콘을 돌려준다. 다른 화면 파일처럼 쿠키가 있어야 한다"""
        self.assertIn(b'<link rel="manifest" href="/app.webmanifest" crossorigin="use-credentials">', self.page("GET", "/")[1])
        code, body, _ = self.page("GET", "/app.webmanifest")
        app = json.loads(body)
        self.assertEqual((code, app["name"], app["start_url"], app["display"]), (200, "관제탑", "/", "standalone"))
        self.assertEqual([i["sizes"] for i in app["icons"]], ["192x192", "512x512"])
        for path in ["/app.webmanifest"] + [i["src"] for i in app["icons"]]:
            self.assertEqual(self.page("GET", path)[0], 200)
            self.assertEqual(self.page("GET", path, Cookie="")[0], 403)

    def test_only_loopback(self):
        self.assertEqual(self.server.server_address[0], "127.0.0.1")

    def test_two_servers(self):
        with self.assertRaises(OSError):
            Server(self.app)


class Signals(Running):
    def test_empty_answer(self):
        """WN1: 훅의 응답은 늘 비어 있다. 승인으로 읽힐 글이 없다"""
        for e in (request("Bash", {"command": "x"}), request("AskUserQuestion", ask("a?")), ev("Stop"), b"{broken", b"[]", b""):
            code, body, _ = self.hook(e)
            self.assertEqual((code, body), (200, b""))
        self.until(lambda s: "처리하지 못한 신호 3건." in [a[0] for a in s["alerts"]])

    def test_fast(self):
        """규칙이 막혀 있어도 훅은 바로 끝난다"""
        with self.app.lock:
            t = time.time()
            self.assertEqual(self.hook(ev("Stop"))[0], 200)
            self.assertLess(time.time() - t, 0.5)

    def test_view_and_script(self):
        self.hook(request("AskUserQuestion", ask("<script>alert(1)</script>")))
        s = self.until(lambda s: s["items"])
        self.assertEqual(s["items"][0]["title"], "<script>alert(1)</script>")
        self.assertEqual(self.page("GET", "/state")[2].getheader("Content-Type"), "application/json; charset=utf-8")

    def test_urgent_and_restart(self):
        self.rows = [row(status="waiting")]
        self.hook(request("AskUserQuestion", ask("a?")))
        key = self.until(lambda s: s["items"])["items"][0]["key"]
        self.assertEqual(json.loads(self.page("POST", "/urgent", {"key": key, "on": True})[1]), {"ok": True})
        self.down()
        self.boot()
        i = self.state()["items"][0]
        self.assertEqual((i["key"], i["urgent"], i["questions"][0]["question"]), (key, True, "a?"))

    def test_decision_doc(self):
        d = self.root / "workout_coach" / "docs"
        d.mkdir(parents=True)
        f = d / "decision.md"
        f.write_text("## 질문\n### Q1. 정할 것\n- 상태: 대기\n\n※ 답변:\n", encoding="utf-8")
        self.app.look_docs()
        self.assertEqual(self.state()["items"][0]["title"], "정할 것")
        f.write_text("## 질문\n### Q1. 정할 것\n- 상태: 대기\n\n※ 답변: 좋아\n", encoding="utf-8")
        self.app.look_docs()
        self.assertEqual(self.state()["items"], [])

    def test_unsure(self):
        def broken():
            raise watch.ReadFailed("5초 안에 끝나지 않았어요")
        self.hook(request("AskUserQuestion", ask("a?")))
        self.until(lambda s: s["items"])
        self.app.read_agents = broken
        for _ in range(20):                      # 바꾸기 전에 시작한 읽기가 늦게 끝나면 실패한 수가 처음으로 돌아간다
            for _ in range(3):
                self.app.look_agents()
            s = self.state()
            if s["unsure"]:
                break
            time.sleep(0.05)
        self.assertTrue(s["unsure"] and s["items"])
        self.assertIn("세션 상태를 확인하지 못하고 있어요.", [a[0] for a in s["alerts"]])

    def test_keep_going(self):
        """저장이나 읽기 오류 한 번에 멈추지 않고, 못 적은 것은 다음에 적는다"""
        real, fails = self.app.store.save, [3]

        def save(board):
            if fails[0]:
                fails[0] -= 1
                raise sqlite3.OperationalError("database is locked")
            real(board)
        self.app.store.save = save
        self.app.look_agents()
        self.assertTrue(self.app.save_failed)
        self.assertIn("기록을 저장하지 못하고 있어요.", [a[0] for a in self.state()["alerts"]])
        self.hook(ev("PostToolUse", tool_name="Write", tool_input={"file_path": "C:\\a\\docs\\decision.md"}))
        self.hook(request("AskUserQuestion", ask("a?")))
        self.until(lambda s: s["items"])
        self.until(lambda s: not s["alerts"])
        self.rows = [row(status="waiting", startedAt="글자", name="\ud83d")]
        self.app.look_agents()
        self.hook(ev("UserPromptSubmit", sid="s9", prompt="반쪽 \ud83d 글자"))
        good, self.rows = self.rows, [{"sessionId": ["목록"], "status": "idle"}]
        for _ in range(3):
            self.app.look_agents()
        self.assertTrue(self.state()["unsure"])
        self.rows = good
        self.app.look_agents()
        self.assertFalse(self.state()["unsure"])
        self.assertTrue(all(t.is_alive() for t in self.app.threads))
        self.assertTrue(self.app.board.sessions["s9"]["last_prompt"].startswith("반쪽"))

    def test_locked(self):
        """다른 프로그램이 DB를 잠가도 화면은 바로 나오고, 풀리면 적는다"""
        other = sqlite3.connect(self.app.data / "tower.db", isolation_level=None)
        other.execute("BEGIN IMMEDIATE")
        self.hook(request("AskUserQuestion", ask("a?")))
        self.until(lambda s: s["items"] and s["alerts"])
        t = time.time()
        self.state()
        self.assertLess(time.time() - t, 1.5)
        other.execute("ROLLBACK")
        other.close()
        self.app.look_agents()
        s = self.state()
        self.assertTrue(s["sure"] and s["items"])
        self.assertEqual(self.app.store.db.execute("SELECT count(*) FROM item").fetchone()[0], 1)

    def test_read_again(self):
        """쓰는 중이라 못 읽은 결정 문서는 바뀌지 않아도 다시 읽는다"""
        f = self.root / "workout_coach" / "docs" / "decision.md"
        f.parent.mkdir(parents=True)
        f.write_text("## 질문\n### Q1. 정할 것\n- 상태: 대기\n\n※ 답변:\n", encoding="utf-8")
        with mock.patch.object(type(f), "read_bytes", side_effect=PermissionError):
            self.app.look_docs()
        self.app.look_docs()
        self.assertEqual(self.state()["items"][0]["title"], "정할 것")

    def test_sure(self):
        """W13: 모르는 것이 있으면 기다리는 일이 없다고 하지 않게 알린다"""
        self.app.look_agents()
        self.assertTrue(self.state()["sure"])
        self.app.board.silent.add("s1")
        self.assertFalse(self.state()["sure"])

    def test_secret_not_on_disk(self):
        """WN5: DB 파일에 비밀값이 남지 않는다"""
        self.hook(request("Bash", {"command": "curl -H 'Authorization: Bearer zq9secretvalue'"}))
        self.hook(ev("PostToolUse", tool_name="Write", tool_input={"file_path": "C:\\a\\docs\\decision.md", "content": "zq9content"}))
        self.hook(ev("Stop", sid="s2", last_assistant_message="password=zq9hunter"))
        self.until(lambda s: s["items"] and s["later"])
        for f in (Path(self.tmp.name) / "data").iterdir():
            if f.is_file():
                self.assertNotIn(b"zq9", f.read_bytes(), f.name)

    def test_old_records(self):
        now = time.time()
        self.app.store.event(now - 31 * 86400, "s", "Stop")
        self.app.store.event(now - 29 * 86400, "s", "Stop")
        self.app.sweep()
        self.assertEqual(self.app.store.db.execute("SELECT count(*) FROM event").fetchone()[0], 1)


class Phone(Running):
    def setUp(self):
        got = self.got = []

        class Fake(BaseHTTPRequestHandler):
            def do_POST(self):
                got.append(self.rfile.read(int(self.headers["Content-Length"])).decode("utf-8"))
                self.send_response(500 if Fake.broken else 200)
                self.send_header("Content-Length", "0")
                self.end_headers()

            def log_message(self, *a):
                pass
        Fake.broken = False
        self.fake, self.srv = Fake, HTTPServer(("127.0.0.1", 0), Fake)
        threading.Thread(target=self.srv.serve_forever, args=(0.02,), daemon=True).start()
        super().setUp()
        self.app.config.update(ntfy_server=f"http://127.0.0.1:{self.srv.server_port}", ntfy_topic="t")
        self.rows[:] = [row(sid=s, status="waiting") for s in ("s1", "s2")]     # 30분을 기다리는 동안 세션이 열려 있다

    def tearDown(self):
        super().tearDown()
        self.srv.shutdown()
        self.srv.server_close()

    def test_only_names(self):
        """WN4, W10: 프로젝트 이름, 종류, 질문의 제목만 나가고 명령은 나가지 않는다. 한 번만 보낸다"""
        now = [time.time()]
        self.app.clock = lambda: now[0]
        self.app.signal(request("AskUserQuestion", ask("요일은?")), now[0])
        self.app.signal(request("Bash", {"command": "비밀 명령"}, sid="s2"), now[0])
        now[0] += 1799
        self.app.tell_phone()
        self.assertEqual(self.got, [])
        now[0] += 2
        self.app.tell_phone()
        now[0] += 100
        self.app.tell_phone()
        self.assertEqual([json.loads(g) for g in self.got],
                         [{"topic": "t", "title": "답을 기다리는 일 2건",
                           "message": "[workout_coach] 선택 질문: 요일은?\n[workout_coach] 권한 요청: 명령을 실행해도 될까요?"}])

    def test_retry(self):
        self.fake.broken = True
        now = [time.time()]
        self.app.clock = lambda: now[0]
        self.app.signal(request("AskUserQuestion", ask("a?")), now[0])
        now[0] += 1800
        for _ in range(30):
            now[0] += 30
            self.app.tell_phone()
        self.assertEqual(len(self.got), 3)
        self.assertIn("휴대폰 알림을 보내지 못했어요.", [a[0] for a in self.state()["alerts"]])


class Logos(Running):
    def test_pairs(self):
        """W29: 96개까지 짝이 겹치지 않는다"""
        used = []
        for _ in range(97):
            used.append(pick(used))
        self.assertEqual(len({s for s, _ in used[:12]}), 12)
        self.assertEqual(len({c for _, c in used[:8]}), 8)
        self.assertEqual(len(set(used[:96])), 96)

    def test_change(self):
        self.hook(request("AskUserQuestion", ask("a?")))
        p = "workout_coach"
        first = self.until(lambda s: s["items"])["logos"][p]
        self.page("POST", "/logo", {"project": p, "symbol": 5})
        self.page("POST", "/logo", {"project": p, "color": 3})
        self.assertEqual(self.state()["logos"][p], {"s": 5, "c": 3, "img": "", "tint": ""})
        r = json.loads(self.page("POST", "/logo", {"project": p, "image": base64.b64encode(png()).decode()})[1])
        self.assertTrue(r["ok"])
        code, body, _ = self.page("GET", "/logo/" + r["logo"]["img"])
        self.assertEqual((code, body), (200, png()))
        self.down()
        self.boot()
        self.assertEqual(self.app.store.logo_of(p), r["logo"])
        (self.app.store.logos / r["logo"]["img"]).unlink()
        self.assertEqual(self.app.store.logo_of(p)["img"], "")
        self.app.store.set_logo(p, image=png())
        self.app.store.set_logo(p, reset=True)
        self.assertEqual(self.app.store.logo_of(p), first)
        self.assertEqual(list(self.app.store.logos.iterdir()), [])

    def test_tint(self):
        """W29: 이미지로 바꾸면 이미지의 색을 쓰고, 색이나 심볼을 고르면 고른 색을 쓴다"""
        s, p, tint = self.app.store, "workout_coach", "#ff6138/#33120a"
        self.hook(request("AskUserQuestion", ask("a?")))
        first = self.until(lambda s: s["items"])["logos"][p]
        image = base64.b64encode(png()).decode()
        r = json.loads(self.page("POST", "/logo", {"project": p, "image": image, "tint": tint})[1])["logo"]
        self.assertEqual((r["tint"], r["c"]), (tint, first["c"]))
        s.set_logo(p, tint="#000000/#ffffff")                 # 이미 정한 색은 다시 뽑은 것으로 바꾸지 않는다
        self.assertEqual(s.logo_of(p)["tint"], tint)
        s.set_logo(p, color=2)
        self.assertEqual((s.logo_of(p)["tint"], s.logo_of(p)["c"], s.logo_of(p)["img"]), ("", 2, r["img"]))
        s.set_logo(p, image=png(), tint=tint)
        s.set_logo(p, symbol=1)
        self.assertEqual(s.logo_of(p), {"s": 1, "c": 2, "img": "", "tint": ""})
        s.set_logo(p, tint=tint)
        self.assertEqual(s.logo_of(p)["tint"], "")
        with s.db:                                            # 이 칸이 없던 자료
            s.set_logo(p, image=png(), tint=tint)
            s.db.execute("ALTER TABLE logo DROP COLUMN tint")
        self.down()
        self.boot()
        s = self.app.store
        self.assertIsNone(s.logo_of(p)["tint"])
        s.set_logo(p, tint=tint)
        self.assertEqual(s.logo_of(p)["tint"], tint)
        s.set_logo(p, reset=True)
        self.assertEqual(s.logo_of(p), first)

    def test_refuse(self):
        self.hook(request("AskUserQuestion", ask("a?")))
        self.until(lambda s: s["items"])
        for bad in (b"<svg xmlns='http://www.w3.org/2000/svg'/>", b"\x89PNG\r\n\x1a\nxxxx", png()[:-3], png() + b"x", png(513, 1),
                    b"GIF89a", png()[:-12] + bytes(600 * 1024)):
            with self.assertRaises(ValueError):
                check_png(bad)
            code, *_ = self.page("POST", "/logo", {"project": "workout_coach", "image": base64.b64encode(bad).decode()})
            self.assertEqual(code, 400)
        for bad in ({"symbol": 12}, {"symbol": -1}, {"color": 8}, {"symbol": "1"}, {"symbol": True}, {"image": "%%"}, {"tint": "red"}, {"tint": "#ff6138/#33120a\n"}, {"tint": 1}):
            self.assertEqual(self.page("POST", "/logo", {"project": "workout_coach", **bad})[0], 400, bad)
        self.assertEqual(self.page("POST", "/logo", {"project": "../x", "symbol": 1})[0], 400)


if __name__ == "__main__":
    unittest.main()
