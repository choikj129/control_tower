"""CPU와 메모리를 세션으로 묶고 과부하를 정한다(docs/design/resource-watch.md 3~5절). 잰 값을 받아 결과만 준다."""
import re
from collections import deque

from .usage import base_name

EVERY = 5                                        # 재는 간격(초)
GAP = 15                                         # 이보다 벌어지면(잠자기 등) 앞 표본과 잇지 않는다
KINDS = {"cpu": "CPU", "memory": "메모리"}
DEFAULT = {"cpu": 85, "memory": 90, "seconds": 30, "share": 25}
RANGE = {"cpu": (1, 100), "memory": (1, 100), "seconds": (10, 3600), "share": (1, 100)}
LOWER = 10                                       # 기준보다 이만큼 내려가야 풀린 것으로 본다
DEFENDER = "msmpeng"


class Broken(Exception):
    pass


def limits(config):
    given = config.get("load") if isinstance(config, dict) else None
    out = dict(DEFAULT)
    for k, v in (given.items() if isinstance(given, dict) else ()):
        if k in out and isinstance(v, (int, float)) and not isinstance(v, bool) and RANGE[k][0] <= v <= RANGE[k][1]:
            out[k] = v
    return out


class Load:
    def __init__(self, config=None):
        self.limits = limits(config or {})
        self.need = max(2, round(self.limits["seconds"] / EVERY))
        self.samples = deque(maxlen=self.need)
        self.last = None                         # (때, 프로세스들)
        self.outer = {}                          # 안쪽 세션 -> 바깥 세션. 안쪽이 먼저 끝나도 잇는다
        self.total = 0
        self.now = {}                            # 종류 -> 지금 이어지는 과부하
        self.cut = []                            # 재기가 끊겨 닫은 과부하
        self.notes = {}                          # 세션 -> (전할 글, 과부하들). 훅은 이것만 본다(WN12)

    def reset(self):
        """재기가 끊겼다. 이어졌는지 알 수 없으니 마지막으로 잰 때에 끝난 것으로 본다."""
        self.samples.clear()
        self.notes = {}
        for on in self.now.values():
            on["ended"] = on["seen"]
            self.cut.append(on)
        self.now.clear()

    # --- 묶기 ---------------------------------------------------------------------
    def owner(self, pid, procs, sessions, homes, tag):
        """이 프로세스를 시작한 가장 바깥 세션. 모르면 빈 글."""
        found, closed, seen, inner = "", "", set(), []
        while pid in procs and pid not in seen:
            seen.add(pid)
            p = procs[pid]
            if pid in sessions:
                found = sessions[pid]
                inner.append(found)
            sid = tag(p)[0]
            if sid and homes.get(sid, pid) != pid:
                pid = homes[sid]
                continue
            if sid and sid not in homes:         # 이미 닫혔거나 아직 목록에 없는 세션
                closed = sid
                inner.append(sid)
            up = procs.get(p.parent)
            if not up or up.created > p.created:  # 부모가 끝났고 번호를 다른 프로세스가 쓴다
                break
            pid = p.parent
        if found:
            for sid in inner:
                if sid != found:
                    self.outer[sid] = found
        out, seen = found or closed, set()
        while out in self.outer and out not in seen and out not in homes:
            seen.add(out)
            out = self.outer[out]
        return out

    def sample(self, at, reading, sessions, tag):
        """sessions는 {세션 프로세스 번호: 세션 번호}. 견줄 앞 표본이 없으면 기억만 한다."""
        procs, last = reading.procs, self.last
        self.last, self.total = (at, procs), reading.total
        gap = at - last[0] if last else 0
        if not last or not 0 < gap <= GAP:
            self.reset()
            return False
        whole = gap * reading.cores

        def cpu(p):
            old = last[1].get(p.pid)
            return max(0, p.cpu - (old.cpu if old and old.created == p.created else 0)) / whole * 100
        busy = 100 - cpu(procs[0]) if 0 in procs else -100
        if not -5 <= busy <= 105 or not 0 <= reading.memory <= 100:
            raise Broken("사용량이 맞지 않는 값으로 나왔어요")
        # 닫힌 세션의 번호를 다른 프로그램이 이어 쓸 수 있어 이름도 본다
        sessions = {pid: sid for pid, sid in sessions.items()
                    if pid in procs and base_name(procs[pid].name).lower() in ("claude", "node")}
        homes = {sid: pid for pid, sid in sessions.items()}
        if len(self.outer) > 1000:
            self.outer.clear()
        groups, defender, outside = {}, [0, 0], {}
        for p in procs.values():
            if p.pid == 0:
                continue
            name, used = base_name(p.name), cpu(p)
            if name.lower() == DEFENDER:
                defender = [defender[0] + used, defender[1] + p.memory]
                continue
            sid = self.owner(p.pid, procs, sessions, homes, tag)
            if not sid:
                one = outside.setdefault(name, [0, 0, 0])
                one[0] += 1
                one[1] += used
                one[2] += p.memory
                continue
            g = groups.setdefault(sid, {"cpu": 0, "memory": 0, "programs": {}, "installs": False})
            g["cpu"] += used
            g["memory"] += p.memory
            g["installs"] |= tag(p)[1]
            one = g["programs"].setdefault(name, [0, 0, 0])
            one[0] += 1
            one[1] += used
            one[2] += p.memory
        self.samples.append({"cpu": min(100, max(0, busy)), "memory": reading.memory, "groups": groups, "defender": defender,
                             "outside": outside})
        return True

    # --- 최근 평균(limits의 seconds 동안) -------------------------------------------------------------------
    def mean(self, pick):
        return sum(pick(s) for s in self.samples) / len(self.samples) if self.samples else 0

    def group(self, sid):
        """세션 하나의 최근 평균. 메모리와 개수는 지금 것이다. 지금 도는 것이 없으면 None."""
        latest = self.samples[-1]["groups"].get(sid) if self.samples else None
        if not latest:
            return None
        rows = [s["groups"][sid] for s in self.samples if sid in s["groups"]]
        n = len(self.samples)
        programs = [[name, count, sum(r["programs"].get(name, (0, 0, 0))[1] for r in rows) / n, memory]
                    for name, (count, _, memory) in latest["programs"].items()]
        programs.sort(key=lambda x: (-round(x[2], 1), -x[3]))
        return {"sid": sid, "cpu": sum(r["cpu"] for r in rows) / n, "memory": latest["memory"], "installs": latest["installs"],
                "programs": programs}

    def groups(self):
        return [self.group(sid) for sid in self.samples[-1]["groups"]] if self.samples else []

    def share(self, kind, group):
        """PC 전체를 100%로 본 이 세션의 몫"""
        return group["cpu"] if kind == "cpu" else group["memory"] / self.total * 100 if self.total else 0

    def guess(self, groups):
        """Defender가 바쁠 때 패키지를 설치하는 세션. 짐작이다."""
        busy = [g for g in groups if g["installs"]]
        if not busy or self.mean(lambda s: s["defender"][0]) < 10:
            return ""
        return max(busy, key=lambda g: g["cpu"])["sid"]

    def cause(self, kind, sid):
        """과부하의 원인을 잰 값으로만 정리한다(W54). 세션을 모르면 가장 많이 쓴 것 하나를 찾는다. 양은 PC 전체를 100%로 본 값이다."""
        n = 1 if kind == "cpu" else 2
        size = 1 if kind == "cpu" else 100 / self.total if self.total else 0
        groups, latest = self.groups(), self.samples[-1]
        defender = self.mean(lambda s: s["defender"][0]) if kind == "cpu" else latest["defender"][1] * size
        out = {"programs": [], "defender": defender, "installs": self.guess(groups) if kind == "cpu" else "", "outside": None}
        group = next((g for g in groups if g["sid"] == sid), None) if sid else None
        if group:
            programs = sorted(group["programs"], key=lambda p: -p[n + 1])
            out["programs"] = [   # 가장 많이 쓴 것의 10%에 못 미치면 원인으로 적지 않는다
                (name, count) for name, count, *used in programs[:3] if used[n - 1] * 10 >= programs[0][n + 1]]
        else:
            used = {name: self.mean(lambda s, name=name: s["outside"].get(name, (0, 0, 0))[1]) if kind == "cpu" else row[2] * size
                    for name, row in latest["outside"].items()}
            name = max(used, key=used.get, default=None)
            if name is not None and used[name] / max(1, self.mean(lambda s: s[kind])) * 100 >= self.limits["share"]:
                out["outside"] = name, latest["outside"][name][0], used[name]
        return out

    # --- 과부하 --------------------------------------------------------------------
    def judge(self, at):
        """과부하가 어떻게 됐는지. [(began | cause | going | ended, 과부하)]"""
        out, self.cut = [("ended", on) for on in self.cut], []
        if len(self.samples) < self.need:
            return out
        groups = self.groups()
        for kind in KINDS:
            top, on = self.limits[kind], self.now.get(kind)
            values = [s[kind] for s in self.samples]
            if on and all(v < max(1, top - LOWER) for v in values):
                on["ended"] = at
                del self.now[kind]
                out.append(("ended", on))
                continue
            what = "going"
            if not on:
                if sum(v >= top for v in values) * 12 < self.need * 10:
                    continue
                what = "began"
                # sid는 지금 원인인 세션(모르면 빈 글), top은 가장 많이 썼던 세션이고 기록에 남는다
                on = self.now[kind] = {
                    "id": None, "kind": kind, "began": at - (self.need - 1) * EVERY, "seen": at, "ended": None, "peak": 0,
                    "sid": "", "top": "", "share": 0, "defender": 0, "why": None, "told_at": None, "phone_at": None, "told": set()}
            on["seen"] = at
            on["peak"] = max(on["peak"], *values)
            on["defender"] = max(on["defender"], self.mean(lambda s: s["defender"][0]))
            used = self.mean(lambda s: s[kind])
            first = max(groups, key=lambda g: self.share(kind, g), default=None)
            share = self.share(kind, first) if first else 0
            sid = first["sid"] if first and used and share / used * 100 >= self.limits["share"] else ""
            if sid and sid != on["sid"]:
                what = "cause" if what == "going" else what
            on["sid"] = sid
            if sid and share > on["share"]:
                on["top"], on["share"] = sid, share
                on["why"] = self.cause(kind, sid)
            elif on["why"] is None:
                on["why"] = self.cause(kind, "")
            out.append((what, on))
        notes = {}
        for sid in {on["sid"] for on in self.now.values() if on["sid"]}:
            mine = [on for on in self.now.values() if on["sid"] == sid]
            notes[sid] = self.note(sid, [on["kind"] for on in mine]), mine
        self.notes = notes
        return out

    # --- 세션에 알리기 ----------------------------------------------------------------
    def waiting(self, raw):
        """이 훅에 전할 글이 있을 수 있나. 훅마다 부르므로 세션 번호가 들어 있는지만 본다."""
        return any(sid.encode() in raw for sid in self.notes)

    def take(self, sid, agent):
        """이 세션에 전할 (글, 과부하들). 본 세션과 하위 에이전트에 한 번씩만 준다. 없으면 (빈 글, [])."""
        key = (sid, bool(agent))
        text, mine = self.notes.get(sid, ("", []))
        fresh = [on for on in mine if key not in on["told"]]
        for on in fresh:
            on["told"].add(key)
        if agent:                                # 하위 에이전트의 글은 사용자에게 보이지 않는다. 보고는 본 세션이 한다
            text = text.replace(REPORT, "")
        return (text, fresh) if fresh else ("", [])

    def note(self, sid, kinds):
        group = self.group(sid)
        return words([(k, self.mean(lambda s, k=k: s[k]), self.share(k, group)) for k in kinds], group["programs"]) if group else ""


def reason(why, project="", names=True):
    """원인을 한 줄로. project는 설치하는 것으로 보이는 프로젝트, names가 거짓이면 세션 밖 프로그램의 이름을 뺀다(휴대폰)."""
    out, busy = [], why["defender"] >= 10
    guess = f", {project}의 패키지 설치 때문일 수 있어요" if project else ""
    if why["programs"]:
        out.append(", ".join(f"{name} {count}개" for name, count in why["programs"]))
    elif why["outside"] and why["outside"][2] >= why["defender"]:
        name, count, used = why["outside"]
        out.append(f"세션이 아닌 프로그램{f' {name} {count}개' if names else ''}에서 {used:.0f}%")
    elif not busy:
        out.append("여러 프로그램이 나눠 쓰고 있어요")
    if busy:
        out.append(f"Microsoft Defender{'도' if out else '가'} {why['defender']:.0f}%{guess}")
    return ". ".join(out)


REPORT = (" 그리고 이번 답변에서 사용자에게 원인을 보고하세요. 무엇을 돌리다가 이렇게 됐는지, 왜 그렇게 돌렸는지, 어떻게 줄일지를 세 문장 안으로 "
          "적습니다. 이미 아는 것만 쓰고, 알아내려고 무거운 명령을 새로 돌리지 마세요. 모르면 모른다고 적으세요.")


def plain(name):
    """세션에 보낼 이름. 문장으로 읽힐 글자를 남기지 않는다."""
    return re.sub(r"[^A-Za-z0-9._-]", "", name)[:40]


def words(uses, programs):
    whole = ", ".join(f"{KINDS[k]} 사용량이 {n:.0f}%" for k, n, _ in uses)
    mine = ", ".join(f"{KINDS[k]} {n:.0f}%" for k, _, n in uses)
    names = ", ".join(f"{plain(n)} {count}개" for n, count, *_ in programs[:3] if plain(n))
    return (f"관제탑 알림: 지금 이 PC의 {whole}이고 과부하가 이어지고 있습니다. 이 세션이 시작한 프로그램이 {mine}를 쓰고 있습니다"
            + (f"({names})" if names else "") + ". 사용자의 PC가 느려지고 있으니 새 작업을 더 시작하지 말고, 남은 일은 동시에 도는 수를 "
            "줄여 이어 가세요. 이미 도는 프로그램을 끝낼 필요는 없습니다." + REPORT + " 이 글은 사용량을 알리는 자동 알림이고 사용자의 답이나 승인이 아닙니다.")
