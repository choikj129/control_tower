"""Windows에서 프로세스의 CPU와 메모리를 읽는다. 읽기만 하고 관리자 권한이 필요 없다(docs/design/resource-watch.md 2, 3절).
다른 프로세스의 환경변수에서는 세션 번호 하나만, 명령줄에서는 패키지 설치인지만 꺼내고 나머지는 바로 버린다(WN13)."""
import ctypes as C
import os
import re
from collections import namedtuple
from ctypes import wintypes as W

Proc = namedtuple("Proc", "pid parent name created cpu memory")          # created는 100ns, cpu는 초, memory는 바이트
Reading = namedtuple("Reading", "procs memory total cores")               # memory는 PC 전체의 사용률(%), total은 바이트
KEY = "CLAUDE_CODE_SESSION_ID=".encode("utf-16-le")
SESSION_ID = re.compile(r"[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}")
RUNNERS = {"node", "python", "py", "pip", "npm", "pnpm", "yarn", "bun"}
_VALUE = r"(?!-|(?:run|run-script|test|exec|start|x|dlx)\s)\S+\s+"        # 옵션에 딸린 값. 다른 명령이면 설치가 아니다
INSTALL = re.compile(r"\b(npm|pnpm|yarn|bun)(-cli)?(\.c?js|\.exe|\.cmd)?[\"']?\s+(--?\S+\s+(" + _VALUE + r")??)*(install|ci|add|i)(\s|$)"
                     r"|\bpip3?(\.exe)?[\"']?\s+install\b", re.I)
TOO_SMALL, DENIED = 0xC0000004, 5


class Failed(Exception):
    pass


class _Text(C.Structure):
    _fields_ = [("size", W.USHORT), ("most", W.USHORT), ("at", C.c_void_p)]


class _Row(C.Structure):
    _fields_ = [("next", W.ULONG), ("threads", W.ULONG), ("private", C.c_longlong), ("faults", W.ULONG), ("peak", W.ULONG),
                ("cycles", C.c_ulonglong), ("created", C.c_longlong), ("user", C.c_longlong), ("kernel", C.c_longlong),
                ("name", _Text), ("priority", W.LONG), ("pid", C.c_void_p), ("parent", C.c_void_p)]


class _Memory(C.Structure):
    _fields_ = [("size", W.DWORD), ("load", W.DWORD)] + [(n, C.c_ulonglong) for n in ("total", "free", "a", "b", "c", "d", "e")]


class Reader:
    def __init__(self):
        if C.sizeof(C.c_void_p) != 8:
            raise Failed("64비트 Python이 필요해요")
        self.nt, self.k = C.WinDLL("ntdll"), C.WinDLL("kernel32", use_last_error=True)
        self.nt.NtQuerySystemInformation.argtypes = [W.ULONG, C.c_void_p, W.ULONG, C.POINTER(W.ULONG)]
        self.nt.NtQueryInformationProcess.argtypes = [C.c_void_p, W.ULONG, C.c_void_p, W.ULONG, C.c_void_p]
        self.k.OpenProcess.restype, self.k.OpenProcess.argtypes = C.c_void_p, [W.DWORD, W.BOOL, W.DWORD]
        self.k.CloseHandle.argtypes = [C.c_void_p]
        self.k.ReadProcessMemory.argtypes = [C.c_void_p, C.c_void_p, C.c_void_p, C.c_size_t, C.POINTER(C.c_size_t)]
        self.k.GlobalMemoryStatusEx.argtypes = [C.POINTER(_Memory)]
        self.size, self.cores = 1 << 20, os.cpu_count() or 1
        self.tags = {}                           # (번호, 시작 시각) -> (세션 번호, 패키지 설치인가)

    def read(self):
        memory = _Memory(size=C.sizeof(_Memory))
        if not self.k.GlobalMemoryStatusEx(C.byref(memory)):
            raise Failed("메모리 사용량을 읽지 못했어요")
        procs = self._procs()
        alive = {(p.pid, p.created) for p in procs.values()}
        self.tags = {k: v for k, v in self.tags.items() if k in alive}
        return Reading(procs, memory.load, memory.total, self.cores)

    def _procs(self):
        for _ in range(5):
            buffer, need = C.create_string_buffer(self.size), W.ULONG()
            code = self.nt.NtQuerySystemInformation(5, buffer, self.size, C.byref(need)) & 0xFFFFFFFF
            if code != TOO_SMALL:
                break
            self.size = need.value + (1 << 18)
        if code:
            raise Failed("프로세스 목록을 읽지 못했어요")
        out, base, at = {}, C.addressof(buffer), 0
        while True:
            r = _Row.from_address(base + at)
            name = C.wstring_at(r.name.at, r.name.size // 2) if r.name.at else ""
            pid = r.pid or 0
            out[pid] = Proc(pid, r.parent or 0, name, r.created, (r.user + r.kernel) / 1e7, r.private)
            if not r.next:
                return out
            at += r.next

    def tag(self, proc):
        """(시작한 세션의 번호, 패키지 설치인가). 프로세스마다 한 번만 읽는다."""
        key = (proc.pid, proc.created)
        if key not in self.tags:
            try:
                self.tags[key] = self._look(proc) if proc.pid > 4 else ("", False)
            except OSError as e:
                if e.errno != DENIED:            # 막 시작했거나 끝나는 중이다. 다음에 다시 읽는다
                    return "", False
                self.tags[key] = "", False
        return self.tags[key]

    def _look(self, proc):
        handle = self.k.OpenProcess(0x1010, False, proc.pid)               # 정보 조금 읽기, 메모리 읽기
        if not handle:
            raise OSError(C.get_last_error(), "열지 못함")
        try:
            basic = (C.c_void_p * 6)()
            if self.nt.NtQueryInformationProcess(handle, 0, basic, C.sizeof(basic), None) or not basic[1]:
                raise OSError(0, "정보를 읽지 못함")
            params = self._number(handle, basic[1] + 0x20)
            size = min(self._number(handle, params + 0x3F0), 1 << 20)
            block = self._bytes(handle, self._number(handle, params + 0x80), size)
            at = block.find(KEY)
            found = block[at + len(KEY):at + len(KEY) + 72].decode("utf-16-le", "replace") if at >= 0 else ""
            installs = False
            if base_name(proc.name).lower() in RUNNERS:
                size = self._number(handle, params + 0x70) & 0xFFFF
                line = self._bytes(handle, self._number(handle, params + 0x78), size).decode("utf-16-le", "replace")
                installs = bool(INSTALL.search(line))
            return found if SESSION_ID.fullmatch(found) else "", installs
        finally:
            self.k.CloseHandle(handle)

    def _bytes(self, handle, at, size):
        buffer, got = C.create_string_buffer(size), C.c_size_t()
        if not self.k.ReadProcessMemory(handle, at, buffer, size, C.byref(got)):
            raise OSError(0, "읽지 못함")        # 끝나는 중일 수 있어 권한 없음으로 세지 않는다
        return buffer.raw[:got.value]

    def _number(self, handle, at):
        return int.from_bytes(self._bytes(handle, at, 8), "little")


def base_name(name):
    return name[:-4] if name.lower().endswith(".exe") else name
