"""Summarize the fixed development crossover without publishing private answers."""
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

here = Path(__file__).resolve().parent
runs = Path(sys.argv[1]) / "runs" / here.parent.name
def read(path):
    return json.loads(path.read_text())

records = read(runs / here.name / "private/SETTLED.json")
cards = read(runs / "b2_direct_packet_v1/private/FROZEN.json")["cards"]
detailed = read(runs / "qamc_released_rubric_anchor_v1/private/SETTLED.json")["Detailed"]
writer = here.parent / "b2_diet_query_specialist_replay_v1/QWEN_WRITER_CORRECTION.json"
index = {(r["task"], r["task_history"]): r for r in read(writer)["rows"]}
pairs = defaultdict(dict)
for uid, arm, receipt in records["rows"]:
    assert receipt["status"] == "OK"
    pairs[uid][arm] = json.loads(receipt["answer"])
assert len(pairs) == 18 and pairs.keys() == detailed.keys()
groups = defaultdict(Counter)
families, histories = {}, {}
for uid, c in sorted(cards.items()):
    if c["domain"] != "RPEval":
        continue
    task = json.dumps(c["task"], sort_keys=True)
    history = json.dumps([c["task"], c["sources"]], sort_keys=True)
    key = families.setdefault(task, len(families)+1), histories.setdefault(history, len(histories)+1)
    if uid not in pairs:
        continue
    qwen = index[key]
    n = c["positions"]
    assert (qwen["stratum"], qwen["positions"]) == (c["stratum"], n)
    arms = ("anchor", "rp")
    grades = [pairs[uid][a] for a in arms]
    micro = [tuple(map(int, g["MICRO"].split("/"))) for g in grades]
    prior = [tuple(map(int, json.loads(detailed[uid][a]["answer"])["match"].split("/"))) for a in arms]
    for group in ("all", c["stratum"]):
        count = groups[group]
        count["assigned"] += 1
        for a, g in zip(arms, grades):
            assert type(g["MACRO"]) is bool
            count["macro_"+a] += g["MACRO"]
        if any(d != n or not 0 <= v <= n for v,d in micro):
            count["unpaired_positions"] += n
            continue
        count["paired"] += 1
        count["positions"] += n
        for a,(v,_) in zip(arms,micro):
            count["micro_"+a] += v
        q = [qwen["scores"][a][1] for a in ("old","rp")]
        if all(d == n for _,d in prior) and None not in q:
            count["common_positions"] += n
            for i,a in enumerate(arms):
                count["common_gpt_fig14_"+a] += micro[i][0]
                count["common_gpt_detailed_"+a] += prior[i][0]
                count["common_qwen_fig14_"+a] += q[i]
for c in groups.values():
    net = c["micro_anchor"] - c["micro_rp"]
    c["net_lower"] = net - c["unpaired_positions"]
    c["net_upper"] = net + c["unpaired_positions"]
ledger = records["ledger"]
print(json.dumps(dict(groups=groups, new_calls=len(ledger), tokens=sum(r["usage"]["total_tokens"] for r in ledger),
                      retries=sum(r["automatic_retries"] for r in ledger)), indent=2))
