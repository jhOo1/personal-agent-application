"""Evaluate factual fallbacks and a count-matched expectation without new grades."""
from argparse import ArgumentParser
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from support_results import load
from confirmation_results import require
from letter_panel_results import validate, describe

LOCK = "9f9044098a3f06381e4ff785bddac6fa3737185ed51edbf004f0a109027a88a2"
DIGEST = "e383e9353ef14f5e642a7f65a67a5ec806d942e29f01943893e8f0c3e293de64"


def report(data):
    counts = data["counts"]
    digest = sha256(json.dumps(counts, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    require(data["version"] == LOCK and digest == DIGEST, "Changes to fallbacks")
    source = validate(load("letter_panel"))
    cells = defaultdict(list)
    for r in source:
        key = f'{r["i"]}-{r["draw"]}'
        require((key in counts) == (r["origin"] != "unchanged"), "Incorrect editor scope")
        if key in counts:
            cells[r["profile"],r["draw"]].append((key, r))
    result = {k:describe(source, k) for k in ("original", "final")}
    features = {"passed":lambda v:v[0], "full":lambda v:int(v[1]==5), "misused":lambda v:v[3]}
    for name, index in (("numbers", 1), ("both", 2)):
        restore = {k for k, v in counts.items() if any(v[:index])}
        updated = [dict(r, chosen=r["original"] if f'{r["i"]}-{r["draw"]}' in restore else r["final"])
                   for r in source]
        expected = {}
        for f, read in features.items():
            value = result["final"][f]
            for members in cells.values():
                p = sum(k in restore for k,_ in members) / len(members)
                value += p * sum(read(r["original"]) - read(r["final"]) for _,r in members)
            expected[f] = round(value, 4)
        by_profile = {}
        for profile in sorted({p for p,_ in cells}):
            part = [r for r in updated if r["profile"] == profile]
            by_profile[str(profile)] = {a: describe(part, a) for a in ("original","final","chosen")}
        result[name] = dict(chosen=describe(updated, "chosen"), fallback=len(restore),
                            uniform=expected, profiles=by_profile)
    candidate = result["both"]["chosen"]
    result["advance"] = (candidate["passed"] >= result["final"]["passed"] and
                         candidate["full"] >= result["original"]["full"] and
                         candidate["misused"] <= result["final"]["misused"])
    return result


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("ledger", type=Path, nargs="?", default=HERE / "span.json")
    p.add_argument("--save", type=Path)
    args = p.parse_args()
    result = report(json.loads(args.ledger.read_bytes()))
    if args.save:
        args.save.write_text(json.dumps(result, indent=1) + "\n", encoding="utf8", newline="\n")
    else:
        require(result == load("span_stats"), "Fallback totals drifted")
    for a in ("numbers", "both"):
        r = result[a]
        print(a, r["fallback"], r["chosen"], r["uniform"])
    print("Advance",result["advance"])
