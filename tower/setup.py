"""전역 설정(~/.claude)에 훅, 질문 창 규칙, 스킬을 더하고 되돌린다(docs/design/global-settings.md).
원래 있던 것은 바꾸지 않는다. 더한 것은 주소와 글로 알아보고, 되돌릴 때 그것만 지운다."""
import copy
import json
import os
import secrets
import shutil
import sys
import time
from pathlib import Path

from .app import PORT

FILES = Path(__file__).resolve().parent / "files"
WAITER = Path(__file__).resolve().parent / "waiter.py"
URLS = {f"http://127.0.0.1:{PORT}/hook", f"http://127.0.0.1:{PORT}/hook/ask"}
AFTER = "## 사용자 검토 사항"
RULES = (("ask-rule.md", AFTER), ("web-answer-rule.md", "## 결정을 물을 때"))      # 더할 글과 그 앞에 올 절


class Problem(Exception):
    pass


def hooks(token):
    def one(path, timeout):
        return {"type": "http", "url": f"http://127.0.0.1:{PORT}{path}", "timeout": timeout, "headers": {"X-Tower-Token": token}}
    h, w = [one("/hook", 2)], [one("/hook/ask", 3600)]
    wake = {"type": "command", "command": sys.executable, "args": [str(WAITER)], "asyncRewake": True, "timeout": 4 * 3600}
    return {
        "PermissionRequest": [{"hooks": h}, {"matcher": "AskUserQuestion", "hooks": w}],
        "PostToolUse": [{"matcher": "AskUserQuestion|ExitPlanMode|Write|Edit", "hooks": h},
                        {"matcher": "mcp__ccd_turn__(wrap_up|update_plan)", "hooks": h}],
        **{e: [{"hooks": h}] for e in ("UserPromptSubmit", "StopFailure", "Interrupt", "SessionEnd")},
        "Stop": [{"hooks": h}, {"hooks": [wake]}]}


def without(settings):
    """관제탑의 훅만 뺀 설정"""
    out = copy.deepcopy(settings)
    events = out.get("hooks", {})
    for event in list(events):
        kept = []
        for entry in events[event]:
            mine = [x for x in entry.get("hooks", []) if x.get("url") in URLS or str(WAITER) in (x.get("args") or [])]
            if mine:
                entry = {**entry, "hooks": [x for x in entry["hooks"] if x not in mine]}
            if not mine or entry["hooks"]:
                kept.append(entry)
        if kept or not events[event]:
            events[event] = kept
        else:
            del events[event]
    if "hooks" in out and not events and settings["hooks"]:
        del out["hooks"]
    return out


def tidy(settings):
    """빈 이벤트와 빈 hooks를 뺀 모습. 견줄 때만 쓴다"""
    hooks_ = {k: v for k, v in settings.get("hooks", {}).items() if v}
    return {**{k: v for k, v in settings.items() if k != "hooks"}, **({"hooks": hooks_} if hooks_ else {})}


def added(settings, token):
    out = without(settings)
    for event, entries in hooks(token).items():
        out.setdefault("hooks", {}).setdefault(event, []).extend(entries)
    return out


def rule_added(text, rule, after=AFTER):
    if rule in text:
        return text
    lines = text.split("\n")
    at = next((n for n, x in enumerate(lines) if x.startswith(after)), None)
    if at is None:
        return text.rstrip("\n") + "\n\n" + rule + "\n"
    end = next((n for n in range(at + 1, len(lines)) if lines[n].startswith("## ")), len(lines))
    head = "\n".join(lines[:end]).rstrip("\n")
    tail = "\n".join(lines[end:])
    return f"{head}\n\n{rule}\n" + (f"\n{tail}" if tail else "")


def rule_removed(text, rule):
    return text.replace("\n\n" + rule, "", 1)


def read(path):
    """글과 줄바꿈 형식. 없으면 빈 글."""
    raw = path.read_bytes().decode("utf-8") if path.exists() else ""
    return raw.replace("\r\n", "\n"), "\r\n" if "\r\n" in raw else "\n"


def write(path, text, newline):
    path = path.resolve()
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(f".{path.name}-{secrets.token_hex(4)}.tmp")
    try:
        temp.write_bytes(text.replace("\n", newline).encode("utf-8"))
        os.replace(temp, path)
    finally:
        temp.unlink(missing_ok=True)


def run(what, token, home=None, ask=input, say=print):
    home = Path(home or Path.home() / ".claude")
    settings_path, claude_path, skill_path = home / "settings.json", home / "CLAUDE.md", home / "skills" / "kickoff" / "SKILL.md"
    skill, *rules = ((FILES / n).read_text(encoding="utf-8").strip("\n") for n in ("kickoff.md", *(r[0] for r in RULES)))
    old_text, nl = read(settings_path)
    old_rule, rule_nl = read(claude_path)
    old_skill, _ = read(skill_path)
    try:
        old = json.loads(old_text or "{}")
    except ValueError:
        say("settings.json을 읽지 못해 그만둬요. 아무것도 바꾸지 않았어요.")
        return 1
    if old_skill and old_skill.strip("\n") != skill:
        say(f"다른 내용의 스킬이 이미 있거나 고쳐져 있어요. 스킬은 그대로 둘게요: {skill_path}")
    skill_mine = not old_skill or old_skill.strip("\n") == skill
    install = what == "install"
    new = added(old, token) if install else without(old)
    new_rule = old_rule
    for rule, (_, after) in zip(rules, RULES):
        new_rule = rule_added(new_rule, rule, after) if install else rule_removed(new_rule, rule)
    if install:
        say(f"{settings_path}\n  아래 훅을 맨 뒤에 더해요. 토큰은 가렸어요.")
        say(json.dumps(hooks("(가림)"), ensure_ascii=False, indent=2))
        say(f"{claude_path}\n  '{AFTER[3:]}' 절 뒤에 더해요. 이미 있는 글은 그대로 둬요.\n" + "\n\n".join(rules))
        say(f"{skill_path}\n{skill}")
    else:
        say("관제탑이 더한 훅, 규칙 두 절, kickoff 스킬만 지워요.")
        if any(rule.split("\n")[0] in new_rule for rule in rules):
            say(f"더한 규칙이 고쳐져 있어 남겨 둬요. 직접 지워 주세요: {claude_path}")
    if ask("계속할까요? (y/n) ").strip().lower() != "y":
        say("아무것도 바꾸지 않았어요.")
        return 1
    if (read(settings_path)[0], read(claude_path)[0], read(skill_path)[0]) != (old_text, old_rule, old_skill):
        say("그 사이 파일이 바뀌어 그만둬요. 아무것도 바꾸지 않았어요. 다시 해 주세요.")
        return 1
    backup = home / "backups" / "control-tower" / f"{time.strftime('%Y%m%d-%H%M%S')}-{what}-{secrets.token_hex(2)}"
    backup.mkdir(parents=True)
    for p in (settings_path, claude_path):
        if p.exists():
            shutil.copy2(p, backup / p.name)
    try:
        if new_rule != old_rule:
            write(claude_path, new_rule, rule_nl)
        if skill_mine and install:
            write(skill_path, skill + "\n", "\n")
        elif skill_mine and old_skill:
            skill_path.unlink()
            if not any(skill_path.parent.iterdir()):
                skill_path.parent.rmdir()
        if new != old:                           # 훅은 나머지가 모두 된 다음에 바꾼다
            write(settings_path, json.dumps(new, ensure_ascii=False, indent=2) + "\n", nl)
    except OSError as e:
        say(f"파일을 바꾸지 못해 그만뒀어요({type(e).__name__}). 훅은 바꾸지 않았어요. 규칙이나 스킬은 바뀌었을 수 있어요. "
            f"읽기 전용인지 본 뒤 다시 해 주세요. 백업: {backup}")
        return 1
    after = json.loads(read(settings_path)[0] or "{}")
    count = sum(len(v) for v in without(old).get("hooks", {}).values())
    if tidy(without(after)) != tidy(without(old)):
        say(f"원래 설정이 달라졌어요. 백업에서 되돌려 주세요: {backup}")
        return 1
    say(f"다시 읽어 견줬어요. 원래 있던 훅 {count}칸과 다른 설정은 그대로예요. 백업: {backup}")
    say("더했어요. 새로 여는 세션부터 적용돼요." if install else "지웠어요.")
    return 0
