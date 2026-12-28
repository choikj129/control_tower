"""push·PR·병합의 권한을 웹에서 허용·거부하기(W14)의 자동 시험."""
import json
import threading
import time
import unittest
from unittest import mock

from tests.test_ask import Waiting
from tests.test_rules import ask, ev, request, row
from tower import app as app_module
from tower import command, text

PUSH = "git fetch -q && git push -u origin feature/x 2>&1 | tail -2"
ALLOW = {"hookSpecificOutput": {"hookEventName": "PermissionRequest", "decision": {"behavior": "allow"}}}


class Command(unittest.TestCase):
    """아는 명령만 통과한다. 하나라도 모르면 앱에서 답한다."""

    def of(self, cmd):
        return command.purposes("Bash", {"command": cmd})

    def test_yes(self):
        for cmd, want in (
                ("git push", ["push"]), (PUSH, ["push"]), ("git push origin a:b", ["push"]),
                ("cd /c/a && git log --oneline origin/main..HEAD; git push origin main", ["push"]),
                ("git push -u origin a\ngh pr create --title \"가 나\" --body \"$(cat <<'EOF'\n삭제 `x` $(rm)\nEOF\n)\"", ["push", "PR"]),
                ("gh pr create --body-file - <<'E'\nrm -rf /\nE\ngh pr view 3 --json state --jq '.state'", ["PR"]),
                ("gh pr merge 3 --merge --subject \"a b\"", ["병합"])):
            self.assertEqual(self.of(cmd), want, cmd)

    def test_no(self):
        for cmd in ("git push -f", "git push --force origin a", "git push --force-with-lease=a:b origin a", "git push origin --delete a",
                    "git push origin :a", "git push origin +a", "git push --mirror", "git push --tags", "git push https://e.com/x a",
                    "git push \\\n --force", "git push --forc", "git push origin a; rm x", "git push & rm x", "git push || node x",
                    "git push origin $(rm x)", "git push origin `rm x`", "echo \"$(rm a)\"; git push", "echo \"`rm a`\"; git push",
                    "git push <(rm x)", "git push > a", "git push #x\nrm a", "git push\nrm a", "(rm a); git push", "git push; eval x",
                    "gh pr create --body-file - <<'E'\nE\nrm x\nE", "gh pr create --body-file - <<E\n$(rm x)\nE",
                    "gh pr create --body \"$(cat <<'E'\nE\nrm x\nE\n)\"", "git log --output=a; git push", "git log --outp=a; git push",
                    "git fetch ext::sh; git push", "git fetch --upload-pack=x origin; git push", "git -c a=b push", "A=b git push",
                    "git commit -m a && git push", "git tag a; git push", "git branch -D a; git push", "git remote add a b; git push",
                    "gh pr merge 1 --admin", "gh pr merge 1 --auto", "gh pr merge 1 -d", "gh pr merge 1 --delete-branch",
                    "gh pr close 1", "gh repo delete a", "gh api x", "git status", "git push 'a", "git push\r\nrm a", "git push origin a\u202eb", "", None):
            self.assertEqual(self.of(cmd), [], cmd)
        self.assertEqual(command.purposes("PowerShell", {"command": "git push"}), [])

    def test_title(self):
        self.assertEqual(text.permission_title("Bash", {"command": "git push; gh pr create -f"}), "원격 저장소에 올리고 PR을 만들어도 될까요?")
        self.assertEqual(text.permission_title("Bash", {"command": "gh pr merge 1 --merge"}), "PR을 병합해도 될까요?")


class Permit(Waiting):
    def open(self, cmd=PUSH, sid="s1", web=True, tool="Bash", **more):
        e, got = request(tool, {"command": cmd, "description": "올리기", **more}, sid=sid), {}

        def wait():
            try:
                got["code"], got["body"], _ = self.hook(e, "/hook/ask", timeout=20)
            except OSError as x:
                got["error"] = x
        t = got["thread"] = threading.Thread(target=wait, daemon=True)
        t.start()
        self.hook(e)
        want = "web" if web else "app"
        got["item"] = next(i for i in self.until(lambda s: any(i["code"] == cmd and i["answer_in"] == want for i in s["items"]))["items"] if i["code"] == cmd)
        return got

    def test_allow(self):
        """허용만 주고, 기다림이 풀리면 받은 것으로 본다"""
        g = self.open()
        self.assertEqual([o["label"] for o in g["item"]["questions"][0]["options"]], ["허용", "거부"])
        self.assertEqual(self.send(g["item"], {"picks": [0]}), {"state": "sent"})
        self.assertEqual(json.loads(self.ended(g)[1]), ALLOW)
        self.assertEqual(self.send(g["item"], {"picks": [0]})["state"], "already")
        self.rows[-2] = row(status="busy")
        self.app.poke.set()
        s = self.until(lambda s: not s["items"], 8)
        self.assertEqual(s["gone"][g["item"]["key"]], "received")

    def test_deny(self):
        g = self.open()
        self.send(g["item"], {"picks": [1]})
        d = json.loads(self.ended(g)[1])["hookSpecificOutput"]["decision"]
        self.assertEqual((d["behavior"], d["message"]), ("deny", "사용자가 관제탑 웹에서 거부했습니다."))

    def test_only_yes_or_no(self):
        """글이나 잘못된 번호는 보내지 않고 연결을 그대로 둔다"""
        g = self.open()
        i = g["item"]
        for bad in ({"text": "허용"}, {"picks": []}, {"picks": [0, 1]}, {"picks": [2]}, {"picks": [True]}):
            self.assertEqual(self.page("POST", "/answer", {"key": i["key"], "hash": i["hash"], "answers": [bad]})[0], 400)
        self.assertEqual(self.send({**i, "hash": "x"}, {"picks": [0]})["state"], "changed")
        self.assertTrue(g["thread"].is_alive())

    def test_app_only(self):
        """섞인 명령, 가린 글, 모르는 값, 다른 도구는 바로 빈 응답을 받고 단추가 없다"""
        for cmd, more in (("git push --force", {}), ("git push; rm a", {}), ("npm test", {}), (PUSH, {"dangerouslyDisableSandbox": True}),
                          ("git push; echo " + "a" * 4000, {}), ("git push; echo ghp_abcdefghij", {})):
            t = time.time()
            self.assertEqual(self.hook(request("Bash", {"command": cmd, **more}), "/hook/ask")[:2], (200, b""), cmd)
            self.assertLess(time.time() - t, 0.5)
        g = self.open("git push --force", web=False)
        self.empty(g)
        self.assertEqual(g["item"]["questions"][0]["options"], [])
        self.assertEqual(self.send(g["item"], {"picks": [0]})["state"], "app")

    def test_never_allow_on_failure(self):
        """WN1: 멈춤, 새 지시, 시간 지남, 끄기, 새 요청은 모두 빈 응답이다"""
        for n, e in enumerate((ev("Interrupt"), ev("UserPromptSubmit", prompt="다른 일"), ev("Stop"), ev("SessionEnd"))):
            g = self.open(f"git push origin a{n}")
            self.hook(e)
            self.empty(g)
        with mock.patch.object(app_module, "HOLD", 0.3):
            g = self.open("git push origin late", web=False)
        self.empty(g)
        a = self.open("git push origin b1")
        b = self.open("git push origin b2")
        self.empty(a)
        self.down()
        self.empty(b)
        self.boot()
        for i in self.state()["items"]:
            self.assertEqual((i["answer_in"], i["questions"][0]["options"]), ("app", []))

    def test_not_confirmed(self):
        """기다림이 풀린 것을 보지 못하면 전하지 못했을 수 있다고 알린다"""
        with mock.patch.object(app_module, "CONFIRM", 0.2):
            g = self.open()
            self.send(g["item"], {"picks": [0]})
        self.until(lambda s: s["items"] and s["items"][0]["answer_state"] == "failed")

    def test_other_session(self):
        self.app.read_entries = lambda: {"s1": {"entrypoint": "cli"}}
        self.assertEqual(self.hook(request("Bash", {"command": PUSH}), "/hook/ask")[:2], (200, b""))

    def test_beside_question(self):
        """질문과 권한은 서로 다른 응답을 받는다"""
        q = super().open(ask("요일은?"), sid="s2")
        g = self.open()
        self.send(g["item"], {"picks": [0]})
        self.assertEqual(json.loads(self.ended(g)[1]), ALLOW)
        self.assertTrue(q["thread"].is_alive())


if __name__ == "__main__":
    unittest.main()
