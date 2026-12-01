"""Summarize only settled wave pairs, with separate pilot and follow-up denominators."""
import argparse
from collections import Counter
import json

import summarize_extension as metrics
from trial import CONTROLS, FIG, PILOT, PRIVATE, READ, RUN, WIDE, allocation, sha
from wide_summary import rpe_cells, paired_source_robustness


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("waves", nargs="*")
    args = p.parse_args()
    parent = READ(PRIVATE/"FROZEN.json")
    roster = allocation(parent)
    if roster != READ(RUN/"private/FROZEN.json"):
        raise ValueError("Assignment provenance changed")
    waves = args.waves or [w for w in roster["waves"] if (RUN/w/"private/SETTLED.json").is_file()]
    if set(waves) - roster["waves"].keys() or len(set(waves)) != len(waves):
        raise ValueError("Unexpected wave")
    pilot = READ(PILOT/"FROZEN.json")["cards"]
    rows, assigned, cost = {}, [], Counter()
    for w in waves:
        path = RUN/w/"private"
        pins = READ(path/"PLAN.json")
        baseline = READ(WIDE/w/"private/SETTLED.json")
        if pins["baseline"] != sha(baseline) or pins["parent"] != sha(roster):
            raise ValueError("Unexpected baseline or freeze")
        ids = set(roster["waves"][w])
        settled = READ(path/"SETTLED.json")
        wave_rows = [r for r in baseline["rows"] if r["uid"] in ids] + settled["rows"]
        for r in wave_rows:
            key = r["uid"],r["method"]
            if key in rows or (r["actor_status"]=="OK" and sha(r["answer"])!=r["answer_sha256"]):
                raise ValueError("Duplicate or corrupt row")
            rows[key] = r
        assigned.extend(parent["cards"][u] for u in roster["waves"][w])
        for entry in settled["ledger"]:
            cost[entry["status"]] += 1
            usage = entry.get("usage") or {}
            cost["reported_tokens"] += usage.get("total_tokens",0)
            cost["unknown_usage"] += int("total_tokens" not in usage)
    if len(assigned)*3 != len(rows) or any((c["uid"],a) not in rows for c in assigned for a in (*CONTROLS,FIG)):
        raise ValueError("Incomplete logical rows")
    caps = {c["uid"]:c["positions"] for c in assigned}
    results = {}
    groups = {"all":assigned, "pilot":[c for c in assigned if c["uid"] in pilot],
              "additional":[c for c in assigned if c["uid"] not in pilot]}
    for stratum in sorted({c["stratum"] for c in assigned}):
        groups[stratum] = [c for c in assigned if c["stratum"]==stratum]
    for frame in metrics.RPE_METRICS["TRACKS"]:
        cells = rpe_cells(assigned, rows, frame)
        for c in assigned:
            uid = c["uid"]
            scores = rows[uid,FIG].get("scores",{})
            s = metrics.RPE_METRICS["score"]({"positions":c["positions"], "arms":{FIG:{"scores":{frame:scores.get(frame)}}}},FIG,frame)
            cells[uid,FIG] = None if s is None else {"primary":s["matched"], "positions":c["positions"],
                                                     "full_match":int(s["exact"]), **s["metrics"]}
        for key,scope in groups.items():
            if scope:
                results[f"{frame}/{key}"] = {
                    "common":metrics.common(scope,cells,(*CONTROLS,FIG,"NATIVE")),
                    "paired":{a:metrics.compare(scope,cells,caps,FIG,a) for a in (*CONTROLS,*metrics.RPE_BASES)},
                    "by_source":paired_source_robustness(scope,cells,FIG,"G_SHORT")}
    print(json.dumps({"parent":sha(roster), "waves":waves, "assignments":len(assigned),
                      "remaining":151-len(assigned), "cost":cost, "results":results},indent=2))


if __name__ == "__main__":
    main()
