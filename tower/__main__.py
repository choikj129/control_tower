"""관제탑 켜고 끄기.

python -m tower            켠다. Ctrl+C로 끈다
python -m tower open       화면을 관제탑 전용 Chrome 창으로 연다
python -m tower stop       끈다
python -m tower install    전역 설정에 더할 것을 보여 주고, 확인을 받아 더한다
python -m tower uninstall  더한 것만 지운다
python -m tower autostart on|off|show  로그인할 때 켜기를 등록하거나, 지우거나, 무엇을 등록하는지 본다
"""
import logging
import logging.handlers
import subprocess
import sys
import urllib.error
import urllib.request
import webbrowser
import winreg

from .app import BASE, PORT, App, load_tokens
from .recent import TRANSCRIPTS

DATA = BASE / "data"


def run():
    from .server import Server
    DATA.mkdir(exist_ok=True)
    handler = logging.handlers.RotatingFileHandler(DATA / "tower.log", maxBytes=500_000, backupCount=1, encoding="utf-8")
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
    logging.getLogger("tower").addHandler(handler)
    logging.getLogger("tower").setLevel(logging.INFO)
    if running():                                # 자료를 둘이 함께 쓰지 않게 먼저 본다
        print("관제탑이 이미 켜져 있어요. 화면은 python -m tower open 으로 열어요.")
        return 0
    from . import usage
    try:
        reader = usage.Reader()
    except (usage.Failed, OSError, AttributeError) as e:                   # 사용량을 못 재도 나머지는 켠다
        logging.getLogger("tower").warning("사용량을 잴 수 없음: %s", type(e).__name__)
        reader = None
    app = App(DATA, transcripts=TRANSCRIPTS, usage=reader)
    try:
        server = Server(app)
    except OSError:
        app.store.close()
        print(f"포트 {PORT}을 다른 프로그램이 쓰고 있어 켜지 못했어요.")
        return 1
    app.start()
    logging.getLogger("tower").info("켜짐")
    print(f"관제탑을 켰어요. 화면은 다른 터미널에서 python -m tower open 으로 열어요. 끄려면 Ctrl+C를 눌러요. (127.0.0.1:{PORT})", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    server.server_close()
    app.close()
    logging.getLogger("tower").info("꺼짐")
    print("관제탑을 껐어요.")
    return 0


def call(path, data=None):
    req = urllib.request.Request(f"http://127.0.0.1:{PORT}{path}", data=data,
                                 headers={"X-Tower-Token": load_tokens(DATA)["page"]})
    return urllib.request.build_opener(urllib.request.ProxyHandler({})).open(req, timeout=3)


def running():
    if not (DATA / "tokens.json").exists():
        return False
    try:
        call("/")
    except urllib.error.HTTPError as e:
        return e.headers.get("Server", "").startswith("tower")
    except OSError:
        return False
    return True


def chrome():
    """설치된 Chrome의 경로. 없으면 None"""
    for root in (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE):
        try:
            return winreg.QueryValue(root, r"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\chrome.exe") or None
        except OSError:
            pass
    return None


def show(url):
    """관제탑만 쓰는 자료 폴더로 연다. 프로필이 하나라 작업표시줄 아이콘에 프로필 그림이 붙지 않는다(W38)"""
    try:
        subprocess.Popen([chrome() or "", f"--user-data-dir={DATA / 'chrome'}", "--no-first-run", "--no-default-browser-check", url],
                         stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except OSError:
        webbrowser.open(url)


def main(args):
    if not args:
        return run()
    if args == ["open"]:
        if not running():
            print("관제탑이 꺼져 있어요. python -m tower 로 켜 주세요.")
            return 1
        show(f"http://127.0.0.1:{PORT}/?t={load_tokens(DATA)['page']}")
        return 0
    if args == ["stop"]:
        if not running():
            print("관제탑이 이미 꺼져 있어요.")
            return 0
        call("/control/stop", b"{}")
        print("관제탑을 껐어요.")
        return 0
    if args in (["install"], ["uninstall"]):
        from . import setup
        DATA.mkdir(exist_ok=True)
        return setup.run(args[0], load_tokens(DATA)["hook"])
    if len(args) == 2 and args[0] == "autostart" and args[1] in ("on", "off", "show"):
        from . import autostart
        return autostart.run(args[1])
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
