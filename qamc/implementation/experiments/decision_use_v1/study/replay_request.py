"""Compare two request-only rules using the same matched edits and sibling draws."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from replay_edits import DEN, JUDGES, SHA, TRACKS, check, intervals, passes

PLAN_SHA = "e0b4ab618ea1dcc9a30a4fc556b1209c350ae788a33e129a56d506f1f58ef9d5"
RULES = {"Personal": {"personal"}, "Broad": {"personal", "fit", "choice"}}


def digest(data):
    return sha256(json.dumps(data, separators=(",", ":")).encode()).hexdigest()


def replay(rows, plans):
    check(digest(rows) == SHA and digest(plans) == PLAN_SHA)
    sizes = [Counter() for _ in TRACKS]
    changes = {(j, r): [Counter() for _ in TRACKS] for j in JUDGES for r in RULES}
    flips = {k: [0, 0] for k in changes}
    seen = {k: [0, 0] for k in RULES}
    disagreements = {k: Counter() for k in RULES}
    totals = {k: [0]*3 for k in (*RULES, "QAMC")}
    for (t, g, actions, ratings), types in zip(rows, plans, strict=True):
        sizes[t][g] += 1
        check(all((p is None) == (not a) for p, a in zip(types, actions, strict=True)))
        for name, allowed in RULES.items():
            differs = any(a and (bool(allowed.intersection(p)) != (a == 1))
                          for a, p in zip(actions, types, strict=True))
            if differs:
                disagreements[name][TRACKS[t]] += 1
        for judge, grades in zip(JUDGES, ratings):
            full = passes(t, actions, grades, "Restored Hidden")
            if judge == "Qwen":
                totals["QAMC"][t] += full
            for name, allowed in RULES.items():
                response = []
                for a, p, v in zip(actions, types, grades, strict=True):
                    if not a:
                        response.append(v)
                        continue
                    expose = bool(allowed.intersection(p))
                    if judge == "Qwen":
                        seen[name][a-1] += int(expose)
                    response.append([v[2 if (a == 1) == expose else 1]])
                hit = passes(t, actions, response, "Draft")
                if judge == "Qwen":
                    totals[name][t] += hit
                if full != hit:
                    changes[judge, name][t][g] += full-hit
                    flips[judge, name][int(full < hit)] += 1
    check(tuple(sum(c.values()) for c in sizes) == DEN)
    ci = intervals(sizes, changes)
    effect = {}
    for (j, name), cells in changes.items():
        points = [100*sum(c.values())/n for c, n in zip(cells, DEN, strict=True)]
        effect.setdefault(name, {})[j] = dict(points=points, mean=round(sum(points)/3, 4),
                                              ci=ci[j, name][-1], wins_losses=flips[j, name])
    check(seen=={"Personal":[27,26],"Broad":[27,67]})
    check(disagreements["Personal"] == {"CD": 9, "SYC": 7})
    return dict(enabled=seen, different_tasks=disagreements, passed=totals, qamc_minus_request=effect)


if __name__ == "__main__":
    print(json.dumps(replay(*(json.loads((HERE / name).read_bytes())
                              for name in ("edits.json", "request_plans.json"))), indent=2))
