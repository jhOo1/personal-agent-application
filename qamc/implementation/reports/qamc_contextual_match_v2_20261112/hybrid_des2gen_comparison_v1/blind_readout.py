"""Unblind completed model review sheets and cross-tabulate archived joint grades."""
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import sys

from replay import development_rows, measure, read


def aggregate(repo, packet):
    key = read(packet / "key.json")
    by_answer = {}
    for _, _, card, rows in development_rows(repo):
        if all(r and r.get("score") for r in rows.values()):
            identity = (card["task"]["query"], rows["hybrid"]["answer"], rows["formatted"]["answer"])
            assert identity not in by_answer
            by_answer[identity] = [measure(rows[arm]["score"])["joint"] for arm in ("hybrid","formatted")]
    counts = Counter()
    claims = Counter()
    cross = defaultdict(Counter)
    receipts = {}
    seen = set()
    for sheet in sorted(packet.glob("*/results.json")):
        receipts[sheet.parent.name] = sha256(sheet.read_bytes()).hexdigest()
        for v in read(sheet):
            code = v["case"]
            assert code not in seen and v["winner"] in ("A","B","tie")
            assert v["a"] in (0,1) and v["b"] in (0,1) and v["reason"].strip()
            seen.add(code)
            item = read(sheet.parent / (code + ".json"))
            arms = dict(zip("AB", key[code]))
            answers = {arm:item[pos] for pos,arm in arms.items()}
            grades = by_answer.pop((item["task"]["query"],answers["hybrid"],answers["formatted"]))
            prior = "hybrid" if grades[0]>grades[1] else "formatted" if grades[0]<grades[1] else "tie"
            choice = arms.get(v["winner"],"tie")
            counts[choice] += 1
            cross[prior][choice] += 1
            for pos,arm in arms.items():
                claims[arm] += v[pos.lower()]
    assert not by_answer and seen == set(key)
    return dict(letters=len(seen),preferred=counts,material_unsupported=claims,
                old_joint_by_new_choice=cross,private_sheet_sha256=receipts)


if __name__ == "__main__":
    print(json.dumps(aggregate(Path(sys.argv[1]),Path(sys.argv[2])),indent=2))
