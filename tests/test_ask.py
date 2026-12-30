"""선택 질문에 웹에서 답하기(W15, W18~W20)의 자동 시험. 답을 기다리는 훅은 실제 연결로 띄운다."""
import json
import socket
import shutil
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

from tests.test_app import Running
from tests.test_rules import ask, done, ev, request, row
from tower import app as app_module

THREE = {"questions": [
    {"question": "이동 방법은?", "header": "이동", "multiSelect": False, "options": [{"label": "기차", "description": ""}, {"label": "버스 (Recommended)", "description": ""}]},
    {"question": "챙길 물건은?", "header": "물건", "multiSelect": True, "options": [{"label": x, "description": ""} for x in ("우산", "카메라", "책")]},
    {"question": "요일은?", "header": "요일", "multiSelect": False, "options": [{"label": "금", "description": ""}, {"label": "토", "description": ""}]}],
    "metadata": {"source": "x"}}


class Waiting(Running):
    """질문 창 하나가 답을 기다리는 모습. 실제 앱처럼 기록 훅과 답을 기다리는 훅을 함께 보낸다."""

    def setUp(self):
        super().setUp()
        self.entry.update({s: {"entrypoint": "claude-desktop"} for s in ("s1", "s2")})
        self.rows += [row(status="waiting"), row("s2", status="waiting")]

    def open(self, data=None, sid="s1", web=True):
        e, got = request("AskUserQuestion", data or ask("요일은?"), sid=sid), {}

        def wait():
            try:
                got["code"], got["body"], _ = self.hook(e, "/hook/ask", timeout=20)
            except OSError as x:
                got["error"] = x
        t = got["thread"] = threading.Thread(target=wait, daemon=True)
        t.start()
        self.hook(e)
        if web:
            want = e["tool_input"]["questions"][0]["question"]
            got["item"] = next(i for i in self.until(lambda s: any(self.mine(i, want) for i in s["items"]))["items"] if self.mine(i, want))
        return got

    @staticmethod
    def mine(i, want):
        return i["title"] == want and i["answer_in"] == "web"

    def send(self, item, *given):
        return json.loads(self.page("POST", "/answer", {"key": item["key"], "hash": item["hash"], "answers": list(given)})[1])

    def ended(self, got, seconds=3):
        got["thread"].join(seconds)
        self.assertFalse(got["thread"].is_alive(), "연결이 끝나지 않음")
        return got["code"], got["body"]

    def empty(self, got):
        self.assertEqual(self.ended(got), (200, b""))


class Answer(Waiting):
    def test_three(self):
        """W15, W19: 하나, 여러 개, 직접 쓰기가 원본 이름 그대로 가고, 받은 것이 확인된다"""
        g = self.open(THREE)
        self.assertEqual(self.send(g["item"], {"picks": [1]}, {"picks": [2, 0]}, {"text": "토요일은 빼고"}), {"state": "sent"})
        code, body = self.ended(g)
        said = {"이동 방법은?": "버스 (Recommended)", "챙길 물건은?": "우산, 책", "요일은?": "토요일은 빼고"}
        self.assertEqual(json.loads(body), {"hookSpecificOutput": {"hookEventName": "PermissionRequest", "decision": {
            "behavior": "allow", "updatedInput": {**THREE, "answers": said}}}})
        self.assertEqual(self.state()["items"][0]["answer_state"], "sent")
        self.hook(done("AskUserQuestion", {**THREE, "answers": said}, {"questions": THREE["questions"], "answers": said}))
        s = self.until(lambda s: not s["items"])
        self.assertEqual(s["gone"][g["item"]["key"]], "received")
        self.assertEqual(self.app.board.items[g["item"]["key"]]["answered_in"], "web")

    def test_window_not_ready(self):
        """모두 답하지 않으면 보내지 않는다"""
        g = self.open(THREE)
        i = g["item"]
        self.assertEqual(self.page("POST", "/answer", {"key": i["key"], "hash": i["hash"], "answers": [{"picks": [0]}]})[0], 400)
        self.assertTrue(g["thread"].is_alive())

    def test_app_first(self):
        """앱에서 먼저 답하면 빈 응답으로 놓아주고, 웹의 답은 보내지 않는다"""
        g = self.open()
        self.hook(done("AskUserQuestion", {**ask("요일은?"), "answers": {"요일은?": "나"}}))
        self.empty(g)
        self.assertEqual(self.send(g["item"], {"picks": [0]})["state"], "already")
        self.assertEqual(self.app.board.items[g["item"]["key"]]["answered_in"], "app")

    def test_both(self):
        """W18: 웹에서 보냈지만 앱의 답이 적용됐으면 앱에서 답한 것이다"""
        g = self.open()
        self.assertEqual(self.send(g["item"], {"picks": [0]})["state"], "sent")
        self.assertEqual(self.send(g["item"], {"picks": [1]})["state"], "already")
        self.hook(done("AskUserQuestion", {**ask("요일은?"), "answers": {"요일은?": "나"}}))
        s = self.until(lambda s: not s["items"])
        self.assertEqual(s["gone"][g["item"]["key"]], "already")

    def test_at_once(self):
        """동시에 여러 번 보내도 한 번만 전한다"""
        g, out = self.open(), []
        ts = [threading.Thread(target=lambda n=n: out.append(self.send(g["item"], {"picks": [n % 2]})["state"])) for n in range(8)]
        [t.start() for t in ts]
        [t.join() for t in ts]
        self.assertEqual(sorted(out), ["already"] * 7 + ["sent"])

    def test_changed(self):
        g = self.open()
        self.assertEqual(self.send({**g["item"], "hash": "x"}, {"picks": [0]})["state"], "changed")
        self.assertTrue(g["thread"].is_alive())

    def test_not_confirmed(self):
        """W19: 받았다는 신호가 없으면 전하지 못한 것으로 보이고 목록에 남는다. 늦게 오면 받음이 된다"""
        with mock.patch.object(app_module, "CONFIRM", 0.2):
            g = self.open()
            self.send(g["item"], {"picks": [1]})
        s = self.until(lambda s: s["items"] and s["items"][0]["answer_state"] == "failed")
        self.assertEqual(self.send(s["items"][0], {"picks": [0]})["state"], "already")
        self.hook(done("AskUserQuestion", {**ask("요일은?"), "answers": {"요일은?": "나"}}))
        self.assertEqual(self.until(lambda s: not s["items"])["gone"][g["item"]["key"]], "received")

    def test_secret(self):
        """WN5: 화면에는 가린 글이, 세션에는 원본이 간다. 파일에는 원본도 답도 남지 않는다"""
        data = ask("확인할 값은 Bearer zq9hiddenvalue 인가요?")
        g = self.open(data, web=False)
        i = self.until(lambda s: s["items"] and s["items"][0]["answer_in"] == "web")["items"][0]
        self.assertNotIn("zq9", json.dumps(i))
        self.send(i, {"text": "zq9answer"})
        self.assertIn("zq9hiddenvalue", self.ended(g)[1].decode("utf-8"))
        self.down()
        for f in (self.app.data).iterdir():
            if f.is_file():
                self.assertNotIn(b"zq9", f.read_bytes(), f.name)
        self.boot()


class LetGo(Waiting):
    def test_other_ends(self):
        """멈춤, 새 지시, 세션 닫힘이면 빈 응답으로 놓아준다"""
        for e in (ev("Interrupt"), ev("UserPromptSubmit", prompt="다른 일"), ev("Stop"), ev("SessionEnd")):
            g = self.open(ask(f"{e['hook_event_name']}?"))
            self.hook(e)
            self.empty(g)
        i = {**g["item"]}
        self.assertEqual(self.send(i, {"picks": [0]})["state"], "app")

    def test_too_long(self):
        with mock.patch.object(app_module, "HOLD", 0.3):
            g = self.open()
        self.empty(g)
        i = self.state()["items"][0]
        self.assertEqual((i["answer_in"], i["why"]), ("app", "오래 기다려서 이제 앱에서만 답할 수 있어요"))
        self.assertEqual(self.send(i, {"picks": [0]})["state"], "app")

    def test_new_question(self):
        """같은 세션에서는 새 질문만 붙잡고, 다른 세션은 그대로 둔다"""
        other, a = self.open(ask("다른 세션?"), sid="s2"), self.open(ask("하나?"))
        b = self.open(ask("둘?"))
        self.empty(a)
        self.assertTrue(b["thread"].is_alive() and other["thread"].is_alive())
        self.assertEqual(self.send(b["item"], {"picks": [0]})["state"], "sent")
        self.assertEqual(self.send(other["item"], {"picks": [0]})["state"], "sent")

    def test_turn_off(self):
        """WN1: 끄면 모두 빈 응답을 받고, 다시 켜면 앱에서만 답한다"""
        a, b = self.open(), self.open(sid="s2")
        self.down()
        self.empty(a)
        self.empty(b)
        self.boot()
        for i in self.state()["items"]:
            self.assertEqual((i["answer_in"], i["why"]), ("app", "관제탑을 다시 켜기 전에 온 질문이라 앱에서만 답할 수 있어요"))

    def test_cut(self):
        """훅의 연결이 끊기면 앱에서만 답하게 바꾼다"""
        raw = json.dumps(request("AskUserQuestion", ask("요일은?"))).encode()
        c = socket.create_connection(("127.0.0.1", self.app.port))
        c.sendall((f"POST /hook/ask HTTP/1.1\r\nHost: 127.0.0.1:{self.app.port}\r\nX-Tower-Token: {self.app.tokens['hook']}\r\n"
                   f"Content-Length: {len(raw)}\r\n\r\n").encode() + raw)
        self.until(lambda s: s["items"] and s["items"][0]["answer_in"] == "web")
        c.close()
        self.until(lambda s: s["items"] and s["items"][0]["answer_in"] == "app")
        self.assertEqual(self.app.held, {})


class NotHeld(Waiting):
    def now(self, data, sid="s1", **kw):
        t = time.time()
        code, body, _ = self.hook({**request("AskUserQuestion", data, sid=sid), **kw}, "/hook/ask")
        self.assertEqual((code, body), (200, b""))
        self.assertLess(time.time() - t, 0.5)
        self.assertEqual(self.app.held, {})

    def test_other_sessions(self):
        """WN2: 데스크톱 앱 세션이 아니면 바로 빈 응답을 준다"""
        for entry in ({}, {"s1": {"entrypoint": "cli"}}, {"s1": {"entrypoint": None}}):
            self.app.read_entries = lambda e=entry: e
            self.now(ask("a?"))

        def broken():
            raise OSError
        self.app.read_entries = broken
        self.now(ask("a?"))

    def test_shapes(self):
        for data in (ask("a?", "a?"), ask(), {}, {"questions": None}, {"questions": ["x"]}, {"questions": [{"question": ""}]},
                     {"questions": [{"question": "a?", "options": [{}]}]}, None):
            self.now(data)
        self.now(ask("a?"), tool_name="Bash")
        self.now(ask("a?"), hook_event_name="PreToolUse")
        for raw in (b"", b"[]", b"{broken"):
            self.assertEqual(self.hook(raw, "/hook/ask")[:2], (200, b""))

    def test_app_only(self):
        """W20: 앱에서만 승인할 일은 질문, 머리말, 선택지, 설명 어디에 있어도 붙잡지 않는다"""
        for word in ("강제 push 할까요?", "배포할까요?", "결제할까요?", "계정을 만들까요?", "파일을 지울까요?"):
            self.now(ask(word))
        for part in ("header", "label", "description"):
            data = ask("할까요?")
            q = data["questions"][0]
            (q if part == "header" else q["options"][1])[part] = "스토어에 배포"
            self.now(data)
        self.hook(request("AskUserQuestion", data))
        i = self.until(lambda s: s["items"])["items"][0]
        self.assertEqual((i["answer_in"], i["why"]), ("app", "밖으로 내보내는 일은 앱에서만 답할 수 있어요"))
        self.assertEqual(self.send(i, {"picks": [0]})["state"], "app")

    def test_push_on_web(self):
        """W20: push·PR·merge를 묻는 창은 웹에서 답하고, 직접 쓴 답에 있어도 전한다"""
        g = self.open(ask("main에 push하고 PR을 병합할까요?"))
        self.assertEqual(self.send(g["item"], {"text": "좋아, 푸시하고 머지해"})["state"], "sent")

    def test_money_talk_on_web(self):
        """W20: 주문안 같은 화면 이야기는 웹에서 답하고, 실제로 주문하라는 답은 전하지 않는다"""
        data = ask("지금 화면에서 가장 불편한 점은 무엇인가요?")
        data["questions"][0]["options"][0]["description"] = "후보·알림·주문안이 길게 쌓여 무엇부터 봐야 할지 찾기 어렵다"
        data["questions"][0]["options"][1]["description"] = "비슷한 화면은 합치거나 없애고 전체 구조부터 다시 짠다"
        g = self.open(data)
        self.assertEqual(self.send(g["item"], {"text": "좋아, 바로 주문해"})["state"], "app_only")
        self.assertEqual(self.send(g["item"], {"text": "주문안이 너무 길어"})["state"], "sent")

    def test_app_only_typed(self):
        g = self.open()
        self.assertEqual(self.send(g["item"], {"text": "좋아, 배포도 해"})["state"], "app_only")
        self.assertTrue(g["thread"].is_alive())
        self.assertEqual(self.send(g["item"], {"text": "좋아"})["state"], "sent")

    def test_app_only_in_doc(self):
        """합쳐진 결정이 앱에서만 승인할 일이면 창의 질문도 웹에서 답하지 못한다"""
        f = self.root / "workout_coach" / "docs" / "decision.md"
        f.parent.mkdir(parents=True)
        self.app.look_docs()
        self.hook(ev("UserPromptSubmit", prompt="해 줘", cwd=str(f.parents[1])))
        f.write_text("## 질문\n### Q1. 정할 것\n- 상태: 대기\n- 배경: 배포까지 함\n\n※ 답변:\n", encoding="utf-8")
        self.hook(done("Write", {"file_path": str(f)}))
        self.until(lambda s: s["items"])
        g = self.open(ask("Q1 이렇게 할까요?"), web=False)
        self.empty(g)
        i = next(i for i in self.state()["items"] if i["kind"] == "question")
        self.assertEqual((i["answer_in"], i["why"]), ("app", "밖으로 내보내는 일은 앱에서만 답할 수 있어요"))

    def test_risky_doc_other_ways(self):
        """W20: 합쳐지지 않아도 문서의 위험한 결정을 묻는 것일 수 있으면 웹에서 답하지 못한다"""
        f = self.root / "workout_coach" / "docs" / "decision.md"
        f.parent.mkdir(parents=True)
        risky = "## 질문\n### Q1. 저장소 처리\n- 상태: 대기\n- 배경: 배포까지 함\n\n※ 답변:\n"
        two = risky + "### Q2. 다른 것\n- 상태: 대기\n\n※ 답변:\n"
        write, talk = done("Write", {"file_path": str(f)}), ev("UserPromptSubmit", prompt="해 줘")
        auto = ev("UserPromptSubmit", prompt="<task-notification>x</task-notification>")
        for name, text, events in (("앞 차례에 올림", risky, (talk, write, ev("Stop"), talk)), ("자동 글이 끼어듦", risky, (talk, write, auto)),
                                   ("질문 수가 다름", two, (talk, write)), ("명령으로 문서를 씀", risky, (talk,))):
            f.unlink(missing_ok=True)
            self.app.look_docs()
            f.write_text(text, encoding="utf-8")
            for e in events:
                self.hook(e)
            g = self.open(ask(f"{name}, 제안대로 할까요?"), web=False)
            i = self.until(lambda s: [i for i in s["items"] if i["title"].startswith(name)])["items"]
            i = next(x for x in i if x["title"].startswith(name))
            self.assertEqual(self.send(i, {"picks": [0]})["state"], "app", name)
            self.empty(g)
        self.assertNotIn("sent", [i["answer_state"] for i in self.app.board.items.values()])

    def test_risky_doc_of_others(self):
        """같은 프로젝트면 다른 세션이 올린 위험한 결정이 있어도 막는다. 다른 프로젝트는 막지 않는다"""
        f = self.root / "workout_coach" / "docs" / "decision.md"
        f.parent.mkdir(parents=True)
        self.app.look_docs()
        self.hook(ev("UserPromptSubmit", sid="s2", prompt="해 줘"))
        f.write_text("## 질문\n### Q1. 저장소 처리\n- 상태: 대기\n- 배경: 배포까지 함\n\n※ 답변:\n", encoding="utf-8")
        self.hook(done("Write", {"file_path": str(f)}, sid="s2"))
        self.until(lambda s: s["items"])
        self.empty(self.open(ask("요일은?"), web=False))
        self.entry["s3"] = {"entrypoint": "claude-desktop"}
        self.rows.append(row("s3", status="waiting", cwd="C:\\project\\time_tracker"))
        e = request("AskUserQuestion", ask("색은?"), sid="s3", cwd="C:\\project\\time_tracker")
        self.app.look_agents()
        self.hook(ev("UserPromptSubmit", sid="s3", prompt="해 줘", cwd=e["cwd"]))
        t = threading.Thread(target=lambda: self.hook(e, "/hook/ask", timeout=20), daemon=True)
        t.start()
        i = next(i for i in self.until(lambda s: any(i["title"] == "색은?" and i["answer_in"] == "web" for i in s["items"]))["items"]
                 if i["title"] == "색은?")
        self.assertEqual(self.send(i, {"picks": [0]})["state"], "sent")
        t.join(3)

    def test_risky_doc_in_folder(self):
        """W20: worktree의 문서, 여러 프로젝트를 다루는 세션, 창이 뜬 뒤에 쓴 문서, 읽지 못하는 문서"""
        risky = "## 질문\n### Q1. 저장소 처리\n- 상태: 대기\n- 배경: 배포까지 함\n\n※ 답변:\n"
        tree = self.root / "workout_coach" / ".claude" / "worktrees" / "x"
        (tree / "docs").mkdir(parents=True)
        doc_ = tree / "docs" / "decision.md"

        def asked(title, cwd, before=None, after=None):
            sid = "t" + str(len(self.entry))
            self.entry[sid] = {"entrypoint": "claude-desktop"}
            self.rows.append(row(sid, status="waiting", cwd=str(cwd)))
            e, got = request("AskUserQuestion", ask(title), sid=sid, cwd=str(cwd)), []
            if before:
                before(sid)
            self.hook(ev("UserPromptSubmit", sid=sid, prompt="해 줘", cwd=str(cwd)))
            t = threading.Thread(target=lambda: got.append(self.hook(e, "/hook/ask", timeout=20)[1]), daemon=True)
            t.start()
            i = next(i for i in self.until(lambda s: any(i["title"] == title for i in s["items"]))["items"] if i["title"] == title)
            if after:
                i = next(i for i in self.until(lambda s: any(i["title"] == title and i["answer_in"] == "web" for i in s["items"]))["items"] if i["title"] == title)
                after()
            self.assertEqual(self.send(i, {"picks": [0]})["state"], "app", title)
            t.join(3)
            self.assertEqual(got, [b""], title)
        asked("나중에 씀?", tree, after=lambda: doc_.write_text(risky, encoding="utf-8"))
        asked("작업 폴더?", tree)
        doc_.write_text("양식이 다른 글", encoding="utf-8")
        asked("못 읽음?", tree)
        doc_.unlink()
        main = self.root / "workout_coach" / "docs" / "decision.md"
        main.parent.mkdir()
        main.write_text(risky, encoding="utf-8")
        self.app.look_docs()
        asked("위 폴더에서?", self.root)
        asked("다른 폴더에서 고침?", self.root / "time_tracker",
              before=lambda sid: self.hook(done("Edit", {"file_path": str(main)}, sid=sid, cwd=str(self.root / "time_tracker"))))

    def test_risky_doc_in_other_tree(self):
        """W20: 다른 세션이 worktree에 올린 위험한 결정. 프로젝트 폴더 밖의 worktree와 반대 방향도 본다"""
        risky = "## 질문\n### Q1. 저장소 처리\n- 상태: 대기\n- 배경: 배포까지 함\n\n※ 답변:\n"
        main, far = self.root / "workout_coach", self.root.parent / (self.root.name + "_far")
        self.addCleanup(shutil.rmtree, far, True)
        meta = main / ".git" / "worktrees" / "far"
        for d in (meta, main / ".claude" / "worktrees" / "in" / "docs", far / "docs", main / "docs", self.root / "time_tracker"):
            d.mkdir(parents=True)
        (meta / "gitdir").write_text(f"{far.as_posix()}/.git\n", encoding="utf-8")
        (meta / "commondir").write_text("../..\n", encoding="utf-8")
        (far / ".git").write_text(f"gitdir: {meta.as_posix()}\n", encoding="utf-8")

        def sent(title, cwd):
            sid = "t" + str(len(self.entry))
            self.entry[sid] = {"entrypoint": "claude-desktop"}
            self.rows.append(row(sid, status="waiting", cwd=str(cwd)))
            self.hook(ev("UserPromptSubmit", sid=sid, prompt="해 줘", cwd=str(cwd)))
            e = request("AskUserQuestion", ask(title), sid=sid, cwd=str(cwd))
            t = threading.Thread(target=lambda: self.hook(e, "/hook/ask", timeout=20), daemon=True)
            t.start()
            find = lambda s: [i for i in s["items"] if i["title"] == title and (i["answer_in"] == "web" or not t.is_alive())]
            state = self.send(find(self.until(find))[0], {"picks": [0]})["state"]
            t.join(3)
            return state
        for n, (tree, cwds) in enumerate(((main / ".claude" / "worktrees" / "in", (main, self.root, self.root.parent, far)), (far, (main, self.root, main / "src")),
                                          (main, (far, far / "src")))):
            f = tree / "docs" / "decision.md"
            f.write_text(risky, encoding="utf-8")
            for m, cwd in enumerate(cwds):
                self.assertEqual(sent(f"{n}-{m} 제안대로 할까요?", cwd), "app", (tree, cwd))
                if tree != main:
                    items = self.state()["items"]        # 어디 때문인지 이유에 적혀 있거나 그 결정이 목록에 보인다(W50)
                    why = next(i["why"] for i in items if i["title"].startswith(f"{n}-{m} "))
                    self.assertTrue(str(Path("docs", "decision.md")) in why or str(f) in [i["doc_path"] for i in items], why)
            self.assertEqual(sent(f"{n} 다른 프로젝트?", self.root / "time_tracker"), "sent")
            f.unlink()
            self.app.look_docs()
        self.assertEqual(sent("이제 없음?", main), "sent")

    def test_edited_is_kept(self):
        """W20: 관제탑을 다시 켜도 세션이 고친 결정 문서를 기억한다"""
        f = self.root / "elsewhere" / "deep" / "docs" / "decision.md"
        f.parent.mkdir(parents=True)
        self.hook(done("Write", {"file_path": str(f)}))
        self.until(lambda s: self.app.board.sessions.get("s1", {}).get("edited"))
        self.app.look_agents()
        saved = {s["id"]: s for s in self.app.store.load()[0]}
        self.assertEqual(list(saved["s1"]["edited"]), [str(f).lower()])

    def test_half_letter(self):
        """되돌려 줄 수 없는 반쪽 글자가 있으면 붙잡지 않는다"""
        self.now(ask("\ud83d?"))

    def test_alive(self):
        """연결이 살아 있으면 상태 목록이 비어도 닫힌 것으로 보지 않는다"""
        g = self.open()
        self.rows.clear()
        for _ in range(3):
            self.app.look_agents()
        self.assertEqual(self.send(g["item"], {"picks": [0]})["state"], "sent")

    def test_access(self):
        e = request("AskUserQuestion", ask("a?"))
        self.assertEqual(self.call("POST", "/hook/ask", e)[0], 403)
        self.assertEqual(self.call("POST", "/hook/ask", e, X_Tower_Token=self.app.tokens["page"])[0], 403)
        self.assertEqual(self.hook(e, "/hook/ask", Origin="https://evil.example")[0], 403)


if __name__ == "__main__":
    unittest.main()
