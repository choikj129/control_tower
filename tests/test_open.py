"""화면 열기 (W38)"""
import unittest
from unittest import mock

from tower import __main__ as cli

URL = "http://127.0.0.1:1/?t=x"


class Open(unittest.TestCase):
    def test_own_folder(self):
        """평소 쓰는 프로필이 아니라 관제탑의 자료 폴더로 연다"""
        with mock.patch.object(cli, "chrome", return_value="chrome.exe"), mock.patch.object(cli.subprocess, "Popen") as run, \
                mock.patch.object(cli.webbrowser, "open") as other:
            cli.show(URL)
        args = run.call_args[0][0]
        self.assertEqual((args[0], args[-1]), ("chrome.exe", URL))
        self.assertIn(f"--user-data-dir={cli.DATA / 'chrome'}", args)
        other.assert_not_called()

    def test_no_chrome(self):
        """Chrome이 없거나 지워진 경로만 남았으면 기본 브라우저로 연다"""
        for path in (None, r"C:\없는 폴더\chrome.exe"):
            with mock.patch.object(cli, "chrome", return_value=path), mock.patch.object(cli.webbrowser, "open") as other:
                cli.show(URL)
            other.assert_called_once_with(URL)


if __name__ == "__main__":
    unittest.main()
