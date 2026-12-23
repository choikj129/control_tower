"""결정 문서(docs/decision.md) 읽기. 양식은 ~/.claude/decision.md다. 짐작해 읽지 않는다."""
import re
from datetime import datetime

_ITEM = re.compile(r"^#{2,3}\s+([QA])(\d+)\.\s*(.+?)\s*$")
_HEAD = re.compile(r"^#{1,3}\s+(.+?)\s*$")
_FIELD = re.compile(r"^-\s+([^:：]{1,20}?)\s*[:：]\s*(.*)$")
_OPTION = re.compile(r"^\s+-\s+(?:([A-Z])\s*[.)]\s*)?(.+?)\s*$")
_MADE = re.compile(r"생성\s*[:：]\s*(\d{4}-\d{2}-\d{2})(?:\s+(\d{1,2}:\d{2}))?")
ANSWER, REVIEW = "※ 답변:", "※ 검토:"


class Unreadable(Exception):
    """양식을 모르는 문서"""


def blocks(text):
    """질문과 가정마다 (종류, 번호, 제목, 시작 줄, 끝 줄)을 돌려준다. 코드 칸 안의 제목은 세지 않는다."""
    lines, out, fence, open_ = text.split("\n"), [], False, None
    heads = []
    for i, line in enumerate(lines):
        line = line.rstrip("\r")
        if line.lstrip().startswith("```"):
            fence = not fence
        if fence:
            continue
        m, h = _ITEM.match(line), _HEAD.match(line)
        if (m or h) and open_:
            out.append((*open_, i))
            open_ = None
        if m:
            open_ = (m.group(1), m.group(2), m.group(3), i)
        elif h:
            heads.append(h.group(1))
    if open_:
        out.append((*open_, len(lines)))
    return lines, out, heads


def _after(lines, start, end, mark):
    """표시 뒤의 글. 표시가 없으면 None."""
    for i in range(start, end):
        if lines[i].strip().startswith(mark):
            rest = [lines[i].strip()[len(mark):]] + lines[i + 1:end]
            return "\n".join(rest).strip().strip("-").strip()
    return None


def _made(body):
    m = _MADE.search(body)
    if not m:
        return None
    try:
        return datetime.strptime(f"{m.group(1)} {m.group(2) or '00:00'}", "%Y-%m-%d %H:%M").timestamp()
    except ValueError:
        return None


def parse(text):
    """{"questions": [...], "assumptions": [...]}. 답이 있는 것은 빼고 돌려준다."""
    lines, found, heads = blocks(text.lstrip("\ufeff"))
    if not found and not any(h.startswith("질문") for h in heads) and "질문 번호" not in text:
        raise Unreadable("질문 절을 찾지 못했어요")
    questions, assumptions = [], []
    for kind, no, title, a, b in found:
        body = [x.rstrip("\r") for x in lines[a + 1:b]]
        answer = _after(body, 0, len(body), ANSWER if kind == "Q" else REVIEW)
        if kind == "A":
            if answer is None or not answer or re.match(r"^\(?\s*승인\s*/\s*변경", answer):
                assumptions.append({"no": no, "title": title})
            continue
        if answer:
            continue
        fields, options, last, extra = {}, [], None, []
        for line in body:
            if line.strip().startswith(ANSWER):
                break
            f, o = _FIELD.match(line), _OPTION.match(line)
            if f:
                last = f.group(1).strip()
                fields[last] = f.group(2).strip()
                if last not in ("상태", "배경", "제안", "선택지"):
                    extra.append(last)
            elif o and last == "선택지":
                options.append({"mark": o.group(1) or "", "label": o.group(2)})
            elif line.strip() and last:
                fields[last] = (fields[last] + "\n" + line.strip()).strip()
        proposal = fields.get("제안", "")
        m = re.match(r"^([A-Z])(?:안)?\s*(?:[.):,]|$|\s)", proposal)
        for o in options:
            o["recommended"] = bool(m and o["mark"] == m.group(1))
        questions.append({
            "no": no, "title": title, "background": fields.get("배경", ""), "proposal": proposal, "options": options,
            "more": [f"{k}: {fields[k]}" for k in extra], "made": _made("\n".join(body)), "day_only": bool((m := _MADE.search("\n".join(body))) and not m.group(2)),
            "answerable": answer is not None, "raw": "\n".join(body)})
    return {"questions": questions, "assumptions": assumptions}
