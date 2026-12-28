"""웹에서 받은 답을 확인하고 전한다(docs/design/web-answer.md). 답의 글은 저장하지 않는다."""
import codecs
import json
import os
import secrets
import threading
from pathlib import Path

from . import command, docs
from .rules import ask_only, digest
from .text import app_only, mask

MAX_TEXT = 4000
YES_NO = [{"label": "허용", "description": "이 명령을 한 번 실행해요", "recommended": False},
          {"label": "거부", "description": "실행하지 않고 세션에 거부했다고 알려요", "recommended": False}]
DENIED = "사용자가 관제탑 웹에서 거부했습니다."


class NotSaved(Exception):
    """문서에 쓰지 못한 이유"""


class Hold:
    """답을 기다리는 훅의 연결 하나. 가리지 않은 원래 입력은 여기에만 있고 저장하지 않는다."""

    def __init__(self, ev, until):
        self.ev, self.until, self.key, self.body = ev, until, "", b""
        self.sid, self.asked = ev["session_id"], ev["tool_input"].get("questions")
        self.done, self.closed = threading.Event(), threading.Event()

    def free(self, body=b""):
        """기다림을 끝낸다. 빈 응답은 판단하지 않음이다. 먼저 정해진 응답은 바꾸지 않는다."""
        if not self.done.is_set():
            self.body = body
            self.done.set()


def can_hold(ev):
    """웹에서 답할 수 있는 모양인가. 앱에서만 승인할 일이거나 질문 글이 겹치면 아니다."""
    if ev.get("hook_event_name") != "PermissionRequest" or not ev.get("session_id"):
        return False
    if ev.get("tool_name") == "Bash":
        return _can_allow(ev["tool_input"])
    if ev.get("tool_name") != "AskUserQuestion":
        return False
    asked = ev["tool_input"]["questions"]
    texts = [q["question"] for q in asked]
    return bool(texts) and all(isinstance(t, str) and t for t in texts) and len(set(texts)) == len(texts) \
        and all(isinstance(o["label"], str) for q in asked for o in q.get("options") or []) and not ask_only(asked)


def _can_allow(data):
    """웹에서 허용할 수 있는 명령인가(10절). 화면에 보인 글이 실행될 명령과 한 글자도 다르지 않아야 한다."""
    return not set(data) - {"command", "description", "timeout", "run_in_background"} and bool(command.purposes("Bash", data)) \
        and len(data["command"]) <= MAX_TEXT and mask(data["command"]) == data["command"]


def to_permit(given):
    """권한에 줄 응답. 고른 것이 정확히 허용일 때만 허용한다. 명령을 바꾸거나 다음 것까지 허락하지 않는다."""
    decision = {"behavior": "allow"} if given == [[0]] else {"behavior": "deny", "message": DENIED}
    return json.dumps({"hookSpecificOutput": {"hookEventName": "PermissionRequest", "decision": decision}}, ensure_ascii=False).encode("utf-8")


def to_hook(hold, given):
    """훅에 줄 응답과 답. 질문과 선택지의 이름은 받은 원본 그대로 쓴다."""
    said = {q["question"]: a if isinstance(a, str) else ", ".join(q["options"][n]["label"] for n in a)
            for q, a in zip(hold.asked, given)}
    out = {"hookEventName": "PermissionRequest",
           "decision": {"behavior": "allow", "updatedInput": {**hold.ev["tool_input"], "answers": said}}}
    return json.dumps({"hookSpecificOutput": out}, ensure_ascii=False).encode("utf-8"), said


def read_picks(questions, given):
    """화면이 보낸 답을 확인한다. 질문마다 고른 번호 목록이나 직접 쓴 글이다. 맞지 않으면 ValueError."""
    if not isinstance(given, list) or len(given) != len(questions):
        raise ValueError
    out = []
    for q, a in zip(questions, given):
        picks, text = (a.get("picks"), a.get("text")) if isinstance(a, dict) else (None, None)
        if isinstance(text, str) and picks is None and 0 < len(text.strip()) <= MAX_TEXT:
            out.append(text.strip())
        elif text is None and isinstance(picks, list) and picks and all(type(n) is int and 0 <= n < len(q["options"]) for n in picks) \
                and len(set(picks)) == len(picks) and (q["multi"] or len(picks) == 1):
            out.append(sorted(picks))
        else:
            raise ValueError
    return out


def forbidden(answers):
    """직접 쓴 답에 앱에서만 승인할 일이 있나"""
    return any(isinstance(a, str) and app_only(a) for a in answers)


def save_to_doc(path, no, content, answer):
    """결정 문서의 `※ 답변:` 뒤에만 답을 쓴다. 다른 바이트는 바꾸지 않는다. content는 화면에 보인 질문의 값이다."""
    path = Path(path)
    for _ in range(2):                           # 쓰는 사이 문서가 바뀌면 처음부터 한 번만 다시 한다
        try:
            old = path.read_bytes()
            bom, text = (codecs.BOM_UTF8, old[3:].decode("utf-8")) if old.startswith(codecs.BOM_UTF8) else (b"", old.decode("utf-8"))
            found = [q for q in docs.parse(text)["questions"] if q["no"] == no]
        except (OSError, UnicodeDecodeError, docs.Unreadable):
            raise NotSaved("문서를 읽지 못했어요") from None
        if len(found) != 1 or not found[0]["answerable"] or digest(found[0]["raw"], found[0]["title"]) != content:
            raise NotSaved("그 사이 문서가 바뀌었어요")
        if isinstance(answer, str):
            said = " ".join(answer.split())
        else:
            o = found[0]["options"][answer[0]]
            said = f"{o['mark']}. {o['label']}" if o["mark"] else o["label"]
        new = _fill(text, no, said)
        if any(q["no"] == no for q in docs.parse(new)["questions"]):
            raise NotSaved("이 글은 답으로 읽히지 않아요. 다르게 써 주세요")
        new = bom + new.encode("utf-8")
        if not os.access(path, os.W_OK):
            raise NotSaved("파일이 읽기 전용이에요")
        temp = path.with_name(f".decision-{secrets.token_hex(6)}.tmp")
        try:
            temp.write_bytes(new)
            if path.read_bytes() != old:
                continue
            os.replace(temp, path)
            if path.read_bytes() != new:
                raise NotSaved("저장한 뒤 확인했더니 내용이 달라요. 문서를 직접 확인해 주세요")
            return
        except OSError:
            raise NotSaved("파일에 쓸 수 없어요. 다른 프로그램이 쓰고 있을 수 있어요") from None
        finally:
            temp.unlink(missing_ok=True)
    raise NotSaved("문서가 계속 바뀌고 있어요. 잠시 뒤 다시 해 주세요")


def _fill(text, no, said):
    lines, found, _ = docs.blocks(text)
    a, b = next((x[3], x[4]) for x in found if x[0] == "Q" and x[1] == no)
    at = next(n for n in range(a, b) if lines[n].strip().startswith(docs.ANSWER))
    end = "\r" if lines[at].endswith("\r") else ""
    lines[at] = f"{lines[at].rstrip()} {said}{end}"
    return "\n".join(lines)
