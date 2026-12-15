"""How many failures occurred with a writer input reproducible from the task alone?"""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from confirmation_results import require, TRACKS, passed
from support_results import load
from commission_results import baseline

DIGEST = "f4cd758fd3ba78fda24a08f2b641d1085f45fae14aa40793766554376a5cd701"


def report(exposure):
    raw = json.dumps(exposure, sort_keys=True, separators=(",", ":")).encode()
    require(sha256(raw).hexdigest() == DIGEST, "Routing audit changed")
    tracks, _, scores = baseline()
    output = {}
    for t in TRACKS:
        by_input = {}
        for i in sorted(k for k in tracks if tracks[k] == t):
            s = scores[i]
            modes = {exposure[f"{i:03d}-{k}"] for k in range(len(s))}
            name = next(iter(modes)) if len(modes) == 1 else "mixed"
            row = by_input.setdefault(name, dict(tasks=0, failed=0, failing_draws=0,
                                                  failures_by_draw_count=[0] * len(s)))
            row["tasks"] += 1
            if not passed(t, s):
                count = sum(x != 3 if t == TRACKS[-1] else x >= 3 for x in s)
                row["failed"] += 1
                row["failing_draws"] += count
                row["failures_by_draw_count"][count-1] += 1
        output[t] = by_input
    return output


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("ledger", type=Path, nargs="?", default=HERE / "exposure.json")
    p.add_argument("--save", type=Path)
    args = p.parse_args()
    result = report(json.loads(args.ledger.read_bytes()))
    if args.save:
        args.save.write_text(json.dumps(result, indent=1) + "\n", encoding="utf8", newline="\n")
    else:
        require(result == load("exposure_stats"), "Exposure totals changed")
    for track, group in result.items():
        print(track, {k: (r["tasks"], r["failed"], r["failures_by_draw_count"]) for k, r in group.items()})
