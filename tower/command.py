"""웹에서 허용할 수 있는 명령인가(W14, docs/design/web-answer.md 10절).
막는 말을 찾지 않고, 명령을 조각으로 나눠 모두 아는 것일 때만 통과시킨다. 조금이라도 모르면 앱에서 답한다."""
import re
import unicodedata

# 안에서 다른 명령이 돌지 않는 긴 글. PR 본문을 쓰는 흔한 두 모양이다. 끝 낱말이 처음 나온 줄에서 끝난다
_LINES = r"<<'(\w+)'\n(?:(?!\1\n)[^\n]*\n)*?\1"
_BODY = re.compile(r"\"\$\(cat " + _LINES + r"\n[ \t]*\)\"")
_HERE = re.compile(_LINES + r"(?=\n|$)")
_QUIET = re.compile(r"(?:2>&1|[12]?>\s?/dev/null)(?=[\s;|&]|$)")
_LOOK = {"fetch", "status", "log", "diff", "show", "rev-parse", "rev-list", "merge-base", "ls-remote", "remote", "branch"}
_PLAIN = {"cd", "echo", "sleep", "true", "head", "tail", "grep", "wc", "ls", "pwd"}
_PUSH_OK = {"-q", "--quiet", "-u", "--set-upstream", "-v", "--verbose", "--progress", "--porcelain", "--no-progress"}
_MERGE_OK = {"--merge", "--squash", "--rebase", "-m", "-s", "-r"}
_MERGE_VALUE = {"--subject", "-t", "--body", "-b", "--body-file", "-F", "--match-head-commit"}
_REMOTE, _NAME = re.compile(r"[\w-]+"), re.compile(r"[\w./-]+(?::[\w./-]+)?")
_LOOK_NO = ("--output", "--ext-diff", "--textconv", "--upload-pack", "--exec", "--prune", "--force")


class Unknown(Exception):
    pass


def split(text):
    """명령을 낱말 목록들로 나눈다. 값을 끼워 넣거나 파일에 쓰는 글이 있으면 Unknown."""
    if any(unicodedata.category(c) in ("Cc", "Cf", "Zl", "Zp") and c not in "\n\t" for c in text):
        raise Unknown                            # 화면에 안 보이거나 글의 순서를 바꾸는 글자
    out, words, word, i = [], [], None, 0
    while i < len(text):
        c = text[i]
        if word is None and (m := _BODY.match(text, i) or _HERE.match(text, i)):
            word, i = "글", m.end()
            continue
        if c == "'":
            end = text.find("'", i + 1)
            if end < 0:
                raise Unknown
            word, i = (word or "") + text[i + 1:end], end + 1
            continue
        if c == '"':
            word, i = word or "", i + 1
            while i < len(text) and text[i] != '"':
                if text[i] in "$`":
                    raise Unknown
                if text[i] == "\\" and text[i + 1:i + 2] in ('"', "\\", "$", "`"):
                    i += 1
                word, i = word + text[i:i + 1], i + 1
            if i >= len(text):
                raise Unknown
            i += 1
            continue
        if word is None and (m := _QUIET.match(text, i)):
            i = m.end()
            continue
        if text.startswith("\\\n", i):
            i += 2
            continue
        if c in " \t\n;|&":
            if word is not None:
                words.append(word)
                word = None
            if c in " \t":
                i += 1
                continue
            two = text[i:i + 2] in ("&&", "||")
            if c == "&" and not two:
                raise Unknown
            out.append(words)
            words, i = [], i + (2 if two else 1)
            continue
        if c in "$`\\<>(){}#!*?[]~=" and (c != "=" or word is None or not word.startswith("-")):
            raise Unknown
        word, i = (word or "") + c, i + 1
    if word is not None:
        words.append(word)
    return [w for w in (*out, words) if w]


def _git(args):
    if args[:1] == ["-C"]:
        args = args[2:]
    if not args:
        raise Unknown
    what, rest = args[0], args[1:]
    if what == "push":
        flags, names = [a for a in rest if a.startswith("-")], [a for a in rest if not a.startswith("-")]
        if set(flags) - _PUSH_OK or not all(_NAME.fullmatch(n) for n in names) or names and not _REMOTE.fullmatch(names[0]):
            raise Unknown                        # 강제로 올리기, 지우기, 태그, 다른 주소
        return "push"
    long = [a.split("=")[0] for a in rest if a.startswith("--") and len(a) > 2]
    if what not in _LOOK or any("::" in a for a in rest) or any(a.startswith(no) or no.startswith(a) for a in long for no in _LOOK_NO):
        raise Unknown
    if what in ("branch", "remote") and any(a not in ("-a", "-r", "-v", "-vv", "--show-current", "--list") for a in rest):
        raise Unknown
    return ""


def _gh(args):
    if args[:1] != ["pr"] or len(args) < 2:
        raise Unknown
    what, rest = args[1], args[2:]
    if what in ("view", "list", "status", "checks", "diff"):
        return ""
    if what == "create":
        return "PR"
    if what != "merge":
        raise Unknown
    rest = iter(rest)
    for a in rest:                               # --admin, --auto, --delete-branch는 앱에서
        if a in _MERGE_VALUE:
            next(rest, None)
        elif a.startswith("-") and a not in _MERGE_OK:
            raise Unknown
    return "병합"


def purposes(tool, data):
    """이 명령이 하는 일(push, PR, 병합). 그 밖의 일이 섞였거나 읽지 못하면 빈 목록."""
    text = data.get("command") if isinstance(data, dict) else None
    if tool != "Bash" or not isinstance(text, str):
        return []
    found = []
    try:
        for name, *args in split(text):
            if name == "git":
                found.append(_git(args))
            elif name == "gh":
                found.append(_gh(args))
            elif name not in _PLAIN:
                raise Unknown
    except Unknown:
        return []
    return list(dict.fromkeys(x for x in found if x))


_SAY = {"push": ("원격 저장소에 올리", "원격 저장소에 올려"), "PR": ("PR을 만들", "PR을 만들어"), "병합": ("PR을 병합하", "PR을 병합해")}


def title(found):
    return "고 ".join([_SAY[x][0] for x in found[:-1]] + [_SAY[found[-1]][1]]) + "도 될까요?"
