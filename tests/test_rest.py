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
        for n, kw in enumerate(({"question": "PR을 올릴까요?"}, {"question": "이렇게 할까요?", "labels": ("배포하기",)},
                                {"question": "진행할까요?", "recap": "이제 push하면 돼요"})):
            with self.subTest(kw):
                self.assertEqual(self.finish(**kw)["answer_in"], "app")
                self.hook(ev("UserPromptSubmit", prompt=f"일 {n}"))

    def test_closed(self):
        self.finish()
        self.hook(ev("SessionEnd"))
        self.assertEqual(self.until(lambda s: s["closed"])["closed"][0]["answer_in"], "app")


if __name__ == "__main__":
    unittest.main()
