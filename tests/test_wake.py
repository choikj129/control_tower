"""마무리 질문에 웹에서 답하기(W30)의 자동 시험. 실제 서버와 실제 깨우는 프로그램을 쓴다."""
import json
import subprocess
import sys
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

from tests.test_app import Running
from tests.test_rules import done, ev, row
from tower import app as app_module
from tower import waiter

WRAP = "mcp__ccd_turn__wrap_up"


class Rest(Running):
    def setUp(self):
        super().setUp()
        self.entry.update({s: {"entrypoint": "claude-desktop"} for s in ("s1", "s2")})
        self.rows += [row(status="idle"), row("s2", status="idle")]

    def finish(self, question="둘째 안으로 할까요?", labels=("하기", "나중에"), recap="정리했어요", sid="s1", **kw):
        self.hook(done(WRAP, {"recap": recap, "ask": question, "actions": [{"label": x} for x in labels], **kw}, sid=sid))
        self.hook(ev("Stop", sid=sid))

    def wake(self, sid="s1"):
        """waiter.py가 하는 일을 그대로 한다"""
        got, tokens = {}, self.app.data / "tokens.json"
        raw = json.dumps(ev("Stop", sid=sid)).encode()
        t = got["thread"] = threading.Thread(daemon=True, target=lambda: got.update(
            body=waiter.wait(raw, f"http://127.0.0.1:{self.app.port}/hook/wait", tokens, 0.1, 2)))
        t.start()
        return got

    def item(self, where="web"):
        return self.until(lambda s: s["items"] and s["items"][0]["answer_in"] == where)["items"][0]

    def send(self, item, given):
        return json.loads(self.page("POST", "/answer", {"key": item["key"], "hash": item["hash"], "answers": [given]})[1])

    def body(self, got, seconds=4):
        got["thread"].join(seconds)
        self.assertFalse(got["thread"].is_alive(), "연결이 끝나지 않음")
        return got["body"].decode("utf-8")

    def test_round(self):
        """고른 답이 정해진 말로 시작해 전해지고, 깨어난 것이 확인되면 목록에서 빠진다"""
        self.finish()
        g, i = self.wake(), self.item()
        self.assertEqual(self.send(i, {"picks": [0]}), {"state": "sent"})
        said = self.body(g)
        self.assertTrue(said.startswith("사용자가 관제탑 웹에서 답함:") and said.endswith("\n하기"), said)
        self.assertEqual(self.send(i, {"picks": [1]})["state"], "already")
        self.hook(ev("UserPromptSubmit", prompt=f"<task-notification>Stop hook blocking error: {said}</task-notification>"))
        s = self.until(lambda s: not s["items"])
        self.assertEqual(s["gone"][i["key"]], "received")
        self.assertEqual(self.app.board.items[i["key"]]["answered_in"], "web")

    def test_wake_first(self):
        """깨우는 훅이 끝난 신호보다 먼저 와도 잇는다. 멈추고 남긴 질문도 같다"""
        g = self.wake()
        time.sleep(0.2)
        self.finish(blocked=True)
        self.assertEqual(self.send(self.item(), {"text": "직접 쓴 답"})["state"], "sent")
        self.assertIn("직접 쓴 답", self.body(g))

    def test_nothing_asked(self):
        """물은 것이 없으면 곧 놓아준다. 앱이 아닌 세션은 바로 놓아준다"""
        with mock.patch.object(app_module, "SETTLE", 0.1):
            self.hook(ev("Stop"))
            g = self.wake()
            time.sleep(0.3)
            self.app.look_docs()
            self.assertEqual(self.body(g), "")
        self.entry["s2"] = {"entrypoint": "cli"}
        self.assertEqual(self.body(self.wake("s2"), 1), "")
        self.assertEqual((self.app.wakes, self.app.held), ({}, {}))

    def test_app_first(self):
        """앱에서 새로 지시하면 빈 응답으로 놓아준다"""
        self.finish()
        g, i = self.wake(), self.item()
        self.hook(ev("UserPromptSubmit", prompt="그렇게 해 줘"))
        self.assertEqual(self.body(g), "")
        self.assertEqual(self.send(i, {"picks": [0]})["state"], "already")

    def test_app_only(self):
        """W20: 질문, 선택지, 요약, 직접 쓴 답 어디에 있어도 웹에서 답하지 않고 복사도 주지 않는다"""
        for n, kw in enumerate(({"question": "PR을 올릴까요?"}, {"labels": ("배포하기",)}, {"recap": "이제 push하면 돼요"})):
            with self.subTest(kw):
                self.hook(ev("UserPromptSubmit", prompt=f"일 {n}"))
                self.finish(**kw)
                g = self.wake()
                self.assertEqual(self.body(g), "")
                i = self.until(lambda s: s["items"])["items"][0]
                self.assertEqual(i["answer_in"], "app")
                self.assertEqual(self.send(i, {"picks": [0]})["state"], "app")
        self.hook(ev("UserPromptSubmit", prompt="다음"))
        self.finish()
        g = self.wake()
        self.assertEqual(self.send(self.item(), {"text": "응, push도 해"})["state"], "app_only")
        self.assertTrue(g["thread"].is_alive())

    def test_copy(self):
        """깨울 수 없으면 복사할 답을 준다. 서버는 보내지 않는다"""
        self.finish()
        self.assertEqual(self.send(self.item("copy"), {"picks": [0]})["state"], "app")
        g = self.wake()
        self.item("web")
        self.app.too_long(next(iter(self.app.held.values())))
        self.assertEqual(self.body(g), "")
        self.item("copy")

    def test_restart(self):
        """관제탑을 다시 켜면 기다리던 프로그램이 다시 이어진다"""
        self.finish()
        g, port = self.wake(), self.app.port
        self.item()
        self.down()
        with mock.patch("tests.test_app.free_port", lambda: port):
            self.boot()
        self.assertEqual(self.send(self.item(), {"picks": [1]})["state"], "sent")
        self.assertTrue(self.body(g).endswith("나중에"))

    def test_second_stop(self):
        """다른 훅이 차례를 더 돌게 해 훅이 두 번 와도 나중 것 하나만 답을 받는다"""
        self.finish()
        a = self.wake()
        self.item()
        b = self.wake()
        self.assertEqual(self.body(a), "")
        self.assertEqual(self.send(self.item(), {"picks": [0]})["state"], "sent")
        self.assertIn("하기", self.body(b))

    def test_new_session_state(self):
        """기다리는 연결이 있어도 닫힌 세션은 닫힌 것으로 본다"""
        self.finish()
        g = self.wake()
        self.item()
        self.hook(ev("SessionEnd"))
        self.assertEqual(self.body(g), "")
        self.assertEqual(self.until(lambda s: s["closed"])["closed"][0]["answer_in"], "app")


class Program(unittest.TestCase):
    def test_tower_off(self):
        """WN1: 관제탑이 꺼져 있으면 곧바로 조용히 끝난다. 입력이 이상해도 같다"""
        began = time.monotonic()
        self.assertEqual(waiter.wait(b"{}", "http://127.0.0.1:9/hook/wait", Path(__file__).parent / "없음.json"), b"")
        code = ("import sys; sys.path.insert(0, sys.argv[1]); from tower import waiter; "
                "waiter.URL = 'http://127.0.0.1:9/x'; waiter.wait.__defaults__ = (waiter.URL, *waiter.wait.__defaults__[1:]); sys.exit(waiter.main())")
        r = subprocess.run([sys.executable, "-c", code, str(Path(__file__).parent.parent)], input=b"\xff", capture_output=True, timeout=20)
        self.assertEqual((r.returncode, r.stdout, r.stderr), (0, b"", b""))
        self.assertLess(time.monotonic() - began, 12)


if __name__ == "__main__":
    unittest.main()
