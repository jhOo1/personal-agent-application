"""Validate, count and cluster-bootstrap the anonymous recovery ledger offline."""
from collections import Counter
from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent
BASE = HERE.parent / "bench_draft_bounds_v1"
sys.path.insert(0, str(BASE))
import display
from analyze import validate, require, METHODS


def check(data):
    old = json.loads((BASE / "all_rounds.json").read_bytes())
    for panel in (old, data["draft"], data["delivered"]):
        validate(panel)
    check_counts = Counter()
    transitions = Counter()
    for base, pre, post in zip(old["rounds"], data["draft"]["rounds"],
                               data["delivered"]["rounds"], strict=True):
        for a, b, c in zip(base, pre, post, strict=True):
            require(a.split()[-1] == b.split()[-1] == c.split()[-1] == "vvvv",
                    "Changed writer control")
            for source, draft, delivery in zip(a.split()[:-1], b.split()[:-1],
                                                c.split()[:-1], strict=True):
                require(set(draft + delivery) <= set("fwp"), "Incomplete position")
                for i, (s, x, y) in enumerate(zip(source, draft, delivery, strict=True)):
                    if s == "x":
                        check_counts[("received", i)] += 1
                        check_counts[("passed", i)] += int(y == "p")
                    else:
                        require(s.lower() == y, "Original delivery changed")
                    if s.isupper():
                        require(i == 0, "Unexpected baseline edit")
                        transitions[x + y] += 1
                    else:
                        require(x == y, "Unchanged answer regraded")
    require(sum(transitions.values()) == 40 and
            dict(transitions) == data["changed_draft_to_delivery"], "Draft transition counts")
    require([check_counts["received", i] for i in range(3)] == [4,24,0], "Wrong recovery set")
    require([check_counts["passed", i] for i in range(3)] ==
            [data["recovered_passes"].get(m.upper(),0) for m in METHODS], "New pass counts")
    blocks = data["blocks"]
    attempts = {int(k): v for k, v in data["first_valid_selector_attempt"].items()}
    require(sum(attempts.values()) == 28 and min(attempts) > 3, "Selector slots")
    n = 3510
    for i in range(len(blocks)):
        assigned, done, remaining = blocks[str(i)]
        require(n == assigned == done + remaining, "Open block")
        require(done == (3482 if i == 0 else sum(v for k, v in attempts.items()
                                              if (k - 1)//3 == i)), "Slot count")
        n = remaining
    require(n == 0, "Missing grades")
    settled = data["settlement"]
    require([r["paired"] for r in settled["rounds"].values()] == [390]*3, "Pairing")
    for m in METHODS:
        totals = Counter()
        for record in settled["rounds"].values():
            totals.update(record["methods"][m.upper()]["totals"])
        aar = 100 * totals["AAR"] / totals["applicable"]
        mr = 100 * totals["MR"] / totals["inapplicable"]
        metrics = dict(AAR=aar, MR=mr, Gap=aar-mr, Completeness=totals["complete"]/1170,
                       Joint=100*totals["joint"]/1170)
        require(totals["applicable"] + totals["inapplicable"] == 5850, "Assignment count")
        means = settled["three_rounds"]["means"][m.upper()]
        require(all(abs(means[k] - v) < 1e-8 for k,v in metrics.items()), "Pooled counts")
    # Report both endpoints on the same set of requests, keeping profiles
    # and draws together on each of 10,000 request-level bootstrap draws.
    delivered = display.check_settlement(data["delivered"], settled)
    draft, _ = display.summary(data["draft"])
    for metric, codes in [("Joint", "p"), ("waive-bold", "pw")]:
        gain = sum(((b in codes)-(a in codes))*n for (a,b), n in transitions.items())
        passes = lambda panel: panel[metric]["all"]["methods"]["QAMC"]["draft"][0]
        require(passes(delivered) - passes(draft) == gain, "Edited draft totals")
    return draft, delivered


if __name__ == "__main__":
    data = json.loads((HERE / "results.json").read_bytes())
    draft, delivered = check(data)
    if "--figure" in sys.argv:
        print(display.table(draft), end="")
    else:
        print("Blocks", data["blocks"], "Slots", data["first_valid_selector_attempt"])
        print("Changes", data["changed_draft_to_delivery"])
        for name, grid in [("Draft", draft), ("Delivery", delivered)]:
            print(name)
            for metric in ["Joint", "waive-bold", "no-bold-profile"]:
                for group in ["compiled", "delegated", "all"]:
                    g = grid[metric][group]
                    print(metric, group, g["assigned"],
                          [a["draft"][0] for a in g["methods"].values()],
                          [(b["pp"][0], b["cluster95_pp"]) for b in g["QAMC_minus"].values()])
