"""자세히 보기(W35)의 자동 시험. 지어낸 기록만 쓴다."""
import json
import tempfile
import time
import unittest
from pathlib import Path

from tests.test_app import Running
from tests.test_recent import WRAP, line
from tests.test_rules import T0, ev
from tower import talk
from tower.server import COOKIE


def tool(at, name="Bash"):
    d = line("assistant", at)
    d["message"]["content"] = [{"type": "tool_use", "name": name, "input": {}}]
    return d


def write(folder, *lines, name="s1", raw=b""):
    f = Path(folder) / "C--project-x" / (name + ".jsonl")
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_bytes(b"\n".join(json.dumps(x, ensure_ascii=False, separators=(",", ":")).encode() for x in lines) + raw)
    return f


class Read(unittest.TestCase):
    def read(self, *lines, **kw):
        with tempfile.TemporaryDirectory() as t:
            return talk.read(write(t, *lines, **kw))

    def test_parts(self):
        """지시, 사이의 글과 작업, 물은 것과 답, 마지막 글로 나뉜다"""
        asked = {**line("user", T0 + 5, origin=None), "toolUseResult": {"answers": {"어디에?": "위"}}}
        got = self.read(line("user", T0, "<system-reminder>때</system-reminder>해 줘"), line("assistant", T0 + 1, "먼저 볼게요"), tool(T0 + 2), tool(T0 + 3, WRAP),
                        line("assistant", T0 + 4, "정할 것이 있어요"), asked, line("assistant", T0 + 6, "**했습니다**"), raw=b"\n{broken\n\xff\n[]")["items"]
        self.assertEqual([m["who"] for m in got], ["me", "mid", "ai", "ask", "ai"])
        self.assertEqual((got[0]["text"], got[1]["tools"], got[1]["texts"], got[2]["text"]), ("해 줘", 1, ["먼저 볼게요"], "정할 것이 있어요"))
        self.assertEqual((got[3]["text"], got[3]["answer"], got[4]["text"]), ("어디에?", "위", "**했습니다**"))

    def test_not_mine(self):
        """하위 작업의 말과 앱이 넣은 글은 빠지고, 예약과 다른 세션이 시작한 것은 표시만 한다"""
        auto = {"kind": "task-notification", "subkind": "scheduled-trigger"}
        got = self.read(line("user", T0, '<scheduled-task name="n">긴 안내', origin=auto), line("assistant", T0 + 1, "하위", isSidechain=True),
                        line("user", T0 + 2, "끼운 글", isMeta=True), line("user", T0 + 3, "끝", origin={"kind": "task-notification"}),
                        line("user", T0 + 4, "비밀 지시", origin={"kind": "peer"}, isMeta=True), line("assistant", T0 + 5, "함"))["items"]
        self.assertEqual([m["who"] for m in got], ["auto", "auto", "ai"])
        self.assertNotIn("비밀 지시", json.dumps(got, ensure_ascii=False))

    def test_mask_command_and_long(self):
        got = self.read(line("user", T0, "<command-message>h</command-message><command-name>/handoff</command-name><command-args>지금</command-args>"),
                        line("assistant", T0 + 1, "password=abcd1234efgh " + "가" * 30000))["items"]
        self.assertEqual(got[0]["text"], "/handoff 지금")
        self.assertNotIn("abcd1234efgh", got[1]["text"])
        self.assertLess(len(got[1]["text"]), 20100)
        many = self.read(*(line("user", T0 + n, str(n)) for n in range(40)))
        self.assertEqual((len(many["items"]), many["items"][0]["text"], many["more"]), (30, "10", True))


class Whole(Running):
    def ask(self, sid, **headers):
        code, out, _ = self.call("GET", "/talk?session=" + sid, **headers)
        return code, json.loads(out) if code == 200 else None

    def test_only_known(self):
        """화면에 나온 세션만, 화면의 쿠키가 있을 때만 준다. 기록 폴더 밖은 읽지 않는다"""
        page = {"Cookie": f"{COOKIE}={self.app.tokens['page']}"}
        folder = Path(self.tmp.name) / "talks"
        write(folder, line("user", T0, "해 줘"), line("assistant", T0 + 1, "함"))
        write(folder, line("user", T0, "남의 것"), name="s9")
        self.app.transcripts = folder
        self.assertEqual(self.ask("s1", **page)[0], 404)
        self.app.signal(json.dumps(ev("UserPromptSubmit", prompt="해 줘", cwd=str(self.root / "garden"))), time.time())
        code, got = self.ask("s1", **page)
        self.assertEqual((code, [m["text"] for m in got["items"]]), (200, ["해 줘", "함"]))
        self.assertEqual(self.app.view()["recent"][0]["jobs"][0]["sid"], "s1")
        self.assertEqual(self.ask("s1")[0], 403)
        for bad in ("s9", "", "..%2F..%2Fx", "*"):
            self.assertEqual(self.ask(bad, **page)[0], 404)
        self.app.transcripts = 3                 # 읽다 오류가 나도 서버는 그대로다
        self.assertEqual(self.ask("s1", **page)[0], 404)
        self.assertIsNone(talk.find(folder, "../s1"))


if __name__ == "__main__":
    unittest.main()
