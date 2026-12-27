"""휴대폰 알림(ntfy). 이 프로그램에서 밖으로 나가는 요청은 여기 하나뿐이다.
프로젝트 이름, 종류, 질문의 제목만 보낸다. 제목은 항목을 만들 때 비밀값을 가린 것이다. 배경, 선택지, 명령, 지시는 보내지 않는다."""
import json
import urllib.request

from .rules import KIND_NAME


class NotSent(Exception):
    pass


def words(items):
    """(알림 제목, 글). 두 번째 알림이면 제목에 적는다."""
    def one(i):
        no = f"Q{i['doc_no']} " if i["doc_no"] else ""
        more = f" 외 {len(i['questions']) - 1}건" if len(i["questions"] or []) > 1 else ""
        return no + " ".join(i["title"].split())[:150] + more
    late = " (30분 넘게 기다림)" if all(i["notified_at"] for i in items) else ""
    if len(items) == 1:
        return f"{KIND_NAME[items[0]['kind']]}: {items[0]['project'][:60]}{late}", one(items[0])
    lines = [f"[{i['project'][:60]}] {KIND_NAME[i['kind']]}: {one(i)}" for i in items[:8]]
    if len(items) > 8:
        lines.append(f"그 밖에 {len(items) - 8}건")
    return f"답을 기다리는 일 {len(items)}건{late}", "\n".join(lines)


def send(config, title, message):
    topic = config.get("ntfy_topic")
    if not topic:
        raise NotSent("알림을 받을 곳이 정해지지 않았어요")
    body = json.dumps({"topic": topic, "title": title, "message": message}, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(config.get("ntfy_server") or "https://ntfy.sh", data=body, method="POST",
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            r.read()
    except Exception as e:                       # 주소에 주제가 들어 있을 수 있어 종류만 남긴다
        raise NotSent(type(e).__name__) from None
