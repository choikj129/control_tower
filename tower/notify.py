"""휴대폰 알림(ntfy). 이 프로그램에서 밖으로 나가는 요청은 여기 하나뿐이다.
프로젝트 이름, 종류, 건수만 받는다. 질문이나 지시의 글은 받지 않는다."""
import json
import urllib.request

from .rules import KIND_NAME


class NotSent(Exception):
    pass


def count(items):
    """항목 목록을 (프로젝트, 종류, 건수)로 센다."""
    out = {}
    for i in items:
        out[i["project"], i["kind"]] = out.get((i["project"], i["kind"]), 0) + 1
    return [(p, k, n) for (p, k), n in out.items()]


def words(counts):
    by = {}
    for project, kind, n in counts:
        by.setdefault(str(project)[:60], []).append(f"{KIND_NAME[kind]} {int(n)}건")
    return " / ".join(f"{p}: {', '.join(v)}" for p, v in by.items())


def send(config, counts):
    topic = config.get("ntfy_topic")
    if not topic:
        raise NotSent("알림을 받을 곳이 정해지지 않았어요")
    body = json.dumps({"topic": topic, "title": "관제탑", "message": words(counts)}, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(config.get("ntfy_server") or "https://ntfy.sh", data=body, method="POST",
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            r.read()
    except Exception as e:                       # 주소에 주제가 들어 있을 수 있어 종류만 남긴다
        raise NotSent(type(e).__name__) from None
