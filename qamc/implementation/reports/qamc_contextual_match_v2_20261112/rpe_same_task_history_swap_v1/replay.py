"""Measure the value of correctly assigning two archived branch predictions."""
import argparse
from collections import Counter, defaultdict
from copy import deepcopy
import hashlib
from itertools import combinations
import json
from pathlib import Path
from statistics import mean

FULL = "RPR_PAPER_FULL"
EMPTY = "TASK_ONLY"
METRICS = ("match", "full_match", "OPB", "UPB", "FM")
SALT = "qamc-same-task-history-swap-v1"


def digest(value):
    if not isinstance(value, str):
        value = json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(value.encode()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def collect(root):
    formal = root / "rpeval_formal_multi_coverage_v1"
    roster = read(formal / "PLAN.json")["cases"]
    assert len(roster) == 300 and all(r["independent_confirmation"] is False for r in roster)
    original = {r["uid"]:r for r in read(formal/"RESULT_ROWS.json") if r["method"] == FULL}
    estimates = {r["uid"]:r["policies"] for r in read(formal/"RPR_RANK_FUSION_AUDIT_300.json")["rows"]}
    panel = read(root/"ipe_c_two_endpoint_completion_v1/RESULTS.json")["rows"]
    assert set(original) == {r["uid"] for r in roster} == {r["uid"] for r in panel}
    frozen = {r["uid"]: r.get("task_only_request_sha256") for r in read(root/"ipe_c_full_exposed_panel_v1/FROZEN.json")["rows"]}
    records = []
    for row in panel:
        uid, scores = row["uid"], row["scores"]
        if any((scores[a].get("grade") or {}).get("match") is None for a in (FULL, EMPTY, "IPE_C")):
            continue
        w = deepcopy(original[uid]["actor_request"])
        assert digest(w) == estimates[uid]["PAPER_FUSION"]["actor_request_sha256"]
        packet = json.loads(w["messages"][1]["content"])
        history = [r["text"] for r in packet["source_evidence"]]
        w["messages"][1]["content"] = json.dumps({**packet,"source_evidence":[],"preference_use_policy":[]}, ensure_ascii=False)
        wire = digest(w)
        prediction = estimates[uid]["IPE_ONLY"]["policy"]
        assert len(prediction) == len(history) and set(prediction) <= set("ABC")
        chosen = FULL if "C" in prediction else EMPTY
        assert scores[chosen] == scores["IPE_C"]
        empty_answer = row["no_history_state"]["answer"]
        assert wire == frozen[uid] and row["task_wire_sha256"] in (None, wire)
        assert digest(empty_answer) == scores[EMPTY]["answer_sha256"]
        assert digest(original[uid]["answer"]) == scores[FULL]["answer_sha256"]
        assert all(scores[a]["grade"]["match"]["positions"] == len(history) for a in (FULL, EMPTY))
        records.append(dict(uid=uid,wire=wire,size=len(history),text=digest(empty_answer),
                            history=frozenset(history),chosen=chosen,scores=scores,
                            clean=all(not scores[a]["flags"] for a in (FULL, EMPTY))))
    return records


def value(r, arm, metric):
    grade=r["scores"][arm]["grade"]
    return grade["match"]["matched"] if metric=="match" else grade[metric]


def paired(a,b):
    first,second=sorted((a["uid"],b["uid"]))
    own,swap={},{}
    for m in METRICS:
        own[m]=value(a,a["chosen"],m)+value(b,b["chosen"],m)
        swap[m]=value(a,b["chosen"],m)+value(b,a["chosen"],m)
    return dict(key=digest("\n".join((SALT,first,second))),ids=[first,second],positions=a["size"]*2,
                own=own,swap=swap,match_delta=own["match"]-swap["match"],
                clean=a["clean"] and b["clean"],constant_oracle=max(
                    value(a,k,"match")+value(b,k,"match") for k in (FULL,EMPTY)))


def summarize(pairs):
    return dict(pairs=len(pairs),positions=sum(p["positions"] for p in pairs),
                own={m:sum(p["own"][m] for p in pairs) for m in METRICS},
                swap={m:sum(p["swap"][m] for p in pairs) for m in METRICS},
                constant_oracle=sum(p["constant_oracle"] for p in pairs),
                wins=sum(p["match_delta"]>0 for p in pairs),ties=sum(p["match_delta"]==0 for p in pairs),
                losses=sum(p["match_delta"]<0 for p in pairs))


def main(root):
    rows=collect(root)
    tasks=defaultdict(list)
    for r in rows: tasks[r["wire"]].append(r)
    candidates=defaultdict(list)
    counts=Counter()
    for wire,rs in tasks.items():
        for a,b in combinations(rs,2):
            counts["same_task"]+=1
            if a["size"]!=b["size"]: continue
            counts["same_size"]+=1
            if a["text"]!=b["text"]: continue
            counts["same_empty_answer"]+=1
            if a["history"]==b["history"]: continue
            counts["distinct_history"]+=1
            if a["chosen"]==b["chosen"]: continue
            counts["opposite_route"]+=1
            candidates[wire].append(paired(a,b))
    primary=[min(ps,key=lambda p:p["key"]) for ps in candidates.values()]
    assert len(set(u for p in primary for u in p["ids"]))==2*len(primary)
    return dict(assigned=300,eligible=len(rows),task_groups=len(tasks),pair_counts=counts,
                primary=summarize(primary),clean_primary=summarize([p for p in primary if p["clean"]]),
                all_pairs_task_macro_match_delta=mean(mean(p["match_delta"] for p in ps) for ps in candidates.values()) if candidates else None,
                primary_rows=sorted(primary,key=lambda p:p["key"]))


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("private_reports",type=Path)
    print(json.dumps(main(parser.parse_args().private_reports),indent=2))
