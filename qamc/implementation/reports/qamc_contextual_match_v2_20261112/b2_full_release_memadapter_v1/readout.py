"""Report historical coverage, or the completed full release on pairwise and common three-way support."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "b2_full_release_evaluation_v1"))
from full_panel_report import CANDIDATE, Comparison, OPPONENTS, PRIVATE, exposure_groups, read, rpe_measures, sha
from release_inputs import iter_release_cards

ARM = "RELEASED_MEMADAPTER"
RP = OPPONENTS["RPEval"]
SUPPLEMENT = PRIVATE.parents[1] / HERE.name / "private"


def records(card, method, root, pin, gen, candidate_digest):
    name = sha([CANDIDATE if method == ARM else method, card["uid"], 1]) + ".json"
    score, delivery = [read(root / folder / name) for folder in ("scores", "deliveries")]
    if score["uid"] != card["uid"] or score["pin"] != pin or sha(delivery) != score["delivery_sha256"]:
        raise ValueError("Unbound score or delivery")
    if method == ARM:
        if (score["arm"], score["candidate_score"], delivery["uid"], delivery["arm"], delivery["pin"]) != (
                ARM, candidate_digest, card["uid"], ARM, pin):
            raise ValueError("Wrong supplement assignment")
    elif ((score["method"], score["registration"], score["draw"]) != (method, gen, 1)
          or delivery["public_input"] != sha([card["task"], card["sources"]])):
        raise ValueError("Wrong primary assignment")
    return score


def report(archive):
    release = list(iter_release_cards())
    groups = exposure_groups(release)
    cards = [c for c in release if c["domain"] == "RPEval"]
    pin = read(HERE / "REGISTRATION.json")
    supplements = read(PRIVATE / "supplemental_memadapter_receipts.json")
    if sha(supplements) != pin["historical_assignment_index"]:
        raise ValueError("Incorrect archive roster")
    selected = [c for c in cards if not archive or c["uid"] in supplements]
    pairs, three = defaultdict(Comparison), defaultdict(Counter)
    for c in selected:
        a = records(c, CANDIDATE, PRIVATE, pin["first_evaluation"], pin["first_generation"], None)
        b = records(c, ARM, SUPPLEMENT, sha(pin), None, sha(a))
        layers = ["all", c["track"], c["stratum"], groups[c["uid"]]]
        aa = [a["scores"]]
        rows = list(rpe_measures(c, [aa, [b["scores"]]]))
        if not archive:
            rp = records(c, RP, PRIVATE, pin["first_evaluation"], pin["first_generation"], None)
            other = {k: v[1] for k, v, *_ in rpe_measures(c, [aa, [rp["scores"]]])}
        for k, v, n, low, high in rows:
            for layer in layers:
                pairs[layer, k].add(v, c["group"], n, low, high)
                if not archive:
                    out = three[layer, k]
                    out["assigned"] += n
                    if None not in (v[0], v[1], other[k]):
                        out["common"] += n
                        for name, value in zip((CANDIDATE, ARM, RP), (*v, other[k]), strict=True):
                            out[name] += value
    return {"mode": "historical_development_only" if archive else "full_release",
            "rows": len(selected), "groups": len({c["group"] for c in selected}),
            "pairwise": {"/".join(k): v.result() for k, v in sorted(pairs.items())},
            "three_way_common": {"/".join(k): dict(v) for k, v in sorted(three.items())}}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--archive", action="store_true", help="Use only the original 151 development coordinates")
    out = report(p.parse_args().archive)
    print(json.dumps(out, allow_nan=False, sort_keys=True, ensure_ascii=False))
