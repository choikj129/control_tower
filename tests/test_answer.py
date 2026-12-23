"""웹에서 답하기의 자동 시험. 결정 문서는 임시 폴더의 지어낸 문서만 쓴다."""
import json
import os
import stat
import unittest
from unittest import mock

from tests.test_app import Running
from tower import answer

TEXT = """# 사용자 결정 대기

## 질문

### Q3. 내보낸 파일을 어디에 둘까요?
- 상태: 대기 | 등급: 차단 | 생성: 2026-12-22 10:00
- 배경: 저장할 곳이 필요해요
- 제안: A. 찾기 쉬워요
- 선택지:
  - A. 문서 폴더
  - B. 프로젝트 폴더

※ 답변:

### Q4. 다른 질문
- 상태: 대기

※ 답변:

## 가정 (검토 대기)
"""


class Doc(Running):
    def setUp(self):
        super().setUp()
        self.file = self.root / "workout_coach" / "docs" / "decision.md"
        self.file.parent.mkdir(parents=True)
        self.write(TEXT)

    def write(self, text, raw=None):
        self.file.write_bytes(raw or text.encode("utf-8"))
        self.app.look_docs()

    def item(self, no="3"):
        return next(i for i in self.state()["items"] if i["doc_no"] == no)

    def send(self, given, item=None, **kw):
        i = item or self.item()
        code, body, _ = self.page("POST", "/answer", {"key": i["key"], "hash": i["hash"], "answers": given}, **kw)
        return json.loads(body) if code == 200 else code

    def test_pick(self):
        """W16: 답 줄만 바뀌고 목록에서 사라진다"""
        i = self.item()
        self.assertEqual(self.send([{"picks": [1]}]), {"state": "saved"})
        self.assertEqual(self.file.read_bytes().decode("utf-8"), TEXT.replace("※ 답변:\n\n### Q4", "※ 답변: B. 프로젝트 폴더\n\n### Q4"))
        s = self.state()
        self.assertEqual([x["doc_no"] for x in s["items"]], ["4"])
        self.assertEqual(s["gone"][i["key"]], "saved")
        self.assertEqual(self.app.board.items[i["key"]]["answered_in"], "web")
        self.assertEqual(self.send([{"picks": [1]}], i)["state"], "already")
        self.assertEqual(os.listdir(self.file.parent), ["decision.md"])

    def test_crlf_bom_and_newlines(self):
        raw = b"\xef\xbb\xbf" + TEXT.replace("\n", "\r\n").encode("utf-8")
        self.write("", raw)
        self.assertEqual(self.send([{"text": "첫 줄\n## 질문\n### Q9. 가짜"}])["state"], "saved")
        want = raw.replace("※ 답변:\r\n\r\n### Q4".encode(), "※ 답변: 첫 줄 ## 질문 ### Q9. 가짜\r\n\r\n### Q4".encode())
        self.assertEqual(self.file.read_bytes(), want)
        self.assertEqual([x["doc_no"] for x in self.state()["items"]], ["4"])

    def test_changed(self):
        """W18: 보고 있던 질문과 다르면 쓰지 않는다. 목록이 아직 옛 것이어도 문서를 다시 본다"""
        i = self.item()
        changed = TEXT.replace("- 배경: 저장할 곳이 필요해요", "- 배경: 바뀐 배경")
        self.file.write_bytes(changed.encode("utf-8"))
        with mock.patch.object(self.app, "look_docs"):
            self.assertEqual(self.send([{"picks": [0]}], i)["state"], "save_failed")
        self.app.look_docs()
        self.assertEqual(self.send([{"picks": [0]}], i)["state"], "changed")
        self.assertEqual(self.file.read_bytes(), changed.encode("utf-8"))

    def test_answered_meanwhile(self):
        i = self.item()
        done = TEXT.replace("※ 답변:\n\n### Q4", "※ 답변: 먼저 답함\n\n### Q4").encode("utf-8")
        self.file.write_bytes(done)
        self.assertIn(self.send([{"picks": [0]}], i)["state"], ("save_failed", "already"))
        self.assertEqual(self.file.read_bytes(), done)

    def test_changed_while_writing(self):
        """쓰는 사이 다른 줄이 바뀌면 처음부터 다시 해서 둘 다 남는다"""
        real, other, n = type(self.file).write_bytes, TEXT.replace("다른 질문", "바뀐 질문").encode("utf-8"), []

        def write(path, data):
            real(path, data)
            if path.suffix == ".tmp" and not n:
                n.append(1)
                real(self.file, other)
        with mock.patch.object(type(self.file), "write_bytes", write):
            self.assertEqual(self.send([{"picks": [0]}])["state"], "saved")
        self.assertEqual(self.file.read_bytes(), other.replace("※ 답변:\n\n### Q4".encode(), "※ 답변: A. 문서 폴더\n\n### Q4".encode()))

    def test_read_only(self):
        os.chmod(self.file, stat.S_IREAD)
        try:
            r = self.send([{"picks": [0]}])
            self.assertEqual((r["state"], self.file.read_bytes()), ("save_failed", TEXT.encode("utf-8")))
            self.assertIn("읽기 전용", r["why"])
            self.assertEqual(os.listdir(self.file.parent), ["decision.md"])
        finally:
            os.chmod(self.file, stat.S_IWRITE)
        self.assertEqual(self.send([{"picks": [0]}])["state"], "saved")

    def test_app_only(self):
        """W20: 앱에서만 승인할 일은 화면을 거치지 않고 보내도 막힌다"""
        self.write(TEXT.replace("- 배경: 저장할 곳이 필요해요", "- 배경: git push 할까요"))
        i = self.item()
        self.assertEqual(i["answer_in"], "app")
        self.assertEqual(self.send([{"picks": [0]}])["state"], "app")
        self.assertEqual(self.send([{"text": "좋아. 그리고 푸시해 줘"}], self.item("4"))["state"], "app_only")
        self.assertNotIn("푸시", self.file.read_text(encoding="utf-8"))

    def test_bad_answers(self):
        for bad in ([], None, [{}], [{"picks": []}], [{"picks": [2]}], [{"picks": [-1]}], [{"picks": [0, 1]}], [{"picks": [True]}],
                    [{"picks": ["0"]}], [{"text": "  "}], [{"text": "x" * 4001}], [{"picks": [0], "text": "x"}], [{"picks": [0]}] * 2, ["A"]):
            self.assertEqual(self.send(bad), 400, bad)
        self.assertEqual(self.send([{"picks": [0]}], Origin="https://evil.example"), 403)
        self.assertEqual(self.send([{"picks": [0]}], Cookie="tower=" + self.app.tokens["hook"]), 403)
        self.assertEqual(self.file.read_bytes(), TEXT.encode("utf-8"))

    def test_not_an_answer(self):
        """답으로 읽히지 않는 글은 쓰지 않는다"""
        for x in ("-", "---"):
            self.assertEqual(self.send([{"text": x}])["state"], "save_failed")
        self.assertEqual(self.file.read_bytes(), TEXT.encode("utf-8"))

    def test_bom_before_question(self):
        raw = b"\xef\xbb\xbf" + "### Q3. 정할 것\n- 상태: 대기\n\n※ 답변:\n".encode("utf-8")
        self.write("", raw)
        self.assertEqual(self.send([{"text": "좋아"}])["state"], "saved")
        self.assertEqual(self.file.read_bytes(), raw.replace("※ 답변:".encode(), "※ 답변: 좋아".encode()))

    def test_same_number_twice(self):
        self.write(TEXT.replace("### Q4.", "### Q3."))
        self.assertEqual(self.item()["answer_in"], "app")
        i = self.app.board.items[self.item()["key"]]
        with self.assertRaises(answer.NotSaved):
            answer.save_to_doc(self.file, "3", i["content"], [0])


if __name__ == "__main__":
    unittest.main()
