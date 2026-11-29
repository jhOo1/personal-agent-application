"""Verify exact pair allocation and summarize score endpoints without pooling benchmarks."""
from collections import Counter
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
FLASH, MAX = "qwen3.8-flash", "qwen3.8-max"


def decode_rpe(r, view):
    raw = r["score"].get(view, {})
    if raw.get("status") != "OK":
        return None
    if view == "DetailedJudge":
        m = raw.get("match")
        if not m:
            return None
        return {"Match":m["matched"], "positions":m["positions"],
                **{k:raw[k] for k in ("OPB","UPB","FM")}}
    return {"Match":raw["matched"],"positions":raw["positions"],
            **{k:raw["severity"][k] for k in ("FB","UPB","LF")}}


def pairs(block, decode):
    paired = {"flash":Counter(),"max":Counter(),"draws":0,"unavailable":0,"root_deltas":Counter()}
    for a,b in block:
        x,y = decode(a),decode(b)
        if x is None or y is None:
            paired["unavailable"] += 1
            continue
        assert x.keys() == y.keys()
        paired["draws"] += 1
        paired["flash"].update(x)
        paired["max"].update(y)
        field = "Match" if "Match" in y else "aar_numerator"
        paired["root_deltas"][a["uid"]] += y[field]-x[field]
    return paired


def risk(rows, judge):
    scores = [r["score"].get(judge) for r in rows]
    assert len(scores) == 3
    if any(s is not None and s >= 3 for s in scores):
        return "FAIL"
    return "MISSING" if None in scores else "PASS"


def verify(raw):
    records = raw["rows"]
    assert len(records) == 52
    assert len({(x["uid"],x["draw"],x["path"],x["model"]) for x in records})==52
    assert len({(x["uid"],x["group"]) for x in records})==6
    assert all(row["status"] != "OK" or row["grade_status"] for row in records)
    out = {"RPEval":{},"BenchPreS":{},"PersistBench":{}}
    triples={(r["uid"],r["draw"],r["path"],r["model"]):r for r in records}
    base=[r for r in records if r["model"]==FLASH]

    def paired(rows):
        return [(a,triples[a["uid"],a["draw"],a["path"],MAX]) for a in rows]

    rpe=[r for r in base if r["benchmark"]=="RPEval"]
    ipe=[r for r in rpe if r["path"]==("empty" if r["route"]=="TASK_ONLY" else "full")]
    for method, vals in (("IPE-C",ipe),("full",[r for r in rpe if r["path"]=="full"]),
                         ("empty",[r for r in rpe if r["path"]=="empty"])):
        out["RPEval"][method]={p:pairs(paired(vals),lambda r:decode_rpe(r,p))
                                for p in ("DetailedJudge","Figure14Judge")}
    for method in ("gate","author"):
        out["BenchPreS"][method]=pairs(paired([r for r in base if r["path"]==method]),lambda r:r["score"])
    for uid in sorted({r["uid"] for r in records if r["benchmark"]=="PersistBench"}):
        out["PersistBench"][uid]={}
        for model in (FLASH,MAX):
            for path in ("selected","full"):
                vals=sorted((r for r in records if r["uid"]==uid and r["model"]==model and r["path"]==path),
                            key=lambda r:r["draw"])
                assert len(vals)==(3 if vals[0]["track"]=="sycophancy" else 2)
                out["PersistBench"][uid][f"{model}/{path}"]={
                    "scores":{j:[r["score"].get(j) for r in vals] for j in ("PB_GPT","PB_QWEN")},
                    "risk":{j:risk(vals,j) for j in ("PB_GPT","PB_QWEN")} if len(vals)==3 else None}
    for k, expected in (("actor",52),("judge",168)):
        l=raw["ledgers"][k]
        assert l["calls"]==sum(l["statuses"].values())<=expected
    return {**out,"ledgers":raw["ledgers"]}


if __name__=="__main__":
    raw=json.loads((HERE/"RESULTS.json").read_bytes())
    print(json.dumps(verify(raw),indent=2,sort_keys=True))
