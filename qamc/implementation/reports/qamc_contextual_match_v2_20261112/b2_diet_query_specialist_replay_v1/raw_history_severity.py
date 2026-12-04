"""Recover paired severity fields for the existing same-writer selected-text experiment."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path


def read(path):
    return json.loads(path.read_bytes())


def response_object(path):
    text = read(path)["answer"]
    return json.JSONDecoder().raw_decode(text[text.index("{"):])[0]


def analyze(run_root):
    run = run_root / "qamc_p_raw_history_v1"
    writers = defaultdict(dict)
    for p in run.glob("Writer/visible/*/record.json"):
        meta = read(p)
        unit = meta["unit"]
        assert meta["status"] == "OK"
        writers[unit["root_id"]][unit["method"]] = read(p.with_name("request.json"))
    for arms in writers.values():
        keep, raw = arms["KEEP"], arms["RAW"]
        original = json.loads(keep["messages"][1]["content"])
        assert original["uses"] and original["history"]
        original["uses"] = {}
        rebuilt = dict(keep,messages=[keep["messages"][0],
                       dict(keep["messages"][1],content=json.dumps(original,ensure_ascii=False))])
        assert rebuilt == raw
    assert len(writers) == 12
    judges = [read(run_root/f/"private/SETTLED.json") for f in
              ("qamc_p_fixed_writer_qwen_grading_v1", "qamc_p_fixed_writer_history_v1_independent")]
    tradeoffs = set()
    for uid in writers:
        cells = [j["grades"]["DetailedJudge"].get(uid,{}).get(a,{}) for j in judges for a in ("EMPTY","KEEP")]
        if all(c.get("status") == "OK" and all(type(c.get(k)) == int for k in ("FM","OPB")) for c in cells):
            if all(cells[i+1]["FM"] < cells[i]["FM"] and cells[i+1]["OPB"] > cells[i]["OPB"] for i in (0,2)):
                tradeoffs.add(uid)
    result = {"eligible_tasks":len(writers),"overlap_with_ten_prior_tradeoff_tasks":len(tradeoffs)}
    for stage, fields in (("DetailedJudge",("FM","OPB")),("Figure14Judge",("LF","FB"))):
        grades = defaultdict(dict)
        for p in run.glob(stage+"/visible/*/record.json"):
            meta = read(p)
            assert meta["status"] == "OK"
            unit = meta["unit"]
            assert unit["method"] not in grades[unit["root_id"]]
            grades[unit["root_id"]][unit["method"]] = response_object(p.with_name("response.json"))
        assert grades.keys() == writers.keys()
        complete = {u:arms for u,arms in grades.items() if all(type(arms[a].get(f)) == int and
                    0 <= arms[a][f] <= 5 for a in ("KEEP","RAW") for f in fields)}
        result[stage] = {}
        for label, ids in (("all",set(complete)),("prior_tradeoff",set(complete)&tradeoffs)):
            patterns = Counter()
            for u in ids:
                k,r = (complete[u][a] for a in ("KEEP","RAW"))
                patterns["/".join("lower" if r[f]<k[f] else "higher" if r[f]>k[f] else "equal" for f in fields)] += 1
            result[stage][label] = dict(common=len(ids), fields=fields,
                totals={a:[sum(complete[u][a][f] for u in ids) for f in fields] for a in ("KEEP","RAW")},
                RAW_relative_to_KEEP=dict(sorted(patterns.items())))
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("development_run_root", type=Path)
    print(json.dumps(analyze(p.parse_args().development_run_root),indent=2))
