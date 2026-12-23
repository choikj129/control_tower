"""로그인할 때 켜기(W31)의 자동 시험. 임시 폴더와 빈 포트만 쓴다."""
import socket
import subprocess
import tempfile
import unittest
from pathlib import Path

from tower import autostart


class Autostart(unittest.TestCase):
    def test_on_off(self):
        with tempfile.TemporaryDirectory() as t:
            other, said = Path(t) / "other.vbs", []
            other.write_text("x")
            self.assertEqual([autostart.run(w, t, said.append) for w in ("show", "on", "on", "show", "off", "off")], [0] * 6)
            self.assertEqual([p.name for p in Path(t).iterdir()], ["other.vbs"])
            self.assertIn("아직 등록하지 않았어요.", said)
            self.assertIn("지금 등록돼 있어요.", said)

    def test_windows_runs_it(self):
        """Windows가 실제로 읽어 빈칸과 한글이 든 폴더에서 켠다. 이미 켜져 있으면 아무것도 하지 않고 로그도 그대로 둔다"""
        with tempfile.TemporaryDirectory() as t, socket.socket() as s:
            base = Path(t) / "빈칸 있는 폴더"
            (base / "tower").mkdir(parents=True)
            (base / "tower" / "__main__.py").write_text("print('켰어요', flush=True)\nraise SystemExit('까닭')\n", encoding="utf-8")
            s.bind(("127.0.0.1", 0))
            f, log = Path(t) / autostart.NAME, base / "data" / "logs" / "server.log"
            f.write_text(autostart.script(base=base, port=s.getsockname()[1]).replace("0, False", "0, True"), encoding="utf-16", newline="")

            def go():
                subprocess.run(["wscript.exe", "//B", str(f)], timeout=20, check=True)
            go()
            self.assertEqual(log.read_text(encoding="utf-8").split(), ["켰어요", "까닭"])
            log.write_text("그대로", encoding="utf-8")
            s.listen()
            go()
            self.assertEqual(log.read_text(encoding="utf-8"), "그대로")


if __name__ == "__main__":
    unittest.main()
