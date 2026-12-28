"""전역 설정 넣기와 되돌리기의 자동 시험. 임시 폴더만 쓴다."""
import json
import os
import stat
import tempfile
import unittest
from pathlib import Path

from tower import docs, setup

OLD = {"model": "x", "hooks": {"Stop": [{"hooks": [{"type": "command", "command": "a", "timeout": 5}]}],
                               "PreToolUse": [{"matcher": "Bash", "hooks": [{"type": "command", "command": "b"}]}]}, "z": [1]}
RULES = "# 전역 규칙\r\n\r\n## 사용자 검토 사항 \r\n- 하나\r\n\r\n## 개발\r\n- 둘\r\n"


class Setup(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.home = Path(self.tmp.name)
        self.settings, self.rules = self.home / "settings.json", self.home / "CLAUDE.md"
        self.settings.write_bytes((json.dumps(OLD, indent=2) + "\n").encode())
        self.rules.write_bytes(RULES.encode("utf-8"))
        self.said = []

    def tearDown(self):
        self.tmp.cleanup()

    def run_(self, what, answer="y"):
        return setup.run(what, "TOKEN123", self.home, lambda _: answer, self.said.append)

    def test_round_trip(self):
        """WN8: 더해도 원래 것은 그대로고, 되돌리면 처음과 같다"""
        before = self.settings.read_bytes()
        self.assertEqual(self.run_("install"), 0)
        new = json.loads(self.settings.read_text(encoding="utf-8"))
        self.assertEqual(new["hooks"]["Stop"][0], OLD["hooks"]["Stop"][0])
        self.assertEqual(sum(len(v) for v in new["hooks"].values()), 2 + 12)
        self.assertNotIn("onFailure", json.dumps(new))
        text = self.rules.read_bytes().decode("utf-8")
        self.assertLess(text.index("- 하나"), text.index("## 결정을 물을 때"))
        self.assertLess(text.index("## 결정을 물을 때"), text.index("## 개발"))
        self.assertNotIn("TOKEN123", "\n".join(map(str, self.said)))
        self.assertTrue((self.home / "skills/kickoff/SKILL.md").exists())
        self.assertEqual(self.run_("uninstall"), 0)
        self.assertEqual((self.settings.read_bytes(), self.rules.read_bytes()), (before, RULES.encode("utf-8")))
        self.assertFalse((self.home / "skills/kickoff").exists())

    def test_files(self):
        """harness의 훅은 모두 되돌릴 때 알아보는 주소이고, 나눠 주는 결정 문서 양식은 관제탑이 읽는다"""
        made = [h for entries in setup.hooks("T").values() for e in entries for h in e["hooks"]]
        self.assertEqual({h["url"] for h in made}, setup.URLS)
        self.assertEqual({h["headers"]["X-Tower-Token"] for h in made}, {"T"})
        text = (setup.FILES / "decision.md").read_text(encoding="utf-8")
        form = text.split("```markdown\n")[1].split("```")[0].replace("<N>", "1")
        got = docs.parse(form)
        self.assertEqual((len(got["questions"]), len(got["assumptions"])), (1, 1))
        self.assertEqual((len(got["questions"][0]["options"]), got["questions"][0]["answerable"]), (2, True))

    def test_twice(self):
        self.run_("install")
        once = self.settings.read_bytes(), self.rules.read_bytes()
        self.run_("install")
        self.assertEqual((self.settings.read_bytes(), self.rules.read_bytes()), once)

    def test_no(self):
        self.assertEqual(self.run_("install", "n"), 1)
        self.assertEqual(sorted(p.name for p in self.home.iterdir()), ["CLAUDE.md", "settings.json"])

    def test_user_changes_stay(self):
        self.run_("install")
        s = json.loads(self.settings.read_text(encoding="utf-8"))
        s["hooks"]["Stop"].append({"hooks": [{"type": "command", "command": "나중에 더함"}]})
        self.settings.write_text(json.dumps(s), encoding="utf-8")
        self.run_("uninstall")
        left = json.loads(self.settings.read_text(encoding="utf-8"))["hooks"]
        self.assertEqual([e["hooks"][0]["command"] for e in left["Stop"]], ["a", "나중에 더함"])
        self.assertEqual(set(left), {"Stop", "PreToolUse"})

    def test_other_skill_and_broken(self):
        p = self.home / "skills/kickoff/SKILL.md"
        p.parent.mkdir(parents=True)
        p.write_text("다른 스킬", encoding="utf-8")
        self.run_("install")
        self.run_("uninstall")
        self.assertEqual(p.read_text(encoding="utf-8"), "다른 스킬")
        self.settings.write_text("{깨짐", encoding="utf-8")
        self.assertEqual(self.run_("install"), 1)
        self.assertEqual(self.settings.read_text(encoding="utf-8"), "{깨짐")

    def test_read_only_and_empty(self):
        """도중에 못 쓰면 훅은 바꾸지 않고 알린다. 빈 hooks가 있어도 달라졌다고 하지 않는다"""
        self.settings.write_text('{"hooks": {"Stop": []}}', encoding="utf-8")
        os.chmod(self.rules, stat.S_IREAD)
        try:
            self.assertEqual(self.run_("install"), 1)
        finally:
            os.chmod(self.rules, stat.S_IWRITE)
        self.assertEqual(self.settings.read_text(encoding="utf-8"), '{"hooks": {"Stop": []}}')
        self.assertIn("훅은 바꾸지 않았어요", self.said[-1])
        self.assertEqual((self.run_("install"), self.run_("uninstall")), (0, 0))


if __name__ == "__main__":
    unittest.main()
