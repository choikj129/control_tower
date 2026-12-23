"""하루 기록을 읽어 보여 준다."""
import json
from pathlib import Path

RECORDS = Path(__file__).with_name("records.json")


def load():
    return json.loads(RECORDS.read_text(encoding="utf-8"))


def total_by_kind(records):
    out = {}
    for r in records:
        out[r["kind"]] = out.get(r["kind"], 0) + r["minutes"]
    return out


if __name__ == "__main__":
    for kind, minutes in total_by_kind(load()).items():
        print(f"{kind}: {minutes}분")
