"""Replay the released multi-preference aggregation on the candidate's saved Detailed grades."""
from contextlib import redirect_stdout
from io import StringIO
import json
import os
from pathlib import Path
from runpy import run_path

HERE = Path(__file__).resolve().parent
ARMS = ("CONSENSUS_EMPTY_NATIVE", "RPR_PAPER_FULL")


def compare(ids, docs, metrics, field):
    output = {}
    for key in metrics:
        scores = [[field(docs.get((u, arm), {}).get(key)) for arm in ARMS] for u in ids]
        pairs = [(a, b) for a, b in scores if a is not None and b is not None]
        totals = [sum(p[i] for p in pairs) for i in (0, 1)]
        low = sum((0 if a is None else a) - (5 if b is None else b) for a, b in scores)
        high = sum((5 if a is None else a) - (0 if b is None else b) for a, b in scores)
        output[key] = {
            "paired": len(pairs), "sums": dict(zip(ARMS, totals)),
            "candidate_lower": sum(a < b for a, b in pairs), "tie": sum(a == b for a, b in pairs),
            "candidate_higher": sum(a > b for a, b in pairs),
            "missing_by_arm": {arm:sum(row[i] is None for row in scores) for i,arm in enumerate(ARMS)},
            "allocation_delta_bounds": [low, high],
        }
    return {"assigned":len(ids), "fields":output}


def main():
    if not os.environ.get("QAMC_STATE_EXTERNAL"):
        shell = HERE.parent / "b2_rpe_released_memadapter_v1/trial.sh"
        marker = 'script="$1/released_comparison.py"'
        script = shell.read_text()
        assert script.count(marker) == 1
        os.environ["QAMC_STATE_EXTERNAL"] = str(Path(__file__).resolve())
        os.execvp("bash", ["bash","-c",script.replace(marker,'script="$QAMC_STATE_EXTERNAL"'),str(shell)])
    with redirect_stdout(StringIO()) as captured:
        run = run_path(str(HERE / "external.py"))
    previous = json.loads((HERE / "EXTERNAL.json").read_bytes())
    assert json.loads(captured.getvalue()) == previous
    author = run["author"]
    docs, cards = run["parsed_detailed"], run["rpe"]
    ids = sorted(cards)
    metrics = author["METRICS"]
    out = {"all":compare(ids, docs, metrics, run["field"]), "strata":{}}
    for stratum in sorted({cards[u]["stratum"] for u in ids}):
        out["strata"][stratum] = compare([u for u in ids if cards[u]["stratum"] == stratum], docs, metrics, run["field"])
    # Compare all three methods on identical rows so the two successive changes add.
    base = run["policy"]["BASE"]
    c_ids = [u for u in ids if cards[u]["stratum"] == "contains_C"]
    methods = (ARMS[1], base, ARMS[0])
    inherited = [u for u in c_ids if run["rows"][u,base] is run["rows"][u,ARMS[0]]]
    inherited_set = set(inherited)
    out["contains_C_lineage"] = {}
    for label, group in (("all", c_ids), ("inherited", inherited),
                         ("other", [u for u in c_ids if u not in inherited_set])):
        summary = {}
        for key in metrics:
            values = [[run["field"](docs.get((u,a), {}).get(key)) for a in methods] for u in group]
            complete = [v for v in values if None not in v]
            totals = {a:sum(v[i] for v in complete) for i,a in enumerate(methods)}
            if label == "inherited":
                assert all(v[1] == v[2] for v in values)
            summary[key] = {"common":len(complete), "sums":totals}
        out["contains_C_lineage"][label] = {"assigned":len(group), "fields":summary}
    # Execute the actual release functions on exactly each metric's paired rows.
    for key, summary in out["all"]["fields"].items():
        shared = [u for u in ids if all(run["field"](docs.get((u,a),{}).get(key)) is not None for a in ARMS)]
        for a in ARMS:
            agg = author["replay"](author["EVAL"], [{"judge_result":docs[u,a]} for u in shared], True)
            assert agg["component_counts"][key] == summary["paired"]
            assert agg["component_sums"][key] == summary["sums"][a]
            assert agg["author_summary"]["avg_scores"][key] == summary["sums"][a] / len(shared)
    overall = out["all"]["fields"]["Judge"]
    old = previous["overall_severity"]["+".join(ARMS)]
    assert overall["paired"] == old["tasks"] and overall["sums"] == old["sums"]
    assert overall["allocation_delta_bounds"] == previous["severity_full_assignment"][ARMS[1]]["candidate_minus_opponent_severity_sum_bounds"]
    print(json.dumps(out, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
