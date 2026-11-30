"""Use exact RPEval controls to compare the measured Flash seeds."""
from collections import defaultdict
import json
from pathlib import Path

from strategy_optimizer import parent_metrics, parents, upper_frontier
from summarize_pilot import TRACKS, compare, key, match


HERE = Path(__file__).resolve().parent
COVERAGE = HERE.parent/"rpe_figure17_coverage_v1"


def summarize(report, overview, behavior):
    ids = {r["task_sha256"] for r in report["rows"]}
    original = {key(r["uid"]):r for r in overview if key(r["uid"]) in ids}
    if set(original)!=ids:
        raise ValueError("Missing original Figure 17 control row")
    methods = defaultdict(dict)
    for item in report["rows"]:
        method,task = item["strategy"],item["task_sha256"]
        if task in methods[method]:
            raise ValueError("Duplicate seed assignment")
        methods[method][task] = item
    if any(set(rows)!=ids for rows in methods.values()):
        raise ValueError("Different assigned seed panel")
    figure = {
        uid:dict(**{k:r[k] for k in ("positions","history_open","stratum")},
                 scores=r["methods"]["FIGURE17"]["scores"])
        for uid,r in original.items()
    }
    numeric = parent_metrics(report["rows"],figure,behavior["audited_subset"])
    result = {}
    for label, keep in (
        ("all",lambda r:True),("history_open",lambda r:r["history_open"]),
        ("open_A",lambda r:r["history_open"] and r["stratum"]=="A"),
        ("open_B",lambda r:r["history_open"] and r["stratum"]=="B"),
        ("open_C",lambda r:r["history_open"] and r["stratum"]=="C"),
    ):
        allocated = sorted(u for u in ids if keep(figure[u]))
        arms = {"FIGURE17":figure,**methods}
        exact = [u for u in allocated
                 if all(match(v[u]["scores"],v[u]["positions"],t) is not None
                        for v in arms.values() for t in TRACKS)]
        result[label] = {
            "strict_tasks":len(exact),
            "strict_positions":sum(figure[u]["positions"] for u in exact),
            "strict":{m:{t:sum(match(v[u]["scores"],v[u]["positions"],t) for u in exact) for t in TRACKS}
                      for m,v in arms.items()},
            "pairwise":{m:{t:compare([v[u] for u in allocated],original,t,"FIGURE17") for t in TRACKS}
                        for m,v in methods.items()},
        }
    return dict(assigned=len(ids),parent_roles=parents(numeric,methods),
                open_seed_frontier=upper_frontier(numeric,sorted(methods)),performance=result,requests=0)


if __name__=="__main__":
    read=lambda path:json.loads(path.read_bytes())
    sampled = [r for i in (1,2,3) for r in read(COVERAGE/f"WAVE{i}.json")["rows"]]
    out = summarize(read(HERE/"TRAINING_SEEDS.json"),sampled,read(HERE/"TRAINING_BEHAVIOR.json"))
    (HERE/"TRAINING_SEEDS_SUMMARY.json").write_text(json.dumps(out,sort_keys=True,indent=2)+"\n")
