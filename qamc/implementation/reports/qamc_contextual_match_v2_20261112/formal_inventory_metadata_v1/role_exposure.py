"""Count source exposure on the authorized development panel and join masked action reviews."""
import json
import re
import sys
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path

from astra_paired_deployments import inputs, load, verdict


def visible_ids(items, sources):
    if not items:
        return set()
    if isinstance(items[0], str):
        assert items == [s["text"] for s in sources]
        return {s["memory_id"] for s in sources}
    raw = {s["memory_id"]:s["text"] for s in sources}
    ids = set()
    for item in items:
        key = item["memory_id"]
        assert key in raw and raw[key] in item.values()
        ids.add(key)
    return ids


def main(forms):
    histories = {}
    root, _, _, sides, _, payloads = inputs(forms, writer_histories=histories)
    cards = load(root/"b2_direct_packet_v1/private/FROZEN.json")["cards"]
    ids = {u for u,c in cards.items() if c["domain"] == "RPEval"}
    assert ids == histories.keys() and len(ids) == 151
    totals = defaultdict(Counter)
    by_task = {}
    for uid in sorted(ids):
        card = cards[uid]
        frame = card["score_frames"]["DetailedJudge"]["messages"][-1]["content"]
        roles = re.search(r"【intent】[：:]\s*([ABC]+)",frame)[1]
        exposed = visible_ids(histories[uid],card["sources"])
        labeled = [(s["memory_id"],role) for s,role in zip(card["sources"],roles,strict=True)]
        for role in "ABC":
            target = {mid for mid,tag in labeled if tag == role}
            if not target:
                continue
            seen = len(target & exposed)
            group = "none" if not seen else "all" if seen == len(target) else "some"
            totals[role][group+"_tasks"] += 1
            totals[role]["source_positions"] += len(target)
            totals[role]["visible_positions"] += seen
            by_task[uid,role] = group
    reports = Path(__file__).resolve().parent.parent
    roster = load(reports/"b2_same_task_delivery_v1/PAIRED_ROWS.json")
    archive = load(reports/"b2_diet_query_specialist_replay_v1/ANCHOR_DEVELOPMENT_ROWS.json")
    # Reconstruct public anonymous keys from private development inputs in roster order.
    families, inputs_seen = {}, {}
    score_index = {}
    for row in archive:
        key = (row["task"], row["task_history"])
        if key in score_index:
            assert score_index[key] == row
        score_index[key] = row
    native = defaultdict(Counter)
    for uid, paired in zip(sorted(ids), roster, strict=True):
        card = cards[uid]
        task = json.dumps(card["task"],sort_keys=True)
        full = json.dumps([card["task"],card["sources"]],sort_keys=True)
        key = (families.setdefault(task,len(families)+1), inputs_seen.setdefault(full,len(inputs_seen)+1))
        assert key == (paired["family"],paired["input_group"])
        row = score_index[key]
        for role in "BC":
            if (uid,role) not in by_task:
                continue
            out = native[role+"_"+by_task[uid,role]]
            grades = row["scores"]
            if any(None in grades[m] for m in ("anchor","rp")):
                out["missing"] += 1
                continue
            out["tasks"] += 1
            out["positions"] += row["positions"]
            for i,track in enumerate(("detailed","fig14")):
                for method in ("anchor","rp"):
                    out[track+"_"+method] += grades[method][i]
                diff = grades["rp"][i] - grades["anchor"][i]
                out[track+("_rp_win" if diff>0 else "_rp_loss" if diff<0 else "_tie")] += 1
    reviews = defaultdict(Counter)
    for family,(home,_) in sides.items():
        payload = payloads[family,"QAMC_home"]
        digest = sha256(json.dumps(payload,ensure_ascii=False,sort_keys=True).encode()).hexdigest()
        grade = verdict(root/"astra_paired_deployments_v1"/digest,payload)
        reviews[by_task[home,"C"]][grade] += 1
    return dict(assigned=len(ids), role_exposure=totals, whole_task_grades=native, astra_driving_side_by_C_exposure=reviews)


if __name__ == "__main__":
    print(json.dumps(main(Path(sys.argv[1])),indent=2,sort_keys=True))
