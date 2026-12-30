"""자료 규칙의 자동 시험. 시각과 입력을 정해 넣고 결과만 본다. 실행: python -X utf8 -m unittest"""
import unittest
from datetime import datetime

from tower import docs, notify, text
from tower.rules import DAY, Board, project_of

T0 = 1_800_000_000.0
WT = "C:\\project\\workout_coach"
TT = "C:\\project\\time_tracker"


def ev(name, sid="s1", cwd=WT, **kw):
    return {"hook_event_name": name, "session_id": sid, "cwd": cwd, **kw}


def ask(*questions, multi=False):
    return {"questions": [{"question": q, "header": "h", "multiSelect": multi,
                           "options": [{"label": "가 (Recommended)", "description": "a"}, {"label": "나", "description": "b"}]}
                          for q in questions]}


def request(tool, data, **kw):
    return ev("PermissionRequest", tool_name=tool, tool_input=data, **kw)


def done(tool, data, response=None, **kw):
    return ev("PostToolUse", tool_name=tool, tool_input=data, tool_response=response, **kw)


def row(sid="s1", status="busy", cwd=WT, name="이름", **kw):
    return {"sessionId": sid, "cwd": cwd, "status": status, "name": name, "kind": "interactive", **kw}


def doc(*questions, answer=""):
    out = "# 사용자 결정 대기\n\n## 질문\n\n"
    for no, title in questions:
        out += (f"### Q{no}. {title}\n- 상태: 대기 | 등급: 차단 | 생성: 2026-12-23 10:00\n- 배경: 배경 글\n- 제안: B. 둘째\n"
                f"- 선택지:\n  - A. 첫째\n  - B. 둘째\n- 근거: 까닭\n\n※ 답변:{answer}\n\n")
    return docs.parse(out + "## 가정 (검토 대기)\n\n### A1. 가정 하나\n- 상태: 검토 대기\n\n※ 검토:\n")


class Base(unittest.TestCase):
    def setUp(self):
        self.b = Board()

    def feed(self, *events, at=T0):
        out = []
        for n, e in enumerate(events):
            out = self.b.handle(e, at + n * 0.1)
        return out

    def kinds(self):
        return [i["kind"] for i in self.b.waiting()]


class Appear(Base):
    def test_each_kind(self):
        """W5: 다섯 종류가 모두 나온다"""
        self.feed(ev("UserPromptSubmit", prompt="해 줘"), request("Bash", {"command": "pytest -q"}))
        self.feed(request("AskUserQuestion", ask("요일?"), sid="s2", cwd=TT), at=T0 + 1)
        self.feed(ev("StopFailure", sid="s3", error="rate_limit"))
        self.feed(done("mcp__ccd_turn__wrap_up", {"recap": "r", "ask": "할까요?", "blocked": True}, sid="s4"), ev("Stop", sid="s4"))
        self.b.doc("C:\\project\\a\\docs\\decision.md", "a", doc((1, "정할 것")), T0)
        self.assertEqual(self.kinds(), ["permission", "question", "closing", "decision", "failure"])

    def test_without_app_tool(self):
        """WN7: 앱 내부 도구가 없어도 나머지는 나온다"""
        self.feed(ev("Stop", last_assistant_message="다 했어요. 이것도 할까요?"))
        self.assertEqual(self.kinds(), [])
        self.assertEqual([k for k, *_ in self.b.later(T0 + 1)], ["done"])

    def test_plan_and_tools(self):
        self.feed(done("mcp__ccd_turn__update_plan", {"items": [{"content": "하나", "status": "in_progress"}, {"content": "둘", "status": "pending"}]}))
        self.assertEqual(self.b.sessions["s1"]["step"], "하나")
        self.feed(done("mcp__ccd_turn__update_plan", {"advance": True}))
        self.assertEqual(self.b.sessions["s1"]["step"], "둘")

    def test_proposal_waits(self):
        """Q23, Q24: 답이 없어도 된다고 한 마무리 질문도 기다리는 일이고, 30분 뒤 알린다"""
        wrap = "mcp__ccd_turn__wrap_up"
        self.feed(done(wrap, {"recap": "r", "ask": "이것도 할까요?", "actions": [{"label": "하기"}, {"label": "나중에"}]}), ev("Stop"))
        self.assertEqual((self.kinds(), self.b.later(T0 + 1)), (["proposal"], []))
        self.assertEqual([len(self.b.due(T0 + n)) for n in (1790, 1810)], [0, 1])
        self.feed(ev("UserPromptSubmit", prompt="<task-notification>x</task-notification>"), ev("Stop", last_assistant_message="끝"), at=T0 + 9)
        self.assertEqual(self.kinds(), ["proposal"])          # 자동으로 돈 차례의 완료 보고에 밀리지 않는다
        self.feed(done(wrap, {"recap": "r", "ask": "할까요?", "blocked": True}, sid="s2"), ev("Stop", sid="s2"), at=T0 + 20)
        self.b.doc("C:\\project\\a\\docs\\decision.md", "a", doc((1, "정할 것")), T0)
        self.assertEqual(self.kinds(), ["closing", "proposal", "decision"])
        self.b.close("s1", T0 + 30)
        self.assertEqual([i["kind"] for i in self.b.closed()], ["proposal"])
        self.feed(ev("UserPromptSubmit", prompt="응 해 줘"), at=T0 + 40)
        self.assertEqual((self.b.closed(), self.kinds()), ([], ["closing", "decision"]))

    def test_second_stop_keeps_question(self):
        """응답 규칙 훅 때문에 Stop이 두 번 와도, 자동 알림으로 차례가 돌아도 남긴 질문은 그대로다"""
        self.feed(done("mcp__ccd_turn__wrap_up", {"recap": "r", "ask": "할까요?", "blocked": True}), ev("Stop"), ev("Stop"))
        self.feed(ev("UserPromptSubmit", prompt="<task-notification>x</task-notification>"), ev("Stop", last_assistant_message="끝"), at=T0 + 9)
        self.assertEqual(self.kinds(), ["closing"])


class Titles(Base):
    def test_titles(self):
        """W6: 번호나 도구 이름만 나오지 않는다"""
        cases = {
            ("Bash", "pytest -q"): "테스트를 실행해도 될까요?", ("Bash", "npm test"): "테스트를 실행해도 될까요?",
            ("PowerShell", ".\\gradlew.bat testDebug"): "테스트를 실행해도 될까요?", ("Bash", "npm run test -- a"): "테스트를 실행해도 될까요?",
            ("Bash", "git push origin main"): "원격 저장소에 올려도 될까요?", ("Bash", "cd a && git push"): "원격 저장소에 올려도 될까요?",
            ("Bash", "git -C a push"): "원격 저장소에 올려도 될까요?", ("Bash", "rm -rf a"): "파일을 지워도 될까요?",
            ("PowerShell", "Remove-Item a"): "파일을 지워도 될까요?", ("Bash", "cd a; del b"): "파일을 지워도 될까요?",
            ("Bash", "node x.js"): "명령을 실행해도 될까요?", ("Bash", "echo form "): "명령을 실행해도 될까요?",
        }
        for (tool, cmd), want in cases.items():
            self.assertEqual(text.permission_title(tool, {"command": cmd}), want, cmd)
        self.assertEqual(text.permission_title("Bash", {"command": "x", "description": "폴더 보기"}), "폴더 보기를 실행해도 될까요?")
        self.assertEqual(text.permission_title("Bash", {"command": "x", "description": "버전 확인"}), "버전 확인을 실행해도 될까요?")
        self.assertIn("a.py", text.permission_title("Edit", {"file_path": "C:\\x\\a.py"}))
        self.assertIn("a.py", text.permission_title("Write", {"file_path": "C:/x/a.py"}))
        self.assertEqual(text.permission_title("ExitPlanMode", {}), "이 계획대로 진행해도 될까요?")
        self.assertEqual(text.permission_title("mcp__slack__send", {}), "다른 앱의 기능을 써도 될까요?")
        self.assertEqual(text.permission_title("WebFetch", {"url": "x"}), "이 기능을 써도 될까요?")
        self.assertEqual(text.permission_code("WebFetch", {"url": "https://x"}), "https://x")

    def test_recommended(self):
        self.feed(request("AskUserQuestion", ask("요일?")))
        o = self.b.waiting()[0]["questions"][0]["options"]
        self.assertEqual([(x["label"], x["recommended"]) for x in o], [("가", True), ("나", False)])

    def test_failure_names(self):
        for error, want in (("rate_limit", "사용 한도"), ("server_error", "서버 오류"), ("billing_error", "로그인이나 결제"), ("xx", "오류로")):
            b = Board()
            b.handle(ev("StopFailure", error=error), T0)
            self.assertIn(want, b.waiting()[0]["title"])


class Order(Base):
    def test_order(self):
        """W7: 급함, 작업 도중, 남긴 질문, 결정, 실패. 같은 종류는 오래된 것부터"""
        self.feed(ev("StopFailure", sid="f", error="x"), at=T0)
        self.b.doc("C:\\project\\a\\docs\\decision.md", "a", doc((1, "정할 것")), T0 + 1)
        self.feed(done("mcp__ccd_turn__wrap_up", {"ask": "할까요?", "blocked": True}, sid="c"), ev("Stop", sid="c"), at=T0 + 2)
        self.feed(request("AskUserQuestion", ask("늦은 질문?"), sid="q"), at=T0 + 4)
        self.feed(request("Bash", {"command": "x"}, sid="p"), at=T0 + 3)
        self.assertEqual(self.kinds(), ["permission", "question", "closing", "decision", "failure"])
        fail = self.b.waiting()[-1]
        self.b._set(fail, urgent=1)
        self.assertEqual(self.kinds()[0], "failure")
        self.b._set(fail, urgent=0)
        self.assertEqual(self.kinds()[-1], "failure")


class Disappear(Base):
    def test_answered_in_app(self):
        q = ask("요일?")
        self.feed(request("AskUserQuestion", q), done("AskUserQuestion", {**q, "answers": {"요일?": "나"}}))
        i = next(iter(self.b.items.values()))
        self.assertEqual((i["state"], i["gone_why"], i["answered_in"]), ("gone", "answered", "app"))

    def test_web_answer(self):
        q = ask("요일?")
        self.feed(request("AskUserQuestion", q))
        i = self.b.waiting()[0]
        from tower.rules import digest
        i.update(answer_state="sent", sent_digest=digest({"요일?": "나"}), sent_at=T0)
        self.b.agents([row(status="busy")], T0 + 6, T0 + 6)
        self.assertEqual(i["state"], "waiting")
        self.feed(done("AskUserQuestion", {**q, "answers": {"요일?": "나"}}), at=T0 + 7)
        self.assertEqual((i["answer_state"], i["answered_in"]), ("received", "web"))

    def test_app_beats_web(self):
        q = ask("요일?")
        self.feed(request("AskUserQuestion", q))
        i = self.b.waiting()[0]
        i.update(answer_state="sent", sent_digest="x", sent_at=T0)
        self.feed(done("AskUserQuestion", {**q, "answers": {"요일?": "가"}}))
        self.assertEqual((i["answer_state"], i["answered_in"]), ("already", "app"))

    def test_permission_by_status(self):
        """권한 허락은 상태로 안다. 요청 직후 늦게 바뀐 상태로 잘못 지우지 않는다"""
        self.feed(request("Bash", {"command": "x"}))
        self.b.agents([row(status="busy")], T0 + 0.3, T0 + 0.8)
        self.assertEqual(self.kinds(), ["permission"])
        self.b.agents([row(status="waiting", waitingFor="permission prompt")], T0 + 3, T0 + 3.5)
        self.assertEqual(self.kinds(), ["permission"])
        self.b.agents([row(status="busy")], T0 + 6, T0 + 6.5)
        self.assertEqual(self.kinds(), [])

    def test_quick_permission(self):
        """기다리는 상태를 한 번도 못 봤어도 5초가 지나 일하고 있으면 지운다(10초 안)"""
        self.feed(request("Bash", {"command": "x"}))
        self.b.agents([row(status="busy")], T0 + 6, T0 + 6.5)
        self.assertEqual(self.kinds(), [])

    def test_two_permissions(self):
        self.feed(request("Bash", {"command": "x"}), request("Bash", {"command": "y"}), request("Bash", {"command": "y"}))
        self.b.agents([row(status="waiting")], T0 + 3, T0 + 3)
        self.assertEqual(len(self.b.waiting()), 2)

    def test_interrupt_and_prompt(self):
        self.feed(request("Bash", {"command": "x"}), ev("Interrupt", reason="permission_denied"))
        self.assertEqual(self.kinds(), [])
        self.feed(done("mcp__ccd_turn__wrap_up", {"ask": "할까요?", "blocked": True}), ev("Stop"), ev("UserPromptSubmit", prompt="응"))
        self.assertEqual(self.kinds(), [])

    def test_auto_prompt_keeps(self):
        self.feed(done("mcp__ccd_turn__wrap_up", {"ask": "할까요?", "blocked": True}), ev("Stop"))
        for p in ("<task-notification>", "<system-reminder>a</system-reminder>\n<side-sessions-event>", "<system-reminder>a</system-reminder>",
                  "The app was quit while you were working. Please continue from where you left off."):
            self.feed(ev("UserPromptSubmit", prompt=p))
            self.assertEqual(self.kinds(), ["closing"], p)
        self.feed(ev("UserPromptSubmit", prompt="<system-reminder>a</system-reminder>\n응 해 줘"))
        self.assertEqual(self.kinds(), [])
        self.assertEqual(self.b.sessions["s1"]["last_prompt"], "응 해 줘")

    def test_close_and_reopen(self):
        """W9: 닫힌 세션의 질문은 남고, 권한은 지운다. 같은 폴더의 같은 이름 세션이 다시 물으면 바뀐다"""
        self.b.agents([row(status="waiting", name="기록")], T0, T0)
        self.feed(request("AskUserQuestion", ask("요일?")), request("Bash", {"command": "x"}))
        self.feed(ev("SessionEnd"), at=T0 + 1)
        self.assertEqual(self.kinds(), [])
        self.assertEqual([i["kind"] for i in self.b.closed()], ["question"])
        self.b.agents([row(sid="s9", status="busy", name="기록")], T0 + 5, T0 + 5)
        self.assertEqual(len(self.b.closed()), 1)
        self.feed(request("AskUserQuestion", ask("요일?"), sid="s9"), at=T0 + 6)
        self.assertEqual((len(self.b.closed()), self.kinds()), (0, ["question"]))

    def test_missing_twice(self):
        self.b.agents([row()], T0, T0)
        self.feed(request("AskUserQuestion", ask("요일?")))
        self.b.agents([], T0 + 30, T0 + 30)
        self.assertEqual(self.kinds(), ["question"])
        self.b.agents([], T0 + 60, T0 + 60)
        self.assertEqual((self.kinds(), len(self.b.closed())), ([], 1))

    def test_leftover_expires(self):
        self.feed(request("AskUserQuestion", ask("요일?")), ev("SessionEnd"))
        self.b.sweep(T0 + 6 * DAY)
        self.assertEqual(len(self.b.closed()), 1)
        self.b.sweep(T0 + 8 * DAY)
        self.assertEqual(len(self.b.closed()), 0)
        self.assertEqual(len(self.b.sweep(T0 + 40 * DAY)[0]), 1)


class Unknown(Base):
    def test_unknown(self):
        """W13: 받은 훅 없이 기다리면 모름. 한 번만 보고 정하지 않는다"""
        r = [row(status="waiting", waitingFor="input needed")]
        self.b.agents(r, T0, T0)
        self.assertEqual(self.kinds(), [])
        self.b.agents(r, T0 + 3.5, T0 + 3.5)
        self.assertEqual(self.kinds(), ["unknown"])
        self.assertEqual(self.b.waiting()[0]["detail"]["waiting_for"], "선택 질문")
        self.b.agents(r, T0 + 7, T0 + 7)
        self.assertEqual(len(self.b.waiting()), 1)
        self.b.agents([row(status="busy")], T0 + 10, T0 + 10)
        self.assertEqual(self.kinds(), [])

    def test_known_replaces(self):
        r = [row(status="waiting")]
        self.b.agents(r, T0, T0)
        self.b.agents(r, T0 + 4, T0 + 4)
        self.feed(request("AskUserQuestion", ask("요일?")), at=T0 + 5)
        self.assertEqual(self.kinds(), ["question"])

    def test_three_failures(self):
        self.feed(request("AskUserQuestion", ask("요일?")))
        for n in range(3):
            self.assertFalse(self.b.unsure())
            self.b.agents_failed("시간 초과", T0 + n)
        self.assertTrue(self.b.unsure())
        self.assertEqual(self.kinds(), ["question"])
        self.b.agents([row(status="waiting")], T0 + 9, T0 + 9)
        self.assertFalse(self.b.unsure())

    def test_silent(self):
        e = {"s1": {"entrypoint": "claude-desktop"}}
        self.b.agents([row(status="busy")], T0, T0, e)
        self.b.agents([row(status="idle")], T0 + 30, T0 + 30, e)
        self.assertFalse(self.b.silent)
        self.b.agents([row(status="idle")], T0 + 60, T0 + 60, e)
        self.assertTrue(self.b.silent)
        self.feed(ev("UserPromptSubmit", prompt="a"), at=T0 + 70)
        self.assertFalse(self.b.silent)

    def test_not_silent_when_heard(self):
        e = {"s1": {"entrypoint": "claude-desktop"}}
        self.b.agents([row(status="busy")], T0, T0, e)
        self.feed(ev("Stop"), at=T0 + 20)
        for n in (30, 60, 90):
            self.b.agents([row(status="idle")], T0 + n, T0 + n, e)
        self.assertFalse(self.b.silent)

    def test_restart(self):
        """다시 켜면 이미 풀린 것은 지우고, 남은 질문은 앱에서만 답한다"""
        self.b.agents([row(status="waiting"), row(sid="s2", status="waiting")], T0, T0)
        self.feed(request("AskUserQuestion", ask("요일?")), request("AskUserQuestion", ask("색?"), sid="s2"))
        n = Board()
        n.restore([dict(s) for s in self.b.sessions.values()], [dict(i) for i in self.b.items.values()], T0 + 100)
        n.agents([row(status="waiting"), row(sid="s2", status="busy")], T0 + 101, T0 + 101)
        self.assertEqual([i["title"] for i in n.waiting()], ["요일?"])
        self.assertIn("다시 켜기 전", n.waiting()[0]["answer_why"])


class Merge(Base):
    PATH = WT + "\\docs\\decision.md"

    def write_doc(self, *qs, sid="s1", at=T0 + 1):
        read = self.feed(done("Edit", {"file_path": self.PATH}, sid=sid), at=at)
        self.assertEqual(read, [self.PATH])
        self.b.doc(self.PATH, "workout_coach", doc(*qs), at)

    def start(self):
        self.b.doc(self.PATH, "workout_coach", doc(), T0, first=True)
        self.feed(ev("UserPromptSubmit", prompt="해 줘"))

    def test_same_count(self):
        self.start()
        self.write_doc((1, "시작 요일"))
        self.feed(request("AskUserQuestion", ask("무슨 요일부터?")), at=T0 + 2)
        self.assertEqual(self.kinds(), ["question"])
        self.assertTrue(self.b.in_doc(self.b.waiting()[0]))
        self.feed(done("AskUserQuestion", ask("무슨 요일부터?")), at=T0 + 3)
        self.assertEqual(self.kinds(), [])       # 세션이 문서에 옮겨 적을 때까지 숨긴다
        self.feed(ev("Stop"), at=T0 + 9)
        self.assertEqual(self.kinds(), ["decision"])

    def test_answered_three(self):
        """창 하나로 물은 결정 셋에 답하면 셋으로 갈라져 나오지 않는다. 문서는 셸로 썼고 처음 시각은 틀렸다(2026-12-27에 실제로 있던 일)"""
        qs = ((1, "경력 사례 후보를 얼마나 자주 자동으로 만들지"), (2, "이력서에 있는 기존 회사 경력도 사례로 옮길지"), (3, "기획대로 노션과 예약 작업을 바꿀지"))
        asked = ask("개발 노트를 '기록'과 '사례'로 나누는 기획서를 썼습니다. 이대로 노션과 예약 작업을 바꿀까요?",
                    "경력 사례 후보를 얼마나 자주 자동으로 만들까요? 지금은 매월 1일에 이력서용 성과를 정리하는 예약 작업이 있습니다.",
                    "이력서와 포트폴리오에 있는 기존 회사 경력(큐 분산, DB 락 개선 등)도 사례로 옮길까요?")
        self.start()
        self.b.doc(self.PATH, "workout_coach", doc(*qs), T0 + 1)
        self.assertEqual({i["since"] for i in self.b.waiting()}, {T0 + 1})        # 적힌 시각이 아니라 본 때부터 센다
        self.feed(request("AskUserQuestion", asked), at=T0 + 20)
        self.assertEqual(self.kinds(), ["question"])
        self.feed(done("AskUserQuestion", asked), at=T0 + 100)
        self.b.agents([row(status="busy")], T0 + 110, T0 + 110)
        self.b.doc(self.PATH, "workout_coach", doc(*qs), T0 + 120)
        self.assertEqual(self.kinds(), [])
        self.b.doc(self.PATH, "workout_coach", doc(qs[1]), T0 + 130)              # 하나를 빠뜨리고 끝냈다
        self.feed(ev("Stop"), at=T0 + 140)
        self.assertEqual([i["title"] for i in self.b.waiting()], [qs[1][1]])

    def test_answered_then_lost(self):
        """답한 뒤 세션이 멈추거나 닫히거나 상태를 모르면 결정 항목을 다시 보인다"""
        for n, end in enumerate((lambda b, t: b.handle(ev("StopFailure", error="x"), t), lambda b, t: b.handle(ev("Interrupt"), t),
                                 lambda b, t: b.close("s1", t), lambda b, t: b.agents([row(status="idle")], t, t),
                                 lambda b, t: [b.agents_failed("x", t) for _ in range(3)])):
            self.b = Board()
            self.start()
            self.write_doc((1, "시작 요일"))
            self.feed(request("AskUserQuestion", ask("무슨 요일부터?")), at=T0 + 2)
            self.feed(done("AskUserQuestion", ask("무슨 요일부터?")), at=T0 + 3)
            self.assertNotIn("decision", self.kinds(), n)
            end(self.b, T0 + 60)
            self.assertIn("decision", self.kinds(), n)

    def test_other_count(self):
        self.start()
        self.write_doc((1, "시작 요일"), (2, "묶는 기준"))
        self.feed(request("AskUserQuestion", ask("무슨 요일부터?")), at=T0 + 2)
        self.assertEqual(self.kinds(), ["question", "decision", "decision"])

    def test_number_or_title(self):
        self.start()
        self.write_doc((1, "시작 요일"), (12, "묶는 기준"))
        self.feed(request("AskUserQuestion", ask("Q12는 어떻게 할까요?")), at=T0 + 2)
        self.assertEqual([(i["kind"], i["doc_no"]) for i in self.b.waiting()], [("question", ""), ("decision", "1")])

    def test_other_session(self):
        self.start()
        self.feed(ev("UserPromptSubmit", sid="s2", prompt="x"))
        self.write_doc((1, "시작 요일"), sid="s2")
        self.feed(request("AskUserQuestion", ask("무슨 요일부터?")), at=T0 + 2)
        self.assertEqual(self.kinds(), ["question", "decision"])


class MergeByText(Base):
    """편집 도구가 아닌 길로 쓴 결정 문서. 움직이는 세션이 하나면 그 세션으로 보고, 여럿이면 질문 글로 가린다"""
    DOC = "C:\\project\\workout_coach\\docs\\decision.md"

    def both(self, title, question, project="workout_coach"):
        self.feed(ev("UserPromptSubmit", prompt="해 줘"), ev("UserPromptSubmit", sid="s2", prompt="다른 일"))
        self.b.doc(self.DOC, project, doc((25, title)), T0 + 1)
        self.feed(request("AskUserQuestion", ask(question)), at=T0 + 2)
        return self.kinds()

    def test_same(self):
        self.assertEqual(self.both("마무리 질문에 웹에서 답하면 세션에 어떻게 전할지", "마무리 질문에 웹에서 답하면 그 답을 세션에 어떻게 전할까요? 설명이 이어진다."), ["question"])
        self.assertEqual([i["kind"] for i in self.b.due(T0 + 1900)], ["question"])        # 결정과 창의 질문을 한 번에 알린다

    def test_other(self):
        self.assertEqual(self.both("마무리 질문에 웹에서 답하면 세션에 어떻게 전할지", "마무리 질문의 말풍선은 얼마나 넓힐까요?"), ["question", "decision"])

    def test_other_project(self):
        self.assertEqual(self.both("시작 요일을 무엇으로 정할지", "시작 요일을 무엇으로 정할까요?", "a"), ["question", "decision"])

    def test_only_session(self):
        """문서 제목과 창의 글이 달라도 합치고, 답하면 둘 다 사라진다(2026-12-28에 실제로 있던 일)"""
        qs = ((28, "브리핑이 큰 거래를 작다고 쓰는 문제를 고친 뒤 1단계를 닫을지"), (29, "국내 장 시작 전 브리핑을 PC를 늦게 켠 날에도 만들지"))
        asked = ask("오늘 첫 국내 브리핑이 계열사 거래의 비중이 작다고 썼습니다. 1단계를 어떻게 마무리할까요?",
                    "국내 브리핑은 07:30에 만들고, 09:30까지 켠 날만 보충합니다. 어떻게 할까요?")
        self.feed(ev("UserPromptSubmit", sid="s2", prompt="x"), ev("Stop", sid="s2"), at=T0 - 100)       # 쉬는 세션은 세지 않는다
        self.feed(ev("UserPromptSubmit", prompt="해 줘"))
        self.b.doc(self.DOC, "workout_coach", doc(*qs), T0 + 11)
        self.feed(request("AskUserQuestion", asked), at=T0 + 19)
        self.assertEqual([i["kind"] for i in self.b.due(T0 + 1900)], ["question"])
        self.feed(done("AskUserQuestion", asked), at=T0 + 2000)
        self.assertEqual(self.kinds(), [])
        self.b.doc(self.DOC, "workout_coach", doc(*qs, (30, "새로 정할 것")), T0 + 2010)                  # 옮겨 적기 전에 하나를 더 묻는다
        self.feed(request("AskUserQuestion", ask("이건 어떻게 할까요?")), at=T0 + 2020)
        self.assertEqual(self.kinds(), ["question"])
        self.feed(ev("Stop"), at=T0 + 2100)
        self.assertEqual(self.kinds(), ["decision"] * 3)                                                # 끝까지 옮기지 않으면 다시 보인다

    def test_seen_late(self):
        """문서는 5초마다 읽어서 창이 뜬 뒤에 볼 수도 있다"""
        self.feed(ev("UserPromptSubmit", prompt="해 줘"), request("AskUserQuestion", ask("어떻게 할까요?")))
        self.b.doc(self.DOC, "workout_coach", doc((1, "시작 요일")), T0 + 4)
        self.assertEqual(self.kinds(), ["question"])


class Kids(Base):
    """W49: 세션이 띄운 Claude 실행"""
    def rows(self, outer):
        return [(s["id"], [k["id"] for k in kids], moved) for s, kids, moved in self.b.working(outer)]

    def test_under_main(self):
        self.feed(ev("UserPromptSubmit", prompt="실험해 줘"), ev("Stop"))                   # 메인은 쉬고 하위만 돈다
        self.feed(ev("UserPromptSubmit", sid="k1", cwd="C:\\tmp\\w1", prompt="x"), at=T0 + 10)
        self.feed(ev("UserPromptSubmit", sid="k2", cwd="C:\\tmp\\w2", prompt="x"), at=T0 + 20)
        self.feed(ev("UserPromptSubmit", sid="s2", cwd=TT, prompt="x"), at=T0 + 15)
        outer = {"k1": "s1", "k2": "s1"}
        self.assertEqual(self.rows(outer), [("s1", ["k2", "k1"], T0 + 20), ("s2", [], T0 + 15)])
        self.assertEqual([r[0] for r in self.rows({})], ["k2", "s2", "k1"])                 # 모르면 따로 보인다
        self.feed(ev("UserPromptSubmit", sid="s3", prompt="x"), at=T0 + 30)                 # 같은 프로젝트의 다른 세션도 따로 보인다(W51)
        self.assertEqual(self.rows(outer), [("s3", [], T0 + 30), ("s1", ["k2", "k1"], T0 + 20), ("s2", [], T0 + 15)])
        self.b.close("s1", T0 + 40)
        self.assertEqual([r[0] for r in self.rows(outer)], ["s3", "k2", "s2", "k1"])        # 메인이 닫히면 따로 보인다
        self.feed(ev("SessionEnd", sid="k1"), ev("SessionEnd", sid="k2"), at=T0 + 50)
        self.assertEqual([r[0] for r in self.rows(outer)], ["s3", "s2"])


class Notify(Base):
    def test_thirty_minutes(self):
        """W10"""
        self.feed(request("AskUserQuestion", ask("요일을 정할까요?")))
        self.assertEqual(self.b.due(T0 + 1799), [])
        due = self.b.due(T0 + 1801)
        self.assertEqual(notify.words(due), ("선택 질문: workout_coach", "요일을 정할까요?"))
        self.b.notified(due, T0 + 1801)
        self.assertEqual(self.b.due(T0 + 9000), [])

    def test_answered_before(self):
        q = ask("요일?")
        self.feed(request("AskUserQuestion", q))
        self.feed(done("AskUserQuestion", q), at=T0 + 1798)
        self.assertEqual(self.b.due(T0 + 1900), [])

    def test_group(self):
        self.feed(request("AskUserQuestion", ask("a?")), request("Bash", {"command": "x"}, sid="s2", cwd=TT),
                  request("Bash", {"command": "y"}, sid="s2", cwd=TT))
        self.assertEqual(notify.words(self.b.due(T0 + 1830))[0], "답을 기다리는 일 3건")

    def test_decision(self):
        """결정 문서의 질문도 관제탑이 알린다(Q28)"""
        self.b.doc("C:\\project\\a\\docs\\decision.md", "a", doc((1, "정할 것")), T0)
        self.assertEqual(notify.words(self.b.due(T0 + 1830)), ("작업을 막는 결정: a", "Q1 정할 것"))

    def test_merged_once(self):
        m = Merge()
        m.b = self.b
        m.start()
        m.write_doc((1, "시작 요일"))
        self.feed(request("AskUserQuestion", ask("무슨 요일부터?")), at=T0 + 2)
        self.assertEqual([i["kind"] for i in self.b.due(T0 + 1900)], ["question"])

    def test_words(self):
        """질문이 여럿이면 몇 건 더 있는지, 비밀값은 가려서"""
        self.feed(request("AskUserQuestion", ask("password=hunter2 맞나요?", "둘째?", "셋째?")))
        title, body = notify.words(self.b.due(T0 + 1830))
        self.assertTrue(body.endswith(" 외 2건"))
        self.assertNotIn("hunter2", body)
        for n in range(12):
            self.feed(request("AskUserQuestion", ask("가" * 900), sid=f"x{n}"))
        title, body = notify.words(self.b.due(T0 + 1830))
        self.assertEqual(title, "답을 기다리는 일 13건")
        self.assertLess(len(body.encode("utf-8")), 4096)       # 넘으면 ntfy가 첨부 파일로 바꾼다

    def test_restart_not_again(self):
        self.feed(request("AskUserQuestion", ask("a?")))
        self.b.notified(self.b.due(T0 + 1810), T0 + 1810)
        n = Board()
        n.restore([dict(s) for s in self.b.sessions.values()], [dict(i) for i in self.b.items.values()], T0 + 1900)
        self.assertEqual(n.due(T0 + 2000), [])

    def test_restart_old(self):
        self.feed(request("AskUserQuestion", ask("a?")))
        n = Board()
        n.restore([dict(s) for s in self.b.sessions.values()], [dict(i) for i in self.b.items.values()], T0 + 4000)
        self.assertEqual(n.due(T0 + 4001), [])

    def test_failed(self):
        self.feed(request("AskUserQuestion", ask("a?")))
        self.b.not_notified(self.b.due(T0 + 1801))
        self.assertEqual(self.b.due(T0 + 1900), [])

    def test_later_not_told(self):
        self.feed(ev("Stop", last_assistant_message="끝"))
        self.assertEqual(self.b.due(T0 + 1900), [])


class Docs(Base):
    def test_fields(self):
        q = doc((3, "정할 것"))["questions"][0]
        self.assertEqual((q["no"], q["background"], q["answerable"]), ("3", "배경 글", True))
        self.assertEqual([(o["label"], o["recommended"]) for o in q["options"]], [("첫째", False), ("둘째", True)])

    def test_answered(self):
        self.assertEqual(doc((1, "a"), answer=" A로 해 줘")["questions"], [])
        self.assertEqual(doc((1, "a"), answer="\nA로 해 줘")["questions"], [])

    def test_old_heading_and_crlf(self):
        d = docs.parse("## Q7. 옛 양식\r\n\r\n설명\r\n\r\n※ 답변:\r\n")
        self.assertEqual([q["no"] for q in d["questions"]], ["7"])

    def test_unreadable(self):
        with self.assertRaises(docs.Unreadable):
            docs.parse("# 확인할 것\n- 이것\n")

    def test_code_fence(self):
        self.assertEqual(docs.parse("## 질문\n```\n### Q1. 예시\n※ 답변:\n```\n")["questions"], [])

    def test_gone_when_answered(self):
        p = "C:\\project\\a\\docs\\decision.md"
        self.b.doc(p, "a", doc((1, "x"), (2, "y")), T0)
        self.b.doc(p, "a", doc((2, "y")), T0 + 5)
        self.assertEqual([i["doc_no"] for i in self.b.waiting()], ["2"])
        self.b.doc(p, "a", None, T0 + 6, error="읽지 못함")
        self.assertEqual(len(self.b.waiting()), 1)
        self.assertEqual(self.b.later(T0)[-1][0], "unreadable")


class Secrets(unittest.TestCase):
    def test_mask(self):
        for s in ("sk-abcdefghij", "ghp_abcdefghij", "github_pat_abcdefgh", "AKIAABCDEFGHIJ", "eyJabcdef.ghi", "Bearer abcdefg",
                  "password=hunter2", 'api_key: "zzz999"', "TOKEN=qwerty", "secret=xx1"):
            out = text.mask({"a": [s]})["a"][0]
            self.assertIn("(가림)", out, s)
            for part in ("abcdef", "hunter2", "zzz999", "qwerty", "xx1", "ABCDEFGH"):
                self.assertNotIn(part, out, s)
        self.assertNotIn("abc", text.mask("-----BEGIN RSA PRIVATE KEY-----\nabc\n-----END RSA PRIVATE KEY-----"))
        self.assertEqual(text.mask("보통 글"), "보통 글")

    def test_mask_more(self):
        for s in ('password="my zq9 pass"', "xoxb-1-zq9zq9zq9", "AIzazq9zq9zq9", "glpat-zq9zq9zq9", "sk_live_zq9zq9zq9", "Authorization: Basic zq9==",
                  "https://me:zq9@host/x", "tool --password zq9", "비밀번호: zq9", 'x PASSWORD="zq9 잘린', 'x="1" PASSWORD="첫 줄\nzq9 줄"\n끝', "aws_secret_access_key = zq9", '{\\"token\\": \\"a zq9\\"}'):
            self.assertNotIn("zq9", text.mask(s), s)
        for s in ("비밀번호: 어떻게 할까요?", "https://host:8780/a@b", "a@b.c", "토큰을 어디에 둘까요?", "--token 옵션을 넣을까요?"):
            self.assertEqual(text.mask(s), s)

    def test_mask_before_cut(self):
        """긴 글을 잘라도 비밀값이 남지 않는다"""
        self.assertNotIn("zq9", str(self._after(ev("UserPromptSubmit", prompt="가" * 60 + ' password="zq9' + "a" * 90 + '"'))))
        b = Board()
        b.handle(done("mcp__ccd_turn__wrap_up", {"recap": "r", "ask": "a?", "blocked": True}), T0)
        b.handle(ev("Stop", last_assistant_message="-----BEGIN PRIVATE KEY-----\n" + "zq9" * 2000 + "\n-----END PRIVATE KEY-----\n끝"), T0)
        self.assertEqual([i["kind"] for i in b.waiting()], ["closing"])
        self.assertNotIn("zq9", str(b.items))

    @staticmethod
    def _after(e):
        b = Board()
        b.handle(e, T0)
        return b.sessions

    def test_app_only_words(self):
        for s in ("플레이 스토어에 올릴까요?", "메시지를 보낼까요?", "카드로 살까요?", "폴더를 비울까요?",
                  "테이블을 날릴까요?", "rm -rf build 할까요?", "비우기", "초대장 보내기", "사도 될까요?", "외부로 내보낼까요?", "밖으로 내보내기",
                  "DB를 비워 두고 시작", "장바구니를 비워 놓을까요?", "메시지를 보내 볼까요?", "보내 드릴까요?"):
            self.assertTrue(text.app_only(s), s)
        for s in ("어떤 순서로 보일까요?", "시작 요일은?", "내보낸 파일을 어디에 둘까요?", "버전을 올릴까요?", "복사도 될까요?", "검사도 돼요?",
                  "7살까지", "화살까지", "CSV로 내보낼까요?", "준비우선",
                  "원격에 올릴까요?", "원격 저장소에 push할까요?", "깃허브에 올릴까요?", "푸시까지 할까요?", "PR을 만들고 합칠까요?",
                  "Pull  Request", "main에 merge", "하나 머지할까요?", "병합할까요?"):
            self.assertEqual(text.app_only(s), "", s)

    def test_not_app_only(self):
        """W20: 하자는 뜻이 아닌 말은 막지 않고, 비슷하게 생긴 진짜 질문은 막는다"""
        for s in ("나머지 화면을 그릴까요?", "1단계(리서치, 주문 기능 없음) 구현을 시작합니다.", "push 없이 커밋만", "파일은 삭제하지 않고 옮기기",
                  "로그인할 때 창 없이 켤까요?", "dropdown으로 고르기", "결제는 하지 않음", "배포 없이 push만", "강제 push는 하지 않음",
                  "1단계에 주문 기능은 없다.", "주문 기능은 없습니다. 조건은 직접 고릅니다.", "push는 하지 않는다."):
            self.assertEqual(text.app_only(s), "", s)
        for s in ("나머지를 삭제할까요?", "주문할까요?", "주문 기능 없음. 대신 바로 결제할까요?", "확인 없이 배포",
                  "백업 없이 삭제", "배포 없이는 끝나지 않아요", "삭제하지 않을까요?", "삭제 금지를 풀까요?", "로그인 정보를 바꿀까요?", "배포하지 않으면 안 돼요",
                  "주문 기능 없음 설정을 풀까요?", "배포 없는 방식 말고 다르게", "삭제하지 않음을 해제",
                  "배포하지 않는다면 안 돼요", "주문이 없다면 주문할까요?", "주문 기능은 없다. 바로 결제할까요?"):
            self.assertTrue(text.app_only(s), s)
        self.assertTrue(text.app_only("올릴까요?", "배포", "없음"))

    def test_money_talk(self):
        """W20: 돈 이야기여도 돈이 나가지 않으면 막지 않고, 나갈 수 있으면 막는다"""
        for s in ("후보·알림·주문안이 길게 쌓여 무엇부터 봐야 할지 찾기 어렵다", "2단계 화면(모의 주문, 전략)을 시안대로 확정할까요?",
                  "모의주문 단계에 비밀 화면을 둘까요?", "종목을 나눠 담는 주문안을 만듭니다", "API 요금 기준 약 $5.5", "연결 제안을 언제 보일까요?",
                  "연결제안", "주요 금액이 맞나요?", "결제 버튼 색을 바꿀까요?", "주문 내역 화면부터 그릴까요?", "무료 요금제로 시작", "테스트 결제로 확인",
                  "주문하기 버튼을 아래로"):
            self.assertEqual(text.app_only(s), "", s)
        for s in ("주문할까요?", "실제 주문할까요?", "주문 기능을 켤까요?", "주문안을 승인할까요?", "주문안대로 살까요?", "모의 주문을 실거래로 바꿀까요?",
                  "모의 주문 말고 주문할까요?", "실제 주문 화면을 열까요?", "미국 유료 10년치 추가", "유료 요금제로 올릴까요?", "카드 결제", "자동결제 등록",
                  "정기구독을 연장할까요?", "주문 안 하면 손해예요. 할까요?", "주문안을 만들고 바로 주문하기", "요금이 나갑니다", "Payment 진행",
                  "모의 주문 화면을 고치고 결제할까요?"):
            self.assertEqual(text.app_only(s), "돈이 드는 일", s)
        self.assertTrue(text.app_only("주문 기능을 어떻게 할까요?", "켜기", "끄기"))
        self.assertTrue(text.app_only("모의 주문 다음은?", "실계좌로 바꾸기"))
        self.assertTrue(text.app_only("주문안을 배포할까요?"))
        self.assertEqual(text.app_only("2단계 모의 주문을 병합할까요?", "병합하고 관제탑 다시 켜기"), "")
        self.assertEqual(text.app_only("비슷한 화면은 합치거나 없애고 전체 구조부터 다시 짠다"), "")
        for s in ("화면 기록을 없앨까요?", "메뉴를 없애고 자료를 삭제", "탭을 삭제할까요?", "계정을 없앨까요?", "자료를 없앨까요?"):
            self.assertTrue(text.app_only(s), s)

    def test_home_folder(self):
        """WN4: 홈 폴더에서 연 세션의 이름으로 계정 이름이 나가지 않는다"""
        self.assertEqual(project_of("C:\\Users\\Someone"), "홈 폴더")
        self.assertEqual(project_of("D:\\work\\app"), "app")

    def test_day_only(self):
        """W10: 날짜만 적힌 새 결정도 30분을 기다린다"""
        self.b = Board()
        now = datetime(2027, 1, 15, 15, 0).timestamp()
        for day in ("2027-01-15", "2027-01-10"):
            parsed = docs.parse(f"## 질문\n### Q{day[-2:]}. 정할 것\n- 상태: 대기 | 생성: {day}\n\n※ 답변:\n")
            self.b.doc(f"{WT}\\{day}\\decision.md", "workout_coach", parsed, now)
        self.assertEqual(self.b.due(now + 1700), [])
        self.assertEqual(len(self.b.due(now + 1801)), 2)

    def test_items_are_masked(self):
        b = Board()
        b.handle(request("Bash", {"command": "curl -H 'Authorization: Bearer abcdefg'", "description": "x"}), T0)
        b.handle(request("AskUserQuestion", ask("password=hunter2 맞나요?"), sid="s2"), T0)
        b.handle(ev("UserPromptSubmit", sid="s3", prompt="token=qwerty 써"), T0)
        b.handle(ev("Stop", sid="s4", last_assistant_message="password=hunter2"), T0)
        b.handle(ev("StopFailure", sid="s5", error="x", last_assistant_message="token=qwerty"), T0)
        s = str(b.items) + str(b.sessions)
        for x in ("abcdefg", "hunter2", "qwerty"):
            self.assertNotIn(x, s)


class AppOnly(unittest.TestCase):
    def test_words(self):
        for s in ("push하고 배포할까요", "병합한 뒤 브랜치를 삭제할까요", "강제 푸시", "강제로 push", "git push --force", "git push -f", "배 포", "구독할까요", "API키 바꾸기", "파일을 지울까요", "RESET --HARD"):
            self.assertTrue(text.app_only("x", s), s)
        for s in ("한 주의 시작 요일", "print 함수", "프로젝트 폴더", "색을 고를까요"):
            self.assertFalse(text.app_only(s), s)


if __name__ == "__main__":
    unittest.main()
