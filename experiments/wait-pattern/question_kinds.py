"""관제탑 기록에서 기다리는 일을 종류별로 센다. 숫자만 보이고 질문의 글은 보이지 않는다.
쓰는 법: python -X utf8 experiments/wait-pattern/question_kinds.py [시작일 YYYY-MM-DD] [끝일] [tower.db 경로]
끝일은 그날을 넣지 않는다. 낱말로 나누므로 대략값이다(docs/research/question-pattern.md)."""
import collections
import datetime
import re
import sqlite3
import sys
from pathlib import Path

DB = Path(__file__).resolve().parents[2] / "data" / "tower.db"
GIT, RESTART = "push·PR·병합·커밋 승인", "관제탑·앱 다시 켜기"
RULES = [                                        # 위에서부터 먼저 맞는 것
    (GIT, r"push|PR|병합|합칠|합치|커밋|원격|브랜치|GitHub에 (?:어|올)|올려도"),
    (RESTART, r"다시 켜|껐다 켜|다시 켤"),
    ("사용자가 한 일 확인", r"셨나요|보이나요|같은가요|왔나요|맞나요|사라졌나요|했어요|로그인"),
    ("다음 단계 고르기", r"다음으로 무엇|무엇부터|어떤 방식으로 (?:진행|만들|합칠)|어떻게 진행|어디까지|어떤 범위|어떻게 할까요|어떻게 처리"),
    ("디자인·기획 확정", r"확정|디자인|견본|시안|모양|요구사항|기획|설계를 시작"),
]
REST = "내용 고르기와 이어서 할지"
KINDS = [("permission", "권한"), ("question", "창"), ("proposal", "마무리"), ("closing", "멈춤"), ("decision", "결정 문서")]


def kind_of(row):
    if row["kind"] == "permission":
        detail = str(row["detail"] or "")
        if re.search(r"tower (?:stop|autostart)|wscript", detail):
            return RESTART
        return GIT if "원격 저장소" in str(row["title"] or "") else "그 밖의 권한"
    return next((name for name, rule in RULES if re.search(rule, str(row["title"] or ""))), REST)


def main(args):
    day = lambda s: datetime.datetime.strptime(s, "%Y-%m-%d").timestamp()
    since = day(args[0]) if args else 0
    until = day(args[1]) if len(args) > 1 else 1e18
    db = sqlite3.connect("file:" + str(args[2] if len(args) > 2 else DB).replace("\\", "/") + "?mode=ro", uri=True)
    db.row_factory = sqlite3.Row
    rows = db.execute("select kind, title, detail, since from item where since >= ? and since < ? and kind != 'done'", (since, until)).fetchall()
    days = len({datetime.datetime.fromtimestamp(r["since"]).date() for r in rows})
    count = collections.defaultdict(collections.Counter)
    for r in rows:
        count[kind_of(r)][r["kind"]] += 1
    print("종류 | " + " | ".join(n for _, n in KINDS) + " | 합계")
    for name, c in sorted(count.items(), key=lambda x: -sum(x[1].values())):
        print(f"{name} | " + " | ".join(str(c[k]) for k, _ in KINDS) + f" | {sum(c.values())}")
    print(f"합계 {len(rows)}건, 기록이 있는 날 {days}일, 하루 {len(rows) / max(1, days):.0f}건")


if __name__ == "__main__":
    main(sys.argv[1:])
