"""Windows에 로그인할 때 관제탑을 창 없이 켠다(docs/design/architecture.md 7절). career_flow와 같은 방식이다.
시작프로그램 폴더에 파일 하나를 두거나 지울 뿐이고, 레지스트리와 관리자 권한은 쓰지 않는다."""
import os
import sys
from pathlib import Path

from .app import BASE, PORT

NAME = "control-tower.vbs"


def folder():
    return Path(os.environ["APPDATA"]) / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Startup"


def script(python=None, base=BASE, port=PORT):
    """이미 켜져 있으면 아무것도 하지 않고, 켜지 못한 까닭은 data\\logs\\server.log에 남는다."""
    cmd = (f'cmd /c (netstat -ano | findstr /r /c:"127.0.0.1:{port} .*LISTENING" >nul && exit /b 0)'
           f' & (if not exist data\\logs md data\\logs)'
           f' & "{python or sys.executable}" -X utf8 -m tower > data\\logs\\server.log 2>&1')
    return ("' control_tower: start the local web app hidden at logon (no console window).\r\n"
            'Set sh = CreateObject("WScript.Shell")\r\n'
            f'sh.CurrentDirectory = "{base}"\r\n'
            f'cmd = "{cmd.replace(chr(34), chr(34) * 2)}"\r\n'
            "sh.Run cmd, 0, False\r\n")


def run(what, place=None, say=print):
    path = Path(place or folder()) / NAME
    if what == "show":
        say(f"{path}\n\n{script()}")
        say("지금 등록돼 있어요." if path.exists() else "아직 등록하지 않았어요.")
    elif what == "off":
        had = path.exists()
        path.unlink(missing_ok=True)
        say("이제 로그인할 때 켜지 않아요. 지금 켜져 있는 관제탑은 그대로예요." if had else "등록돼 있지 않아요.")
    else:
        path.write_text(script(), encoding="utf-16", newline="")
        say(f"다음 로그인부터 창 없이 켜져요: {path}")
    return 0
