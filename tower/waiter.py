"""차례를 끝낸 세션을 웹의 답으로 깨우는 Stop 훅(asyncRewake, docs/design/web-answer.md 9절).
답이 오면 표준 오류에 쓰고 2로 끝난다. 그 밖에는 무슨 일이 있어도 조용히 0으로 끝난다."""
import json
import sys
import time
import urllib.request
from pathlib import Path

URL = "http://127.0.0.1:8780/hook/wait"
TOKENS = Path(__file__).resolve().parent.parent / "data" / "tokens.json"
RETRY = 120                                      # 기다리던 관제탑이 다시 켜지는 동안만 다시 잇는다


def wait(raw, url=URL, tokens=TOKENS, pause=3, retry=RETRY):
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    held = None                                  # 붙잡혔던 연결이 끊긴 때
    while True:
        began = time.monotonic()
        try:
            token = json.loads(tokens.read_text(encoding="utf-8"))["hook"]
            req = urllib.request.Request(url, data=raw, headers={"Content-Type": "application/json", "X-Tower-Token": token})
            with opener.open(req, timeout=4 * 3600) as r:
                body = r.read()
                if body or r.headers.get("X-Tower-Again") != "1":
                    return body
            held = time.monotonic()              # 관제탑이 꺼지면서 놓아주었다
        except (OSError, ValueError, KeyError):
            if time.monotonic() - began > 10:    # 기다리던 중에 끊겼다
                held = time.monotonic()
        if held is None or time.monotonic() - held > retry:
            return b""
        time.sleep(pause)


def main():
    try:
        said = wait(sys.stdin.buffer.read())
    except Exception:
        return 0
    if not said:
        return 0
    sys.stderr.buffer.write(said)
    return 2


if __name__ == "__main__":
    sys.exit(main())
