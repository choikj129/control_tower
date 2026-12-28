"""휴대폰 알림(ntfy). 이 프로그램에서 밖으로 나가는 요청은 여기 하나뿐이다.
프로젝트 이름, 종류, 질문의 제목만 보낸다. 과부하는 제목 대신 사용량 숫자, 세션 이름, 원인인 프로그램의 이름과 개수를 보낸다. 제목은 항목을 만들 때 비밀값을 가린 것이다. 배경, 선택지, 명령, 지시는 보내지 않는다."""
import json
import urllib.request

from .load import KINDS
from .rules import KIND_NAME


class NotSent(Exception):
    pass


def words(items):
    """(알림 제목, 글)"""
    def one(i):
        no = f"Q{i['doc_no']} " if i["doc_no"] else ""
        more = f" 외 {len(i['questions']) - 1}건" if len(i["questions"] or []) > 1 else ""
        return no + " ".join(i["title"].split())[:150] + more
    if len(items) == 1:
        return f"{KIND_NAME[items[0]['kind']]}: {items[0]['project'][:60]}", one(items[0])
    lines = [f"[{i['project'][:60]}] {KIND_NAME[i['kind']]}: {one(i)}" for i in items[:8]]
    if len(items) > 8:
        lines.append(f"그 밖에 {len(items) - 8}건")
    return f"답을 기다리는 일 {len(items)}건", "\n".join(lines)


def load_words(rows):
    """과부하 알림. rows는 [(종류, PC 전체 %, 프로젝트, 그 몫 %, 세션 이름, 원인)]. 원인 세션을 모르면 프로젝트와 세션 이름이 빈 글이다."""
    def more(session, cause):
        session = " ".join(session.split())[:60]
        return (f"\n세션: {session}" if session else "") + (f"\n원인: {cause[:200]}" if cause else "")
    if len(rows) == 1:
        kind, whole, project, share, session, cause = rows[0]
        return (f"{KINDS[kind]} 과부하" + (f": {project[:60]}" if project else ""),
                f"PC 전체 {whole:.0f}%" + (f", 이 프로젝트 {share:.0f}%" if project else "") + more(session, cause))
    return "CPU와 메모리 과부하", "\n".join(f"{KINDS[k]} {whole:.0f}%" + (f", {p[:60]} {share:.0f}%" if p else "") + more(session, cause)
                                       for k, whole, p, share, session, cause in rows)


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
