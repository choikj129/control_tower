"""글을 다루는 규칙: 비밀값 가리기, 쉬운 제목, 자동 글 가려내기, 앱에서만 승인할 일. AI를 부르지 않는다."""
import json
import re
from pathlib import PureWindowsPath

HIDDEN = "(가림)"
# 따옴표가 닫히지 않았으면 끝까지 가린다. 덜 가리는 것보다 더 가리는 쪽이 낫다
_VALUE = r"""(?:\\?"[^"]*(?:"|\Z)|\\?'[^']*(?:'|\Z)|[^\s"',;&]+)"""
_SECRETS = [
    re.compile(r"-----BEGIN[^-]*-----.*?(?:-----END[^-]*-----|\Z)", re.S),
    re.compile(r"\b(?:sk-|[sr]k_(?:live|test)_|gh[pousr]_|github_pat_|glpat-|xox[a-z]-|AKIA|ASIA|AIza|eyJ)[A-Za-z0-9_\-.]{6,}"),
    re.compile(r"(?i)(\bbearer\s+)[^\s\"',;]+"),
    re.compile(r"(?i)(\bauthorization[\"'\\]*\s*[=:]\s*[\"'\\]*(?:basic|digest|token)\s+)[^\s\"',;]+"),
    re.compile(r"(://[^\s/:@\"']*:)[^\s/@\"']+(?=@)"),
    re.compile(r"(?i)((?:password|passwd|token|secret|(?:api|access|private|secret)[_-]?key)[\"'\\]*\s*[=:]\s*)" + _VALUE),
    re.compile(r"(?i)(--?(?:password|passwd|token|secret|api-?key)\s+)(?=[!-~])" + _VALUE),
    re.compile(r"((?:비밀번호|암호|비밀값|토큰)\s*[=:]\s*)[!-~]+"),
]


def clean(value):
    """짝이 없는 반쪽 글자는 저장하거나 보낼 수 없어 물음표로 바꾼다."""
    try:
        json.dumps(value, ensure_ascii=False).encode("utf-8")
        return value
    except UnicodeEncodeError:
        return json.loads(json.dumps(value, ensure_ascii=False).encode("utf-8", "replace"))


def mask(value):
    """글, 목록, 사전 안의 비밀값으로 보이는 글을 가린다."""
    if isinstance(value, str):
        for r in _SECRETS:
            value = r.sub(lambda m: (m.group(1) if m.re.groups else "") + HIDDEN, value)
        return value
    if isinstance(value, list):
        return [mask(v) for v in value]
    if isinstance(value, dict):
        return {mask(k): mask(v) for k, v in value.items()}
    return value


def first_line(text, limit=80):
    line = next((x.strip() for x in str(text or "").splitlines() if x.strip()), "")
    return line if len(line) <= limit else line[:limit - 1] + "…"


# --- 자동 글 ---------------------------------------------------------------
_REMINDER = re.compile(r"^\s*<system-reminder[^>]*>.*?</system-reminder[^>]*>", re.S)
_AUTO = ("<task-notification", "<side-sessions-event", "<ci-monitor-event", "The app was quit while you were working.")


WEB_ANSWER = "사용자가 관제탑 웹에서 답함:"      # 이 글로 시작하는 답만 받아들이라고 사용자가 지침에 적었다(web-answer.md 9절)


def human_prompt(text):
    """사람이 쓴 지시면 그 글을, 앱이 스스로 보낸 글이면 빈 글을 돌려준다."""
    text = str(text or "")
    while True:
        cut = _REMINDER.sub("", text, count=1)
        if cut == text:
            break
        text = cut
    text = text.strip()
    return "" if text.startswith(_AUTO) else text



def by_user(text):
    """사용자가 직접 한 지시인가. 예약 작업과 다른 세션, 하위 작업이 보낸 글은 아니다."""
    return bool(human_prompt(text)) and not human_prompt(text).startswith(("<scheduled-task", "<agent-message", "<cross-session"))



_TASK = re.compile(r'<scheduled-task name="([^"\n]{1,200})"')


def scheduled(text):
    """앱의 예약 작업이 시작한 글이면 그 이름"""
    m = _TASK.match(human_prompt(text))
    return m.group(1) if m else ""


# --- 쉬운 제목 -------------------------------------------------------------
_TEST = re.compile(r"(?i)\b(?:pytest|unittest|jest|vitest|npm (?:run )?test|pnpm (?:run )?test|yarn test|gradlew(?:\.bat)?\s+\S*test\w*|mvn test|go test|cargo test|dotnet test)\b")
_PUSH = re.compile(r"(?i)\bgit\b[^|;&]*\bpush\b")
_DELETE = re.compile(r"(?i)(?:^|[\s;&|(`])(?:rm|del|rmdir|rd|Remove-Item)\s")
FAILURES = {
    "rate_limit": "사용 한도에 걸려 멈췄어요",
    "server_error": "서버 오류로 멈췄어요",
    "overloaded": "서버 오류로 멈췄어요",
    "authentication_failed": "로그인이나 결제를 확인해야 해요",
    "oauth_org_not_allowed": "로그인이나 결제를 확인해야 해요",
    "billing_error": "로그인이나 결제를 확인해야 해요",
}
WAITING_FOR = {
    "permission prompt": "권한 요청",
    "input needed": "선택 질문",
    "sandbox request": "실행 환경의 허락 요청",
    "worker request": "하위 작업의 요청",
    "dialog open": "열려 있는 창",
}


def _object_mark(word):
    """받침이 있으면 을, 없으면 를. 한글이 아니면 을(를)."""
    code = ord(word[-1]) - 0xAC00 if word else -1
    return "을(를)" if not 0 <= code < 11172 else "을" if code % 28 else "를"


def permission_title(tool, data):
    data = data if isinstance(data, dict) else {}
    if tool in ("Bash", "PowerShell"):
        cmd = str(data.get("command") or "")
        if _PUSH.search(cmd):
            return "원격 저장소에 올려도 될까요?"
        if _DELETE.search(cmd):
            return "파일을 지워도 될까요?"
        if _TEST.search(cmd):
            return "테스트를 실행해도 될까요?"
        said = first_line(mask(str(data.get("description") or "")), 60).rstrip(".")
        return f"{said}{_object_mark(said)} 실행해도 될까요?" if said else "명령을 실행해도 될까요?"
    if tool in ("Write", "Edit", "MultiEdit", "NotebookEdit"):
        name = PureWindowsPath(str(data.get("file_path") or data.get("notebook_path") or "")).name
        return f"{name}{_object_mark(name)} 고쳐도 될까요?" if name else "파일을 고쳐도 될까요?"
    if tool == "ExitPlanMode":
        return "이 계획대로 진행해도 될까요?"
    return "다른 앱의 기능을 써도 될까요?" if str(tool).startswith("mcp__") else "이 기능을 써도 될까요?"


def permission_code(tool, data):
    """제목 아래에 그대로 보일 원래 명령."""
    data = data if isinstance(data, dict) else {}
    if tool == "ExitPlanMode":
        return ""
    for key in ("command", "file_path", "notebook_path", "url", "pattern", "path"):
        if data.get(key):
            return str(data[key])
    return str(tool or "")


_RECOMMENDED = re.compile(r"\s*[(（\[]\s*(?:recommended|권장|추천)\s*[)）\]]\s*", re.I)


def split_recommended(label):
    """선택지 이름에서 (권장) 표시를 떼고, 있었는지 함께 돌려준다."""
    clean = _RECOMMENDED.sub(" ", str(label or "")).strip()
    return clean, clean != str(label or "").strip()


# --- 앱에서만 승인할 일 (docs/design/web-answer.md 5절) -----------------------
APP_ONLY = {
    "원격에 올리는 일": ["push", "푸시", "푸쉬", "pull request", "merge", "머지", "병합", "원격 저장소", "원격에", "원격으로", "깃허브", "깃헙", "github"],
    "밖으로 내보내는 일": ["배포", "deploy", "release", "릴리스", "출시", "publish", "게시", "공개", "발송", "전송", "메일",
                     "메시지 보내", "업로드",
                     "스토어", "서버에 올"],
    "돈이 드는 일": ["결제", "구매", "구독", "과금", "유료", "요금", "송금", "주문", "payment", "billing"],
    "계정이나 권한을 바꾸는 일": ["계정", "로그인", "권한", "비밀번호", "비밀값", "토큰", "api 키", "password", "secret", "token",
                       "credential"],
    "지우는 일": ["삭제", "지우", "지울", "제거", "초기화", "덮어쓰", "이력 재작성", "delete", "remove", "drop", "reset --hard",
              "force", "날릴까", "날려", "폐기", "없앨까", "없애", "truncate"],
}
# 다른 말의 일부로도 자주 나와서 앞뒤를 함께 보는 말
_MORE = {
    "원격에 올리는 일": re.compile(r"(?<![A-Za-z])pr(?![A-Za-z])", re.I),
    "밖으로 내보내는 일": re.compile(r"(?<![가-힣])보(?:낼까|내기|내도|내\s*(?:줘|볼|드릴|드려)|낸다)|(?:외부|바깥|밖)[가-힣]*\s*내보[내낼낸]"),
    "돈이 드는 일": re.compile(r"(?<![가-힣\d])(?:살까|사도\s*[될돼되]|사기로)"),
    "지우는 일": re.compile(r"(?<![가-힣])비(?:울까|우기|우고|워)|" + _DELETE.pattern.removeprefix("(?i)"), re.I),
}
# 막는 말이 들어 있어도 그 일을 하자는 뜻이 아닌 것. 한 줄 안에서 그대로 이어질 때만 뺀다.
# "push / 없음"처럼 선택지 둘이 붙어 보이거나 "하나 머지할까요"가 지워지지 않게 빈칸을 없애기 전에 본다
_NOT = re.compile(
    r"나머지|drop-?down|(?:en|work|rein)force|로그인\s?(?:할\s?때|하면|한\s?뒤|한\s?후|직후)|"
    r"(?<![가-힣A-Za-z])(?:" + "|".join(re.escape(w) for words in APP_ONLY.values() for w in words) + r")"
    r"[ ]?(?:기능|단추|버튼)?(?:은|는|이|을|를|도)?[ ]?(?:없음|없이(?!는)|없는|없다(?![면고])|없습니다|없어요|하지[ ]?않(?:음|기|고|는(?!다[면고])|아요|습니다)|안[ ](?:함|한다(?![면고])|합니다|해요))"
    r"(?![^.?!\n]{0,15}(?:해제|취소|말고|아니|풀|끄|끌|끕|바꾸|바꿀))", re.I)


def app_only(*texts):
    """앱에서만 승인할 일로 보이면 무슨 일인지, 아니면 빈 글을 돌려준다. 대소문자와 띄어쓰기는 가리지 않는다."""
    whole = "\n".join(str(t or "") for t in texts)
    whole = _NOT.sub(" . ", whole)
    flat = re.sub(r"\s+", "", whole).lower()
    for what, words in APP_ONLY.items():
        if any(w.replace(" ", "") in flat for w in words):
            return what
    return next((what for what, r in _MORE.items() if r.search(whole)), "")
