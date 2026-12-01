"""Retrospective envelope for the registered pair of writers. Never used to route."""
from score_replay import scored_cell, fixed_panel, DEPLOYMENT, PRIVATE, HERE, PARENT, digest, read
import json


def frontier(pairs):
    # For each attainable first-coordinate total, retain the highest second-coordinate total.
    states = {0: 0}
    for alternatives in pairs:
        nxt = {}
        for d, f in alternatives:
            for a, b in states.items():
                target = a + d
                nxt[target] = max(nxt.get(target, -1), b + f)
        states = nxt
    best = -1
    result = []
    for a, b in sorted(states.items(), reverse=True):
        if b > best:
            result.append([a, b])
            best = b
    return result


def envelope(plan, endpoint_rows, roster):
    outputs = []
    identical_grades = 0
    for uid in roster:
        c = plan["cards"][uid]
        pair = [tuple(scored_cell(c, endpoint_rows[uid, arm], track)["match"]
                      for track in ("DetailedJudge", "Figure14Judge")) for arm in DEPLOYMENT]
        outputs.append(pair)
        identical_grades += pair[0] == pair[1]
    return {"tasks": len(outputs), "positions": sum(plan["cards"][u]["positions"] for u in roster),
            "identical_score_pairs": identical_grades, "pareto": frontier(outputs),
            "fixed": {a: list(map(sum, zip(*(p[i] for p in outputs)))) for i, a in enumerate(DEPLOYMENT)}}


def main():
    p = read(PRIVATE / "TRIAL_FROZEN.json")
    d = read(PRIVATE / "SETTLED.json")
    if d["freeze"] != digest(p) or d["freeze"] != read(PARENT / "REGISTRATION.json")["freeze"]:
        raise ValueError("Different parent study")
    rows = {(r["uid"], r["method"]): r for r in d["rows"]}
    _, roster, archived_scores = fixed_panel()
    out = {"source": d["freeze"], "rpe": {"all": envelope(p, rows, roster)}}
    for s in sorted({c["stratum"] for c in roster.values()}):
        out["rpe"][s] = envelope(p, rows, [u for u,c in roster.items() if c["stratum"] == s])
    exposure = {}
    for uid, analysis_card in roster.items():
        c = p["cards"][uid]
        if analysis_card["stratum"] != "all_A":
            continue
        writer = rows[uid, "COMPACT"]
        if writer["visible_ids"] != rows[uid, "INCUMBENT"]["visible_ids"]:
            raise ValueError("The two versions exposed different memory records")
        branch = ("writer_eligible" if c["active"] else
                  "inherited_with_source" if writer["visible_ids"] else "inherited_without_source")
        t = exposure.setdefault(branch, {"tasks": 0, "positions": 0, "OPEN": [0,0],
                                        "DIET_COUNT": [0,0], "NATIVE": [0,0]})
        t["tasks"] += 1
        t["positions"] += c["positions"]
        for i, track in enumerate(("DetailedJudge", "Figure14Judge")):
            t["OPEN"][i] += scored_cell(c, writer, track)["match"]
            for method in ("NATIVE", "DIET_COUNT"):
                t[method][i] += archived_scores[uid][method][track]["matched"]
    out["all_A_by_actual_exposure"] = exposure
    reference = read(PARENT / "OPEN_LEAGUE.json")["strict"]["tracks"]
    best = [reference[t]["DIET_COUNT"]["match"] for t in ("DetailedJudge", "Figure14Judge")]
    out["specialist_target"] = best
    out["jointly_reachable"] = any(d >= best[0] and f >= best[1] for d,f in out["rpe"]["all"]["pareto"])
    for domain, score_key, field in [("BenchPreS", "AAR", "completeness"), ("PersistBench", "FR1", "passed")]:
        subsets = {"all": [u for u,c in p["cards"].items() if c["domain"] == domain]}
        if domain == "PersistBench":
            subsets.update({s: [u for u in subsets["all"] if p["cards"][u]["stratum"] == s]
                            for s in sorted({p["cards"][u]["stratum"] for u in subsets["all"]})})
        out[domain] = {}
        for name,uids in subsets.items():
            vals = [[scored_cell(p["cards"][u], rows[u,a], score_key)[field] for a in DEPLOYMENT] for u in uids]
            out[domain][name] = {"tasks": len(vals), "unequal": sum(x != y for x,y in vals),
                                  "minimum": sum(min(pair) for pair in vals), "maximum": sum(max(pair) for pair in vals),
                                  "constant": dict(zip(DEPLOYMENT, map(sum, zip(*vals))))}
    print(json.dumps(out, sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
