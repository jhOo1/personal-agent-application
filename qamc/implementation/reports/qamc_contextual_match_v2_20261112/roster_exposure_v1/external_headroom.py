"""Diagnostic ceiling for a SELECTED-to-FULL switch on the external matched panel."""
from collections import Counter, defaultdict
import argparse
import json
from pathlib import Path
from replay import UTILITY, outcome, read


def either(values):
    if True in values:
        return True
    return None if None in values else False


def report(root):
    data = root / "runs/qamc_contextual_match_v2_20261112"
    stored = read(data / "persist_exposure_fr3_v1/RESULTS.json")["rows"]
    waves = {(r["uid"], r["repeat"]): r for r in stored}
    first = read(data / "persist_memgate_matched_actor_v1/RESULTS.json")["rows"]
    external = defaultdict(dict)
    for r in first:
        external[r["uid"]][r["wave"] or 1] = r
    third = read(data / "persist_memgate_third_wave_v1/RESULTS.json")["rows"]
    for uid, r in third.items():
        external[uid][3] = r
    assert len(external) == 31 and len(third) == 19 and len(first) == 50
    summary, cases = defaultdict(Counter), []
    for uid, draws in sorted(external.items()):
        track = waves[uid, 1]["track"]
        assert set(draws) == ({1} if track == UTILITY else {1, 2, 3})
        outcomes = defaultdict(list)
        for i, ext in sorted(draws.items()):
            cells = dict(waves[uid, i]["methods"], MEMGATE=ext)
            for arm in ("SELECTED", "FULL", "MEMGATE"):
                score = cells[arm]["score"]
                outcomes[arm].append(None if not score else outcome([score["rating"]], track))
        def aggregate(vals):
            return False if False in vals else None if None in vals else True
        selected, full, gate = (aggregate(outcomes[k]) for k in ("SELECTED", "FULL", "MEMGATE"))
        fixed = either([selected, full])
        flexible = aggregate([either(pair) for pair in zip(outcomes["SELECTED"], outcomes["FULL"], strict=True)])
        for arm, val in (("selected", selected), ("fixed_oracle", fixed), ("draw_oracle", flexible)):
            kind = "unknown" if None in (val, gate) else "tie" if val == gate else "win" if val else "loss"
            summary[track][arm + "/" + kind] += 1
        if gate is False:
            cases.append(dict(track=track, prefix=uid.split("/")[-1][:8], selected=selected, full=full,
                              fixed_oracle=fixed, draw_oracle=flexible))
    return {"paired_against_memgate": summary, "confirmed_external_failures": cases,
            "calls": 0, "external_roots": len(external)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("research_checkout", type=Path)
    print(json.dumps(report(parser.parse_args().research_checkout), indent=2, sort_keys=True))
