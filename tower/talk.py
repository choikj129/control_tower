"""자세히 보기(W35, docs/design/data-and-rules.md 12절). 누른 세션의 대화 기록을 그때 읽어 화면에 줄 모양으로 바꾼다.
읽기만 하고 저장하지 않는다. 기록의 양식은 공식 문서에 없어 모르는 줄은 건너뛴다."""
import json
import re
from datetime import datetime
from pathlib import Path

from . import text as T

TURNS = 30                                       # 화면에 주는 지시의 수. 더 앞은 앱에서 본다
LONG = 20000
_COMMAND = re.compile(r"<command-name>\s*(\S+?)\s*</command-name>")
_ARGS = re.compile(r"<command-args>(.*?)</command-args>", re.S)
_QUIET = ("__wrap_up", "__update_plan", "AskUserQuestion", "ToolSearch")


def find(folder, sid):
    """세션 ID로 기록 파일을 찾는다. 앱의 기록 폴더 밖은 읽지 않는다."""
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,80}", sid or ""):
        return None
    return next(iter(Path(folder).glob(f"*/{sid}.jsonl")), None)


def read(path):
    """who: me(지시), auto(사람이 아닌 시작), ask(창으로 물은 것과 답), ai(답이나 질문 바로 앞의 글), mid(그 사이의 글과 작업 수)"""
    out, said, tools = [], [], 0

    def flush():
        nonlocal said, tools
        if tools or len(said) > 1:
            out.append({"who": "mid", "tools": tools, "texts": [t for _, t in said[:-1]]})
        if said:
            out.append({"who": "ai", "at": said[-1][0], "text": said[-1][1]})
        said, tools = [], 0

    with open(path, "rb") as lines:
        for raw in lines:
            if b'"type":"assistant"' not in raw and not (b'"type":"user"' in raw and (b'"origin"' in raw or b'"answers"' in raw)):
                continue
            try:
                d = json.loads(raw)
                if d.get("type") not in ("user", "assistant") or d.get("isSidechain"):
                    continue
                at = datetime.fromisoformat(d["timestamp"].replace("Z", "+00:00")).timestamp()
                content = d["message"]["content"]
                parts = content if isinstance(content, list) else [{"type": "text", "text": content}]
                words = "\n".join(str(p.get("text") or "") for p in parts if p.get("type") == "text")
                if d["type"] == "assistant":
                    if words.strip():
                        said.append((at, _show(words)))
                    tools += sum(p.get("type") == "tool_use" and not str(p.get("name")).endswith(_QUIET) for p in parts)
                    continue
                result, origin = d.get("toolUseResult"), d.get("origin") or {}
                if isinstance(result, dict) and isinstance(result.get("answers"), dict):
                    flush()
                    out.extend({"who": "ask", "at": at, "text": _show(q), "answer": _show(a)} for q, a in result["answers"].items())
                elif origin.get("kind") == "human" and not d.get("isMeta"):
                    words = _command(T.human_prompt(words))
                    images = sum(p.get("type") == "image" for p in parts)
                    if words or images:
                        flush()
                        out.append({"who": "me", "at": at, "text": _show(words), "images": images})
                elif origin.get("subkind") == "scheduled-trigger" or origin.get("kind") == "peer":
                    flush()
                    out.append({"who": "auto", "at": at, "text": "예약된 시각에 시작했어요" if origin.get("subkind") else "다른 세션이 보낸 글을 받았어요"})
            except (ValueError, KeyError, TypeError, AttributeError):
                continue
    flush()
    starts = [k for k, m in enumerate(out) if m["who"] in ("me", "auto")]
    cut = starts[-TURNS] if len(starts) > TURNS else 0
    return {"items": out[cut:], "more": cut > 0}


def _command(words):
    name, args = _COMMAND.search(words), _ARGS.search(words)
    return f"{name.group(1)} {args.group(1).strip() if args else ''}".strip() if name and words.startswith("<command-") else words


def _show(words):
    words = T.mask(str(words)).strip()
    return words if len(words) <= LONG else words[:LONG] + "\n…(나머지는 앱에서 볼 수 있어요)"
