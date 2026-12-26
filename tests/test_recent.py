"""최근 작업(W21)의 자동 시험. 지어낸 신호와 기록만 쓴다."""
import json
import os
import tempfile
import time
import unittest
from datetime import datetime, timezone
from pathlib import Path

from tests.test_app import Running
from tests.test_rules import T0, TT, WT, Base, done, ev, row
from tower import recent
from tower.rules import DAY

WRAP = "mcp__ccd_turn__wrap_up"


def line(kind, at, words="", recap=None, stop="end_turn", **kw):
    content = [{"type": "text", "text": words}] if words else []
    if recap:
        content.append({"type": "tool_use", "name": WRAP, "input": {"recap": recap}})
    d = {"type": kind, "timestamp": datetime.fromtimestamp(at, timezone.utc).isoformat().replace("+00:00", "Z"), "cwd": WT,
         "entrypoint": "claude-desktop", "message": {"role": kind, "content": content, "stop_reason": stop}, **kw}
    if kind == "user":
        d.setdefault("origin", {"kind": "human"})
    return d


class Hooks(Base):
    def rooms(self, now=T0 + 60, old=None):
        return recent.rooms(self.b.sessions, old or {}, now)

    def test_last_work(self):
        self.feed(ev("UserPromptSubmit", prompt="고쳐 줘", session_title="화면 고치기"), done(WRAP, {"recap": "화면을 고쳤습니다."}),
                  ev("Stop", last_assistant_message="긴 글"))
        self.feed(ev("UserPromptSubmit", sid="s2", cwd=TT, prompt="뭐야?"), ev("Stop", sid="s2", cwd=TT, last_assistant_message="**첫** [줄](a.md)\n둘째 줄"), at=T0 + 10)
        a, b = self.rooms()
        self.assertEqual((a["project"], a["jobs"][0]["text"]), ("time_tracker", "첫 줄"))
        self.assertEqual((b["project"], b["jobs"][0]["session"], b["jobs"][0]["text"], b["working"]),
                         ("workout_coach", "화면 고치기", "화면을 고쳤습니다.", False))

    def test_working_keeps_last(self):
        self.feed(ev("UserPromptSubmit", prompt="하나"), ev("Stop", last_assistant_message="하나 함"), ev("UserPromptSubmit", prompt="둘"))
        room = self.rooms()[0]
        self.assertEqual((room["working"], room["jobs"][0]["text"]), (True, "하나 함"))
        self.feed(ev("UserPromptSubmit", sid="s3", cwd=TT, prompt="새로"), at=T0 + 5)
        self.assertEqual(self.rooms()[0]["jobs"][0]["text"], "마지막 지시: 새로")

    def test_not_mine(self):
        """예약 작업, 다른 세션이 시킨 일, 명령줄, 7일이 지난 것은 빠진다. 앱이 보낸 글로 돈 차례의 짧은 말은 적지 않는다"""
        self.feed(ev("UserPromptSubmit", prompt='<scheduled-task name="a">할 일</scheduled-task>'), ev("Stop", last_assistant_message="예약 함"))
        self.feed(ev("UserPromptSubmit", sid="s2", prompt='<agent-message from="x">해'), ev("Stop", sid="s2", last_assistant_message="함"))
        self.feed(ev("UserPromptSubmit", sid="s3", prompt="명령줄"), ev("Stop", sid="s3", last_assistant_message="함"))
        self.b.agents([row("s3")], T0, T0, {"s3": {"entrypoint": "sdk-cli"}})
        self.assertEqual(self.rooms(), [])
        self.feed(ev("UserPromptSubmit", sid="s4", prompt="내 일"), ev("Stop", sid="s4", last_assistant_message="내 일 함"),
                  ev("UserPromptSubmit", sid="s4", prompt="<task-notification>끝"), ev("Stop", sid="s4", last_assistant_message="알림을 봤어요"))
        self.assertEqual([j["text"] for j in self.rooms()[0]["jobs"]], ["내 일 함"])
        self.assertEqual(self.rooms(T0 + 8 * DAY), [])

    def test_routines(self):
        """예약 작업은 이름마다 한 줄, 돈 때마다 하나. 최근 작업과 섞이지 않는다"""
        def run(sid, at, *more, name="【매일 24시】노트 정리"):
            self.feed(ev("UserPromptSubmit", sid=sid, session_title=name, prompt='<scheduled-task name="note" file="x">할 일'), *more, at=at)
        run("r1", T0, ev("Stop", sid="r1", last_assistant_message="첫날 정리함"))
        run("r2", T0 + DAY, done(WRAP, {"recap": "둘째 날 정리함"}, sid="r2"), ev("Stop", sid="r2"))
        run("r3", T0 + 2 * DAY)
        self.feed(ev("UserPromptSubmit", sid="r3b", prompt="내 일"), ev("Stop", sid="r3b", last_assistant_message="함"), at=T0 + 2 * DAY)
        room, = recent.routines(self.b.sessions, {}, T0 + 2 * DAY + 60)
        self.assertEqual((room["title"], room["when"], room["project"], room["working"]), ("노트 정리", "매일 24시", "workout_coach", True))
        self.assertEqual([j["text"] for j in room["jobs"]], ["지금 돌고 있어요", "둘째 날 정리함", "첫날 정리함"])
        self.assertEqual([j["text"] for r in self.rooms(T0 + 2 * DAY + 60) for j in r["jobs"]], ["함"])
        self.b.close("r3", T0 + 2 * DAY + 90)
        self.assertIn("끝낸 기록이 없어요", recent.routines(self.b.sessions, {}, T0 + 2 * DAY + 99)[0]["jobs"][0]["text"])
        self.assertEqual(len(recent.routines(self.b.sessions, {}, T0 + 7 * DAY + 60)[0]["jobs"]), 2)
        run("r4", T0, name="")
        self.assertEqual(recent.routines({"r4": self.b.sessions["r4"]}, {}, T0 + 9)[0]["title"], "note")

    def test_mask_and_scratch(self):
        for n, day in enumerate(("2026-12-19-e6ae75", "2026-12-21-f38a73")):
            self.feed(ev("UserPromptSubmit", sid=day, cwd="C:\\x\\scratch-" + day, prompt="메모"),
                      ev("Stop", sid=day, cwd="C:\\x\\scratch-" + day, last_assistant_message="password=abcd1234efgh 저장"), at=T0 + n)
        room, = self.rooms()
        self.assertEqual((room["project"], len(room["jobs"])), ("프로젝트 없음", 2))
        self.assertNotIn("abcd1234efgh", json.dumps(room, ensure_ascii=False))

    def test_later_one_wins(self):
        self.feed(ev("UserPromptSubmit", prompt="하나"), ev("Stop", last_assistant_message="훅에서 받은 것"))
        old = {"s1": {"name": "", "cwd": WT, "asked_at": T0 + 20, "last_prompt": "", "did": "꺼져 있을 때 한 것", "did_at": T0 + 30}}
        self.assertEqual(self.rooms(old=old)[0]["jobs"][0]["text"], "꺼져 있을 때 한 것")
        old["s1"]["did_at"] = T0 - 30
        self.assertEqual(self.rooms(old=old)[0]["jobs"][0]["text"], "훅에서 받은 것")


class Past(unittest.TestCase):
    def read(self, *lines, name="a", now=T0, raw=b""):
        with tempfile.TemporaryDirectory() as t:
            f = Path(t) / "C--project-x" / (name + ".jsonl")
            f.parent.mkdir()
            f.write_bytes(b"\n".join(json.dumps(x, ensure_ascii=False, separators=(",", ":")).encode() for x in lines) + raw)
            os.utime(f, (now, now))
            return recent.past(t, now, 0)

    def test_read(self):
        got = self.read({"type": "custom-title", "customTitle": "제목"}, line("user", T0 - 90, "해 줘"), line("assistant", T0 - 80, "먼저 볼게요", stop="tool_use"),
                        line("assistant", T0 - 70, recap="했습니다.", stop="tool_use"), line("assistant", T0 - 60, "긴 마무리"), raw=b"\n{broken\n\xff\xfe\n[]\n")["a"]
        self.assertEqual((got["name"], got["did"], got["last_prompt"], got["cwd"]), ("제목", "했습니다.", "해 줘", WT))
        self.assertAlmostEqual(got["did_at"], T0 - 70, 2)

    def test_unfinished_and_short(self):
        got = self.read(line("user", T0 - 90, "하나"), line("assistant", T0 - 80, recap="하나 함"), line("user", T0 - 70, "둘"),
                        line("assistant", T0 - 60, "둘을 보는 중", stop="tool_use"))["a"]
        self.assertEqual((got["did"], got["last_prompt"]), ("하나 함", "둘"))
        self.assertEqual(self.read(line("user", T0 - 90, "하나"), line("assistant", T0 - 80, "답\n더"))["a"]["did"], "답")

    def test_skip(self):
        auto = {"kind": "task-notification", "subkind": "scheduled-trigger"}
        got = self.read(line("user", T0 - 9, '<system-reminder>때</system-reminder><scheduled-task name="note" file="x">', origin=auto), line("assistant", T0 - 5, "함"))
        self.assertEqual((got["a"]["task"], got["a"]["did"], got["a"]["asked_at"]), ("note", "함", None))
        self.assertEqual((recent.rooms({}, got, T0), len(recent.routines({}, got, T0))), ([], 1))
        self.assertEqual(self.read(line("user", T0 - 9, "알림", origin={"kind": "task-notification"}), line("assistant", T0 - 5, "함")), {})
        self.assertEqual(self.read(line("user", T0 - 9, "해", entrypoint="sdk-cli"), line("assistant", T0 - 5, "함")), {})
        self.assertEqual(self.read(line("user", T0 - 8 * DAY, "해"), line("assistant", T0 - 8 * DAY, "함")), {})
        self.assertEqual(recent.past("C:/없는/폴더", T0), {})


class Whole(Running):
    def test_view_and_restart(self):
        """화면에 나가고, 껐다 켜도 남는다"""
        now = time.time()
        for e in (ev("UserPromptSubmit", prompt="해", cwd=str(self.root / "garden")), done(WRAP, {"recap": "심었습니다."}, cwd=str(self.root / "garden")),
                  ev("Stop", cwd=str(self.root / "garden"), last_assistant_message="글")):
            self.app.signal(json.dumps(e), now)
        self.assertEqual([(r["project"], r["jobs"][0]["text"]) for r in self.app.view()["recent"]], [("garden", "심었습니다.")])
        self.assertIn("garden", self.app.view()["logos"])
        self.down()
        self.boot()
        self.assertEqual(self.app.view()["recent"][0]["jobs"][0]["text"], "심었습니다.")

    def test_broken_history(self):
        """대화 기록을 읽다 오류가 나도 화면은 그대로 나온다"""
        self.app.transcripts = 3
        self.app._past()
        self.assertEqual(self.app.view()["recent"], [])


if __name__ == "__main__":
    unittest.main()
