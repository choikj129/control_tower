"""마무리 질문의 답을 복사해 주기(W30)의 자동 시험"""
import json
import unittest

from tests.test_app import Running
from tests.test_rules import done, ev, row


class Rest(Running):
    def setUp(self):
        super().setUp()
        self.rows += [row(status="idle")]

    def finish(self, question="둘째 안으로 할까요?", labels=("하기", "나중에"), recap="정리했어요", **kw):
        self.hook(done("mcp__ccd_turn__wrap_up", {"recap": recap, "ask": question, "actions": [{"label": x} for x in labels], **kw}))
        self.hook(ev("Stop"))
        return self.until(lambda s: s["items"] and s["items"][0]["title"] == question)["items"][0]

    def test_copy(self):
        """화면에 복사할 수 있다고 알리고, 서버로는 보낼 수 없다. 앱에서 지시하면 빠진다"""
        for blocked in (True, False):
            i = self.finish(blocked=blocked)
            self.assertEqual((i["answer_in"], [o["label"] for o in i["questions"][0]["options"]]), ("copy", ["하기", "나중에"]))
            data = {"key": i["key"], "hash": i["hash"], "answers": [{"picks": [0]}]}
            self.assertEqual(json.loads(self.page("POST", "/answer", data)[1])["state"], "app")
            self.hook(ev("UserPromptSubmit", prompt="하기"))
            self.until(lambda s: not s["items"])

    def test_app_only(self):
        """W20: 질문, 선택지, 요약 어디에 있어도 복사도 주지 않는다"""
        for n, kw in enumerate(({"question": "배포할까요?"}, {"question": "이렇게 할까요?", "labels": ("배포하기",)},
                                {"question": "진행할까요?", "recap": "이제 배포하면 돼요"})):
            with self.subTest(kw):
                self.assertEqual(self.finish(**kw)["answer_in"], "app")
                self.hook(ev("UserPromptSubmit", prompt=f"일 {n}"))

    def test_closed(self):
        self.finish()
        self.hook(ev("SessionEnd"))
        self.assertEqual(self.until(lambda s: s["closed"])["closed"][0]["answer_in"], "app")


class Again(Running):
    """W55: 마무리 질문은 지시마다 한 번 돌려보내 선택 질문 창으로 묻게 한다"""

    def setUp(self):
        super().setUp()
        self.entry.update({"s1": {"entrypoint": "claude-desktop"}, "s2": {"entrypoint": "cli"}})

    def wrap(self, sid="s1", turn="p1", data=None, **kw):
        e = ev("PreToolUse", sid=sid, tool_name="mcp__ccd_turn__wrap_up", tool_input=data or {"recap": "끝", "ask": "둘 다 고칠까요?"}, **kw)
        e.pop("prompt_id", None)
        code, body, _ = self.hook({**e, **({"prompt_id": turn} if turn else {})}, "/hook/wrap")
        self.assertEqual(code, 200)
        return body

    def test_once_each_turn(self):
        out = json.loads(self.wrap())["hookSpecificOutput"]
        self.assertEqual((out["hookEventName"], out["permissionDecision"]), ("PreToolUse", "deny"))
        self.assertIn("AskUserQuestion", out["permissionDecisionReason"])
        self.assertEqual(self.wrap(), b"")
        self.assertTrue(self.wrap(turn="p2"))
        self.assertEqual(self.state()["items"], [])

    def test_leave(self):
        """확실하지 않으면 그대로 둔다"""
        for kw in ({"data": {"recap": "끝"}}, {"data": {"recap": "끝", "ask": " "}}, {"sid": "s2"}, {"sid": "모름"},
                   {"turn": None}, {"agent_id": "a"}):
            with self.subTest(kw):
                self.assertEqual(self.wrap(**kw), b"")
        for raw in (b"", b"{", b"[]", b'{"session_id": "s1"}'):
            self.assertEqual(self.hook(raw, "/hook/wrap")[:2], (200, b""))
        self.assertTrue(self.wrap())             # 그대로 둔 것은 한 번으로 세지 않는다


if __name__ == "__main__":
    unittest.main()
