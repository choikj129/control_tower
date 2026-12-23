"""쉬는 세션을 깨우는 Stop 훅(asyncRewake). 답이 오면 표준 오류에 쓰고 2로, 아니면 0으로 끝난다."""
import sys
import urllib.request
import json


def main():
    raw = sys.stdin.buffer.read()
    req = urllib.request.Request("http://127.0.0.1:8791/wait", data=raw, headers={"Content-Type": "application/json"})
    try:
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        with opener.open(req, timeout=3600) as r:
            out = json.loads(r.read().decode("utf-8") or "{}")
    except (OSError, ValueError):
        return 0  # 서버가 꺼져 있거나 끊기면 아무 일도 하지 않는다
    if out.get("action") != "wake":
        return 0
    sys.stderr.buffer.write(out["text"].encode("utf-8"))
    return 2


if __name__ == "__main__":
    sys.exit(main())
