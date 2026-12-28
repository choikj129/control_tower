"""SQLite 저장. 항목과 세션은 규칙(rules.py)이 들고 있고, 여기는 바뀐 것만 적는다. 비밀값은 규칙이 이미 가렸다."""
import json
import re
import secrets
import sqlite3
import struct
import threading
import zlib
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS session (
  id TEXT PRIMARY KEY, name TEXT, cwd TEXT, project TEXT, state TEXT, last_prompt TEXT, step TEXT, transcript_path TEXT,
  turn_started_at REAL, moved_at REAL, checked_at REAL, more TEXT);
CREATE TABLE IF NOT EXISTS item (
  key TEXT PRIMARY KEY, kind TEXT, project TEXT, session_id TEXT, title TEXT, detail TEXT, questions TEXT,
  doc_path TEXT, doc_no TEXT, merged_into TEXT, since REAL, urgent INTEGER DEFAULT 0, answer_in TEXT DEFAULT 'app',
  answer_why TEXT, answer_state TEXT, answered_in TEXT, state TEXT, gone_at REAL, gone_why TEXT, notified_at REAL,
  notify_skip TEXT, more TEXT);
CREATE TABLE IF NOT EXISTS event (at REAL, session_id TEXT, name TEXT, note TEXT);
CREATE TABLE IF NOT EXISTS source (name TEXT PRIMARY KEY, ok_at REAL, fail_at REAL, why TEXT);
CREATE TABLE IF NOT EXISTS logo (
  project TEXT PRIMARY KEY, auto_symbol INTEGER, auto_color INTEGER, symbol INTEGER, color INTEGER, image TEXT, tint TEXT);
CREATE TABLE IF NOT EXISTS overload (
  id INTEGER PRIMARY KEY, kind TEXT, began REAL, seen REAL, ended REAL, peak REAL, session_id TEXT, project TEXT, session TEXT,
  share REAL, defender REAL, told_at REAL, phone_at REAL, cause TEXT);
"""
SESSION = ["id", "name", "cwd", "project", "state", "last_prompt", "step", "transcript_path", "turn_started_at", "moved_at",
           "checked_at"]
SESSION_MORE = ["host_id", "desktop", "edited", "now_cwd", "asked_at", "did", "did_at", "task", "ran_at"]
ITEM = ["key", "kind", "project", "session_id", "title", "detail", "questions", "doc_path", "doc_no", "merged_into", "since",
        "urgent", "answer_in", "answer_why", "answer_state", "answered_in", "state", "gone_at", "gone_why", "notified_at",
        "notify_skip"]
ITEM_MORE = ["content", "settled"]
OVERLOAD = ["kind", "began", "seen", "ended", "peak", "session_id", "project", "session", "share", "defender", "told_at", "phone_at", "cause"]
JSON_COLUMNS = ("detail", "questions")
SYMBOLS, COLORS = 12, 8
MAX_IMAGE = 512 * 1024


class Store:
    def __init__(self, folder):
        self.folder = Path(folder)
        self.logos = self.folder / "logos"
        self.logos.mkdir(parents=True, exist_ok=True)
        self.lock = threading.RLock()
        self.db = sqlite3.connect(self.folder / "tower.db", check_same_thread=False, timeout=0.2)   # 잠겨 있으면 기다리지 않고 다음에 다시 적는다
        self.db.row_factory = sqlite3.Row
        self.db.executescript("PRAGMA journal_mode=WAL; PRAGMA secure_delete=ON;" + SCHEMA)
        if "tint" not in [r["name"] for r in self.db.execute("PRAGMA table_info(logo)")]:
            self.db.execute("ALTER TABLE logo ADD COLUMN tint TEXT")       # 전에 만든 자료
        if "cause" not in [r["name"] for r in self.db.execute("PRAGMA table_info(overload)")]:
            self.db.execute("ALTER TABLE overload ADD COLUMN cause TEXT")

    # --- 과부하 기록(W48) ----------------------------------------------------------
    def overload(self, on):
        """처음이면 넣고 번호를 적어 둔다. 다음부터는 그 줄을 고친다."""
        values = [on["top"] if c == "session_id" else on.get(c) for c in OVERLOAD]
        with self.lock, self.db:
            if on["id"] is None:
                on["id"] = self.db.execute(f"INSERT INTO overload ({','.join(OVERLOAD)}) VALUES ({','.join('?' * len(OVERLOAD))})", values).lastrowid
            else:
                self.db.execute(f"UPDATE overload SET {','.join(c + '=?' for c in OVERLOAD)} WHERE id=?", [*values, on["id"]])

    def overloads(self, since):
        with self.lock:
            return [dict(r) for r in self.db.execute("SELECT * FROM overload WHERE ended IS NOT NULL AND ended>=? ORDER BY began DESC", (since,))]

    def close_overloads(self):
        """꺼지면서 끝을 적지 못한 과부하는 마지막으로 잰 때에 끝난 것으로 본다."""
        with self.lock, self.db:
            self.db.execute("UPDATE overload SET ended=seen WHERE ended IS NULL")

    def close(self):
        with self.lock:
            self.db.close()

    # --- 항목과 세션 -------------------------------------------------------------
    @staticmethod
    def _row(d, columns, more):
        values = [json.dumps(d.get(c), ensure_ascii=False) if c in JSON_COLUMNS else d.get(c) for c in columns]
        return values + [json.dumps({c: d[c] for c in more if c in d}, ensure_ascii=False)]

    def save(self, board):
        """규칙이 바꾼 것만 적는다."""
        sessions, items = set(board.dirty_sessions), set(board.dirty_items)
        with self.lock, self.db:
            self.db.executemany(f"REPLACE INTO session VALUES ({','.join('?' * (len(SESSION) + 1))})",
                                [self._row(board.sessions[k], SESSION, SESSION_MORE) for k in sessions if k in board.sessions])
            self.db.executemany(f"REPLACE INTO item VALUES ({','.join('?' * (len(ITEM) + 1))})",
                                [self._row(board.items[k], ITEM, ITEM_MORE) for k in items if k in board.items])
            self.db.executemany("REPLACE INTO source VALUES (?,?,?,?)",
                                [(n, s["ok_at"], s["fail_at"], s["why"]) for n, s in board.source.items()])
        board.dirty_sessions -= sessions         # 저장이 끝난 것만 지운다
        board.dirty_items -= items

    def load(self):
        def rows(sql, columns):
            for r in self.db.execute(sql):
                d = {c: json.loads(r[c]) if c in JSON_COLUMNS else r[c] for c in columns}
                yield {**d, **json.loads(r["more"] or "{}")}
        with self.lock:
            return list(rows("SELECT * FROM session", SESSION)), list(rows("SELECT * FROM item", ITEM))

    def event(self, at, sid, name, note=""):
        with self.lock, self.db:
            self.db.execute("INSERT INTO event VALUES (?,?,?,?)", (at, sid, name, note))

    def drop(self, items, sessions, before):
        with self.lock, self.db:
            self.db.executemany("DELETE FROM item WHERE key=?", [(k,) for k in items])
            self.db.executemany("DELETE FROM session WHERE id=?", [(k,) for k in sessions])
            self.db.execute("DELETE FROM event WHERE at<?", (before,))
            self.db.execute("DELETE FROM overload WHERE seen<?", (before,))

    # --- 로고 -------------------------------------------------------------------
    def logo_of(self, project):
        with self.lock, self.db:
            r = self.db.execute("SELECT * FROM logo WHERE project=?", (project,)).fetchone()
            if r is None:
                used = [tuple(x) for x in self.db.execute("SELECT symbol, color FROM logo")]
                s, c = pick(used)
                try:
                    self.db.execute("INSERT INTO logo VALUES (?,?,?,?,?,'','')", (project, s, c, s, c))
                except sqlite3.OperationalError:
                    pass                         # 지금은 못 적어도 화면은 보여 준다
                return {"s": s, "c": c, "img": "", "tint": ""}
            image = r["image"] if r["image"] and (self.logos / r["image"]).is_file() else ""
            return {"s": r["symbol"], "c": r["color"], "img": image, "tint": r["tint"] if image else ""}

    def set_logo(self, project, symbol=None, color=None, image=None, reset=False, tint=None):
        """image는 PNG 바이트다. 심볼을 고르면 이미지는 쓰지 않는다.
        tint는 화면이 이미지에서 뽑은 "바탕색/글자색"이다. 비었으면 고른 색 짝을 쓰고, None이면 아직 뽑지 않은 것이다."""
        if tint is not None and not (isinstance(tint, str) and TINT.match(tint)):
            raise ValueError("고를 수 없는 색")
        self.logo_of(project)
        with self.lock, self.db:
            r = self.db.execute("SELECT * FROM logo WHERE project=?", (project,)).fetchone()
            new = {"symbol": r["symbol"], "color": r["color"], "image": r["image"], "tint": r["tint"]}
            if reset:
                new = {"symbol": r["auto_symbol"], "color": r["auto_color"], "image": "", "tint": ""}
            if symbol is not None:
                new.update(symbol=_between(symbol, SYMBOLS), image="", tint="")
            if color is not None:
                new.update(color=_between(color, COLORS), tint="")
            if image is not None:
                check_png(image)
                new["image"] = secrets.token_hex(12) + ".png"
                (self.logos / new["image"]).write_bytes(image)
                new["tint"] = tint
            elif tint and new["image"] and new["tint"] is None:
                new["tint"] = tint
            self.db.execute("UPDATE logo SET symbol=?, color=?, image=?, tint=? WHERE project=?",
                            (new["symbol"], new["color"], new["image"], new["tint"], project))
            if r["image"] and r["image"] != new["image"]:
                (self.logos / r["image"]).unlink(missing_ok=True)


def _between(n, top):
    if isinstance(n, bool) or not isinstance(n, int) or not 0 <= n < top:
        raise ValueError("고를 수 없는 번호")
    return n


def pick(used):
    """덜 쓴 심볼과 색을 앞에서부터 고른다. 짝은 96개까지 겹치지 않는다."""
    symbols = [sum(1 for s, _ in used if s == n) for n in range(SYMBOLS)]
    colors = [sum(1 for _, c in used if c == n) for n in range(COLORS)]
    pairs = [(s, c) for s in range(SYMBOLS) for c in range(COLORS)]
    free = [p for p in pairs if p not in set(used)] or pairs
    return min(free, key=lambda p: (symbols[p[0]], colors[p[1]], p))


def check_png(data):
    """이름만 PNG인 파일과 깨진 파일을 거절한다."""
    if len(data) > MAX_IMAGE:
        raise ValueError("이미지가 너무 커요")
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("PNG가 아니에요")
    at, names = 8, []
    while at + 12 <= len(data):
        size, name = struct.unpack(">I4s", data[at:at + 8])
        body = data[at + 8:at + 8 + size]
        if len(body) != size or data[at + 8 + size:at + 12 + size] != struct.pack(">I", zlib.crc32(name + body)):
            raise ValueError("이미지가 깨졌어요")
        if not names and (name != b"IHDR" or not all(0 < n <= 512 for n in struct.unpack(">II", body[:8]))):
            raise ValueError("이미지 크기가 맞지 않아요")
        names.append(name)
        at += 12 + size
        if name == b"IEND":
            break
    if not names or names[-1] != b"IEND" or b"IDAT" not in names or at != len(data):
        raise ValueError("이미지가 깨졌어요")


LOGO_NAME = re.compile(r"^[0-9a-f]{24}\.png$")
TINT = re.compile(r"^#[0-9a-f]{6}/#[0-9a-f]{6}\Z")
