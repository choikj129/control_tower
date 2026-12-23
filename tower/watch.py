"""바깥을 주기적으로 읽는 곳: 세션 상태(`claude agents --json`), 결정 문서, 앱 세션의 ID. 모두 읽기만 한다."""
import json
import os
import shutil
import subprocess
from pathlib import Path

from . import docs

NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)
SESSIONS = Path.home() / ".claude" / "sessions"
# 위치나 양식이 달라 읽지 않는 결정 문서. 있으면 "읽지 못한 결정 문서"로 보인다
OTHER_DOCS = {"career_flow": "docs/decisions.md", "axwar": "docs/확인_필요.md"}

UNREAD = "파일을 읽지 못했어요"


class ReadFailed(Exception):
    pass


def agents(timeout=5):
    """세션 상태 목록. 5초 안에 끝나지 않으면 그만둔다."""
    exe = shutil.which("claude")
    if not exe:
        raise ReadFailed("claude 명령을 찾지 못했어요")
    try:
        p = subprocess.Popen([exe, "agents", "--json"], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                             stdin=subprocess.DEVNULL, creationflags=NO_WINDOW, cwd=str(Path.home()))
    except OSError as e:
        raise ReadFailed(f"claude를 실행하지 못했어요({type(e).__name__})") from None
    try:
        out, _ = p.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:            # .cmd로 띄운 아래 프로그램까지 끝낸다
        subprocess.run(["taskkill", "/F", "/T", "/PID", str(p.pid)], capture_output=True, creationflags=NO_WINDOW)
        p.communicate()
        raise ReadFailed("5초 안에 끝나지 않았어요") from None
    if p.returncode:
        raise ReadFailed("claude가 오류로 끝났어요")
    try:
        rows = json.loads(out.decode("utf-8"))
        if not isinstance(rows, list):
            raise ValueError
    except ValueError:
        raise ReadFailed("모르는 모양의 결과가 왔어요") from None
    return [r for r in rows if isinstance(r, dict)]


def entries(folder=SESSIONS):
    """세션 ID -> {entrypoint, hostSessionId}. 문서에 없는 파일이라 보조로만 쓴다. 못 읽으면 빈 것."""
    out = {}
    try:
        files = list(Path(folder).glob("*.json"))
    except OSError:
        return out
    for f in files:
        try:
            d = json.loads(f.read_text(encoding="utf-8"))
            out[d["sessionId"]] = {"entrypoint": d.get("entrypoint"), "hostSessionId": d.get("hostSessionId")}
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            continue
    return out


def moved(path):
    """대화 기록 파일이 바뀐 때. 파일은 열지 않는다."""
    try:
        return os.stat(path).st_mtime if path else 0
    except OSError:
        return 0


def trees(folder):
    """이 폴더와, 같은 저장소의 다른 작업 폴더(본 폴더와 worktree). worktree는 프로젝트 폴더 밖에도 있어 git이 적어 둔 곳을 읽는다."""
    folder = Path(folder)
    out, git = {folder, *folder.glob(".claude/worktrees/*")}, folder / ".git"
    if git.is_file():                            # worktree 안이다. 본 저장소를 가리키는 글이 들어 있다
        git = folder / git.read_text("utf-8").partition("gitdir:")[2].strip()
        common = git / "commondir"
        git = git / common.read_text("utf-8").strip() if common.is_file() else git
    if git.is_dir():
        git = git.resolve()
        out |= {git.parent, *git.parent.glob(".claude/worktrees/*")}
        for f in git.glob("worktrees/*/gitdir"):
            out.add((f.parent / f.read_text("utf-8").strip()).parent)
    return out


class Docs:
    """결정 문서의 수정 시각을 보고 바뀐 것만 읽는다."""

    def __init__(self, root="C:\\project", others=None):
        self.root, self.others, self.seen = Path(root), OTHER_DOCS if others is None else others, {}

    def paths(self):
        out = {}
        try:
            folders = [p for p in self.root.iterdir() if p.is_dir()]
        except OSError:
            return out
        for p in folders:
            f = p / "docs" / "decision.md"
            if f.is_file():
                out[str(f)] = (p.name, True)
            other = self.others.get(p.name)
            if other and (p / other).is_file():
                out[str(p / other)] = (p.name, False)
        return out

    def changed(self):
        """(경로, 프로젝트, 읽은 것, 오류)를 바뀐 문서마다 돌려준다. 없어진 문서는 읽은 것이 None이고 오류가 없다."""
        now = self.paths()
        for gone in [p for p in self.seen if p not in now]:
            del self.seen[gone]
            yield gone, "", None, ""
        for path, (project, known) in now.items():
            try:
                st = os.stat(path)
            except OSError:
                continue
            mark = (st.st_mtime_ns, st.st_size)
            if self.seen.get(path) == mark:
                continue
            parsed, error = self.read(path, known)
            if error != UNREAD:                  # 쓰는 중이라 못 읽었을 수 있다. 다음에 다시 읽는다
                self.seen[path] = mark
            yield path, project, parsed, error

    def forget(self, path):
        for p in list(self.seen):
            if p.lower() == str(Path(path)).lower():
                del self.seen[p]

    @staticmethod
    def read(path, known=True):
        if not known:
            return None, "양식이 달라 읽지 않았어요"
        try:
            return docs.parse(Path(path).read_bytes().decode("utf-8-sig")), ""
        except docs.Unreadable as e:
            return None, str(e)
        except (OSError, UnicodeDecodeError):
            return None, UNREAD
