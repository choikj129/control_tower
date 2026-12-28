"""바깥을 주기적으로 읽는 곳: 세션 상태(`claude agents --json`), 결정 문서, 앱 세션의 ID. 모두 읽기만 한다."""
import json
import os
import shutil
import subprocess
from pathlib import Path

from . import docs
from .rules import norm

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


def at_split(tree):
    """이 worktree가 본 폴더의 브랜치와 갈라진 때의 결정 문서. git을 읽지 못하면 None."""
    def git(*args):
        p = subprocess.run(["git", "-C", str(tree), *args], capture_output=True, timeout=2, creationflags=NO_WINDOW)
        return p.stdout.decode("utf-8", "replace") if p.returncode == 0 else ""
    try:
        base = git("merge-base", "HEAD", "main-worktree/HEAD").strip()
        return git("show", f"{base}:docs/decision.md") if base else None
    except (OSError, subprocess.SubprocessError):
        return None


class Docs:
    """결정 문서의 수정 시각을 보고 바뀐 것만 읽는다. worktree의 문서는 거기서 새로 생긴 것만 준다(W50)."""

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
            elif not other and (p / ".git").is_dir():
                try:
                    copies = {norm(t): t / "docs" / "decision.md" for t in trees(p)}
                except (OSError, ValueError):
                    continue
                for t in copies.values():        # `C:\project` 바로 아래에 있는 worktree는 그 자리에서 이미 읽는다
                    if t.is_file() and norm(t.parents[2]) != norm(self.root):
                        out[str(t)] = (p.name, p)
        return out

    @staticmethod
    def _mark(path, main):
        """문서가 바뀌었는지 볼 값. worktree의 문서는 본 폴더의 문서와 커밋이 바뀌어도 다시 견준다."""
        def one(p):
            try:
                st = os.stat(p)
                return st.st_mtime_ns, st.st_size
            except OSError:
                return None
        own = one(path)
        return own and (own, *(one(main / x) for x in ("docs/decision.md", ".git/logs/HEAD"))) if main else own

    def only_new(self, path, main, parsed):
        """갈라질 때 복사해 온 것을 뺀다. 본 폴더에서 이미 답한 질문이 되살아나거나 두 번 나오지 않게 한다."""
        def cut(old):
            for k in ("questions", "assumptions"):
                titles = {x["title"] for x in old[k]}
                parsed[k] = [x for x in parsed[k] if x["title"] not in titles]
        here, error = self.read(main / "docs" / "decision.md")
        if not error:
            cut(here)
        if parsed["questions"] or parsed["assumptions"]:
            try:                                 # git을 읽지 못하면 빼지 않는다. 빠뜨리는 것보다 옛 질문이 보이는 편이 낫다
                cut(docs.parse(at_split(Path(path).parents[1]) or ""))
            except docs.Unreadable:
                pass
        return parsed

    def changed(self):
        """(경로, 프로젝트, 읽은 것, 오류)를 바뀐 문서마다 돌려준다. 없어진 문서는 읽은 것이 None이고 오류가 없다."""
        now = self.paths()
        for gone in [p for p in self.seen if p not in now]:
            del self.seen[gone]
            yield gone, "", None, ""
        for path, (project, known) in now.items():
            main = known if isinstance(known, Path) else None
            mark = self._mark(path, main)
            if not mark or self.seen.get(path) == mark:
                continue
            parsed, error = self.read(path, known)
            if main and parsed:
                parsed = self.only_new(path, main, parsed)
            elif main and error == self.read(main / "docs" / "decision.md")[1]:
                error = ""                       # 본 폴더의 문서도 같은 까닭으로 못 읽는다. 한 번만 알린다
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
