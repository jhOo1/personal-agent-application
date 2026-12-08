"""Locate the exact unmounted manual on the audited development request traces."""

from collections import Counter, defaultdict
from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
from runpy import run_path
import sys


HERE = Path(__file__).resolve().parent
INTEGRATED = HERE.parent/"integrated_candidate_v1"
sys.path.insert(0,str(INTEGRATED))
prune = run_path(str(HERE/"prune.py"))["remove_unmounted_manual"]


if __name__ == "__main__":
    with redirect_stdout(StringIO()):
        replay=run_path(str(INTEGRATED/"verify.py"))
    result=defaultdict(Counter)
    for uid,card in replay["cards"].items():
        totals=result[card["domain"]]
        totals["tasks"] += 1
        ref=replay["terminal"][uid][1]
        original=replay["terminal_wires"][ref]
        new=prune(original)
        if new==original:
            continue
        assert new["messages"][1]==original["messages"][1]
        totals["exact_manual_present"] += 1
        totals["manual_characters"] += len(original["messages"][0]["content"])-len(new["messages"][0]["content"])
    print(json.dumps(result,indent=2,sort_keys=True))
