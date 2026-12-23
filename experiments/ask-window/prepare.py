"""선택 질문 창 규칙(W28) 시험 준비. 시험 폴더에 지어낸 연습 프로젝트와 규칙을 넣는다.

사용: python -X utf8 prepare.py on | off
on  시험 폴더의 CLAUDE.md를 보관하고 연습 프로젝트와 rule.md를 넣는다
off 시험 폴더를 비우고 보관한 CLAUDE.md를 되돌린다
"""
import json
import shutil
import sys
from datetime import date, timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parent
SANDBOX = HERE.parent / "connection" / "sandbox"
KEEP = HERE / "logs" / "sandbox-CLAUDE.md"


def records():
    kinds, today = ["공부", "운동", "집안일"], date.today()
    days = [0, 1, 2, 3, 5, 6, 8, 20, 45, 90, 200, 400]
    return [{"date": str(today - timedelta(days=d)), "kind": kinds[i % 3], "minutes": 20 + 5 * i} for i, d in enumerate(days)]


def on():
    if KEEP.exists():
        sys.exit("이미 켜져 있다")
    KEEP.parent.mkdir(exist_ok=True)
    shutil.copyfile(SANDBOX / "CLAUDE.md", KEEP)
    shutil.copytree(HERE / "project", SANDBOX, dirs_exist_ok=True)
    (SANDBOX / "app" / "records.json").write_text(json.dumps(records(), ensure_ascii=False, indent=1), encoding="utf-8")
    with (SANDBOX / "CLAUDE.md").open("a", encoding="utf-8", newline="\n") as f:
        f.write((HERE / "rule.md").read_text(encoding="utf-8"))
    print("켰다:", SANDBOX)


def off():
    if not KEEP.exists():
        sys.exit("켜져 있지 않다")
    for p in SANDBOX.iterdir():
        shutil.rmtree(p) if p.is_dir() else p.unlink()
    shutil.copyfile(KEEP, SANDBOX / "CLAUDE.md")
    KEEP.unlink()
    print("되돌렸다")


if __name__ == "__main__":
    {"on": on, "off": off}.get(sys.argv[1] if len(sys.argv) == 2 else "", lambda: sys.exit(__doc__))()
