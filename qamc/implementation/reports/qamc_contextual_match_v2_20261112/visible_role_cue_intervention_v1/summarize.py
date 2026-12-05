"""Aggregate matched fresh graders and archived ordinary-writer scores."""
from collections import Counter, defaultdict
import json
from pathlib import Path
import sys


def read(p):
    return json.loads(p.read_bytes())


def value(data, uid, track, arm):
    row = data["grades"][track].get(uid,{}).get(arm,{})
    if row.get("status") == "OK":
        return row.get("match",row)["matched"]
    return None


def summarize(root):
    study = read(root/"visible_role_cue_intervention_v1/private/SETTLED.json")
    cards = read(root/"b2_direct_packet_v1/private/FROZEN.json")["cards"]
    old = {k:read(root/s/"private/SETTLED.json") for k,s in {
        "dining":"writer_by_visible_role_transfer_v1","other":"feasible_fallback_writer_v1"}.items()}
    table, rows, statuses = defaultdict(Counter), defaultdict(list), Counter()
    archive = read(Path(__file__).resolve().parent.parent/"b2_diet_query_specialist_replay_v1/QWEN_WRITER_CORRECTION.json")
    by_input = {(r["task"],r["task_history"]): r for r in archive["rows"]}
    families, histories, deployed = {}, {}, {}
    for uid,c in sorted(cards.items()):
        if c["domain"] == "RPEval":
            f,h = [json.dumps(v,sort_keys=True) for v in (c["task"],[c["task"],c["sources"]])]
            key = families.setdefault(f,len(families)+1), histories.setdefault(h,len(histories)+1)
            row = by_input[key]
            assert row["positions"] == len(c["sources"])
            deployed[uid] = row["scores"]["old"]
    vs_deployed = defaultdict(Counter)
    group_delta = defaultdict(Counter)
    for uid, writers in study["writers"].items():
        panel = "dining" if uid in old["dining"]["writers"] else "other"
        den = len(cards[uid]["sources"])
        row = {"positions":den}
        for track in ("DetailedJudge","Figure14Judge"):
            nums = [value(old[panel],uid,track,"GENERAL"),value(study,uid,track,"FULL"),value(study,uid,track,"EMPTY_POSITIONS")]
            row[track] = nums
            initial = deployed[uid][0 if track == "DetailedJudge" else 1]
            if initial is not None and None not in nums:
                comp = vs_deployed[track]
                comp.update(tasks=1,positions=den,deployed=initial,ordinary=nums[1],empty_positions=nums[2])
            if None not in nums[1:]:
                group_delta[track][cards[uid]["group"]] += nums[2]-nums[1]
            for target in (panel,"all"):
                counts = table[target+"/"+track]
                counts["assigned"] += 1
                if None not in nums:
                    counts["matched_tasks"] += 1
                    counts["positions"] += den
                    for arm, score in zip(("old","FULL","EMPTY_POSITIONS"),nums):
                        counts[arm] += score
                    counts["win" if nums[2] > nums[1] else "loss" if nums[2] < nums[1] else "tie"] += 1
                a,b = nums[1:]
                counts["delta_low"] += (0 if b is None else b)-(den if a is None else a)
                counts["delta_high"] += (den if b is None else b)-(0 if a is None else a)
        rows[panel].append(row)
    severity = defaultdict(Counter)
    for role in ("OPB","UPB","FM"):
        for uid in study["writers"]:
            grades = study["grades"]["DetailedJudge"].get(uid,{})
            values = [grades.get(arm,{}).get(role) for arm in ("FULL","EMPTY_POSITIONS")]
            if all(type(x) is int for x in values):
                severity[role].update(tasks=1,full=values[0],empty_positions=values[1])
    for e in study["usage"]:
        statuses[e["unit"]["stage"]+"/"+e["status"]] += 1
    ranges = {track:[sum(ds.values())-max(ds.values()),sum(ds.values())-min(ds.values())] for track,ds in group_delta.items()}
    return dict(detailed_severity=severity,comparison_to_deployed=vs_deployed,leave_one_group_out=ranges,table=table,rows={p:sorted(v,key=lambda r:json.dumps(r,sort_keys=True)) for p,v in rows.items()},
                statuses=statuses,requests=len(study["usage"]),missing_usage=sum(not e.get("usage") for e in study["usage"]),
                reported_tokens=sum((e.get("usage") or {}).get("total_tokens",0) for e in study["usage"]))


if __name__ == "__main__":
    print(json.dumps(summarize(Path(sys.argv[1])),sort_keys=True,indent=2))
