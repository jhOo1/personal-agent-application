"""Cold deployment costs and fixed letter grades on one receipt-verified intersection."""
from collections import Counter, defaultdict
from pathlib import Path
from runpy import run_path
import hashlib
import json
import sys

HERE = Path(__file__).resolve().parent
grade = run_path(str(HERE.parent/"selectivity_withdrawal_v1/summarize.py"))
read, metrics = grade["read"], grade["metrics"]
FIELDS = ("prompt_tokens", "completion_tokens", "total_tokens")


def digest(obj):
    return hashlib.sha256(json.dumps(obj,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode()).hexdigest()


def matched_rows(repo):
    root = repo/"runs"/HERE.parent.name
    reports = repo/"reports"/HERE.parent.name
    original = read(root/"selectivity_withdrawal_v1/private/SETTLED.json")["rows"]
    roster = {r["uid"] for r in original}
    compiled = {r["uid"]:r for r in read(root/HERE.name/"private/SETTLED.json")["rows"] if r["method"] == "ORIGINAL"}
    assert len(roster)==31 and len(compiled)==18 and compiled.keys()<=roster
    gate, external = [{r["uid"]:r for r in read(reports/folder/"RESULT_ROWS.json")
                       if r["method"]==method and r["uid"] in roster}
                      for folder, method in (("paper_baseline_validation_156_v1","GEPA_SELECTED_BOUNDS"),
                                             ("benchpres_matched_paper_v1","PAPER_SELECTIVITY"))]
    receipts = defaultdict(set)
    expected = defaultdict(list)
    for uid in roster:
        for stage, fingerprint, answer in (
            ("gate_writer", gate[uid]["actor_request_sha256"], gate[uid]["answer"]),
            ("selector", digest(gate[uid]["selector_request"]), gate[uid]["selector_answer"]),
            ("external", external[uid]["actor_request_sha256"], external[uid]["answer"])):
            expected[uid,fingerprint].append((stage,answer))
        if uid in compiled:
            row = compiled[uid]
            expected[uid,row["actor_request_sha256"]].append(("compiled",row["answer"]))
    paths = list((root/HERE.name/"Writer/visible").glob("*/record.json"))
    for folder in ("paper_baseline_validation_156_v1","benchpres_matched_paper_v1","window_05_behavioral_probes_v1",
                   "window_05_behavioral_codec_v2","window_06_transfer_codec_v2"):
        paths.extend((root/folder).glob("**/generation/execution/visible/*/record.json"))
    for path in paths:
        receipt = read(path)
        uid = receipt["unit"]["root_id"]
        key = uid,receipt["request_sha256"]
        if key not in expected or receipt["status"]!="OK" or not receipt.get("usage"):
            continue
        assert digest(read(path.with_name("request.json"))) == key[1]
        answer = read(path.with_name("response.json"))["answer"]
        for stage, wanted in expected[key]:
            if answer == wanted:
                receipts[uid,stage].add(tuple(receipt["usage"][k] for k in FIELDS))
    rows = []
    exclusions = Counter()
    for uid in sorted(roster):
        costs = {"Gate":["selector","gate_writer"],"Selectivity":["external"],
                 "Hybrid":["compiled"] if uid in compiled else ["selector","gate_writer"]}
        scores = {"Gate":metrics(gate[uid]),"Selectivity":metrics(external[uid]),
                  "Hybrid":metrics(compiled.get(uid,gate[uid]))}
        reasons = {m + "_grade" for m, score in scores.items() if score is None}
        reasons.update(k + "_usage" for ks in costs.values() for k in ks if len(receipts[uid,k]) != 1)
        if reasons:
            exclusions[",".join(sorted(reasons))] += 1
            continue
        vals = {}
        for m, ks in costs.items():
            usage = [next(iter(receipts[uid,k])) for k in ks]
            vals[m] = dict(zip((*grade["FIELDS"],"joint"),scores[m])) | dict(zip(FIELDS,map(sum,zip(*usage)))) | {"calls":len(ks)}
        rows.append((uid,uid in compiled,vals))
    assert len(rows) + sum(exclusions.values()) == len(roster)
    return rows, exclusions


def study(repo):
    rows, exclusions = matched_rows(repo)
    def totals(selected):
        return {m:{k:sum(r[m][k] for r in selected) for k in selected[0][m]}
                for m in selected[0]} if selected else {}
    result = {name:dict(count=len(part),totals=totals(part)) for name,part in
            (("common",[v for _,_,v in rows]),("compiled",[v for _,c,v in rows if c]),("fallback",[v for _,c,v in rows if not c]))}
    result["excluded_patterns"] = exclusions
    return result


if __name__ == "__main__":
    print(json.dumps(study(Path(sys.argv[1])),indent=2))
