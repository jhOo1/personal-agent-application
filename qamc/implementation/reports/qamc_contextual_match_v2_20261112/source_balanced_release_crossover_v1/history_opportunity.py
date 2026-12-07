"""Measure score headroom before spending a call on a two-answer chooser."""
from collections import Counter
from contextlib import redirect_stdout
import io
import json
from pathlib import Path
from runpy import run_path
from qamc.common import parse_object, sha

here = Path(__file__).resolve().parent
with redirect_stdout(io.StringIO()):
    archive = run_path(str(here / "whole_answer.py"))
study = archive["study"]
cards = {u:c for u,c in study["cards"].items() if c["domain"] == "RPEval" and c["partition"] == "development"}
assert len(cards) == 151
def history(card):
    return [s["text"] for s in card["sources"]]

pairs = {}
rows = []
for uid in archive["wires"]:
    card = cards[uid]
    alternatives = [v for v,c in cards.items() if c["task"] == card["task"] and sorted(history(c)) != sorted(history(card))]
    if alternatives:
        pairs[uid] = min(alternatives,key=lambda v:sha(["history-alternate-1",uid,v]))
    row = dict(stratum=card["stratum"], positions=len(card["sources"]), alternative=bool(alternatives))
    for method in ("qamc","rp","memadapter"):
        req = archive["judges"].get((uid,method))
        if req is None:
            row[method] = None
            continue
        raw = archive["grades"][sha(req)]
        parsed = parse_object(raw["answer"])
        count,n = map(int,parsed["match"].split("/"))
        assert n == row["positions"] and type(parsed["full_match"]) is bool
        row[method] = dict(count=count, full=parsed["full_match"])
    rows.append(row)
if __name__ == "__main__":
    print(json.dumps(sorted(rows,key=lambda r:json.dumps(r,sort_keys=True)),indent=2))
