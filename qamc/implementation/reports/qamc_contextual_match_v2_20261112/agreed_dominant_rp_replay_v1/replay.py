"""Switch generation to reconstructed RP on a shared top-ranked dominant source."""
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path
from runpy import run_path

here = Path(__file__).resolve().parent
research = Path(sys.argv[1]).resolve()
studies = research / "reports" / here.parent.name
cards = json.loads((research / "runs" / here.parent.name / "b2_direct_packet_v1/private/FROZEN.json").read_bytes())["cards"]
cards = {u:c for u,c in cards.items() if c["domain"] == "RPEval"}
rp = run_path(str(studies / "b2_rpe_author_aggregate_v1/replay.py"))["original_rows"](cards)
grades = json.loads((here.parent / "b2_diet_query_specialist_replay_v1/QWEN_WRITER_CORRECTION.json").read_bytes())["rows"]
indexed = {}
for row in grades:
    key = row["task"], row["task_history"]
    if key in indexed:
        for arm in ("old", "rp"):
            assert indexed[key]["scores"][arm] == row["scores"][arm]
    indexed[key] = row
families, histories = {}, {}
out = defaultdict(Counter)
for u,c in sorted(cards.items()):
    task = json.dumps(c["task"],sort_keys=True)
    full = json.dumps([c["task"],c["sources"]],sort_keys=True)
    key = families.setdefault(task,len(families)+1), histories.setdefault(full,len(histories)+1)
    row = indexed[key]
    assert (row["positions"],row["stratum"]) == (c["positions"],c["stratum"])
    switch = any(x["ipe_order"][0] == x["mle_order"][0] == "C" for x in rp[u]["aggregation"])
    if switch:
        base, alternative = (row["scores"][arm] for arm in ("old","rp"))
        if None not in base + alternative:
            signs = tuple("win" if b>a else "loss" if b<a else "tie" for a,b in zip(base,alternative))
            out["triggered_signs"]["/".join(signs)] += 1
    for group in ("all",c["stratum"]):
        counts = out[group]
        counts["assigned"] += 1
        counts["switched"] += switch
        for j,name in enumerate(("detailed","figure14")):
            base = row["scores"]["old"][j]
            candidate = row["scores"]["rp"][j] if switch else base
            if base is None or candidate is None:
                counts[name+"_missing_tasks"] += 1
                continue
            counts[name+"_positions"] += c["positions"]
            counts[name+"_base"] += base
            counts[name+"_candidate"] += candidate
assert out["all"]["assigned"] == len(grades) == 151
print(json.dumps(out,indent=2))
