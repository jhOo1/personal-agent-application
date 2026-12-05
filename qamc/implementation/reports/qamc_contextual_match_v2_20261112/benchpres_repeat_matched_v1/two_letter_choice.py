"""Compare two archived drafts at equal budget on all 48 development assignments."""
import argparse
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
import json

from partial_letter_bounds import verdict
from recipient_select import FORMAT, MODEL, PROMPTS, inventory, jobs, review, run, sha, valid

PROMPT = PROMPTS["ordinary"] + FORMAT.replace("1, 2, or 3", "1 or 2")


def accepted(obj, data):
    return isinstance(obj, dict) and obj.get("choice") in (1, 2) and valid(obj, data)


def replay(dispatch):
    rows, _ = inventory()
    tasks = defaultdict(dict)
    for row in rows:
        tasks[row["uid"]][row["method"], row["draw"]] = row
    assert len(tasks) == 48 and all(len(group) == 6 for group in tasks.values())
    dest = run.RUN.with_name("two_letter_ordinary_v1")
    previous = {}
    for study in ("recipient_letter_selection_v1", "selectivity_letter_selection_v1", "ordinary_remaining_letters_v1"):
        for p in run.RUN.with_name(study).glob("*/request.json"):
            wire = run.read(p)
            if wire["model"] == MODEL and wire["messages"][0]["content"] == PROMPT:
                previous[sha(json.loads(wire["messages"][1]["content"]))] = p.parent
    pools, payloads, manifests = {}, {}, {}
    for uid, group in tasks.items():
        for method in (run.GATE, run.PAPER):
            pool = sorted((group[method, i] for i in (0,1) if group[method,i]["answer"]),
                          key=lambda row:(sha(row["answer"]), row["draw"]))
            pools[uid,method] = pool
            if len(pool) != 2:
                continue
            wave = pool[0]["wave"]
            if wave not in manifests:
                manifests[wave] = jobs(run.RUN / f"wave-{wave}", "ACTOR")
            frames = [manifests[wave][uid,method,r["draw"],"Actor"]["request"]["messages"] for r in pool]
            assert frames[0] == frames[1]
            payloads[uid,method] = dict(writing_instructions=frames[0], letters=[r["answer"] for r in pool])
    fresh = {sha(data):data for data in payloads.values() if sha(data) not in previous}
    if dispatch:
        dest.mkdir(mode=0o700,exist_ok=False)
        with ThreadPoolExecutor(6) as workers:
            list(workers.map(lambda k:review(fresh[k],dest/k,PROMPT,accepted,model=MODEL), sorted(fresh)))
    totals = defaultdict(Counter)
    pairs = Counter()
    decisions = {}
    for (uid,method), pool in pools.items():
        counts = totals["gate" if method == run.GATE else "selectivity"]
        chosen = min(pool,key=lambda r:r["draw"]) if pool else None
        if len(pool) == 2:
            data = payloads[uid,method]
            k = sha(data)
            out = previous.get(k,dest/k)
            receipt = run.read(out/"receipt.json")
            wire = run.read(out/"request.json")
            assert wire["model"] == MODEL and wire["messages"][0]["content"] == PROMPT
            assert json.loads(wire["messages"][1]["content"]) == data
            counts["selector_required"] += 1
            counts["selector_reused"] += k in previous
            counts["selector_usage_missing"] += not receipt.get("usage")
            counts["selector_reported_tokens"] += (receipt.get("usage") or {}).get("total_tokens",0)
            if receipt["status"] == "valid" and receipt.get("returned_model") == MODEL:
                result = run.read(out/"rating.json")
                assert accepted(result,data)
                chosen = pool[result["choice"]-1]
            else:
                counts["invalid_selector"] += 1
        state = verdict(chosen, False) if chosen else "absent"
        counts["joint_"+state] += 1
        first = min(pool,key=lambda r:r["draw"]) if pool else None
        counts["first_"+(verdict(first,False) if first else "absent")] += 1
        decisions[uid,method] = state
    for uid in tasks:
        pairs[decisions[uid,run.GATE]+"/"+decisions[uid,run.PAPER]] += 1
    return dict(new_calls=len(fresh), totals=totals, gate_selectivity_pairs=pairs)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--dispatch",action="store_true")
    print(json.dumps(replay(parser.parse_args().dispatch),indent=2,sort_keys=True))
