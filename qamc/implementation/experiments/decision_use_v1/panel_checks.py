"""Offline stratified checks. Role labels and pilot flags enter only after scoring."""
from pathlib import Path
import argparse
import json
from collections import Counter, defaultdict
from random import Random
import two_writer_report as tw
from study import package_letters as letters

HERE = Path(__file__).resolve().parent


def advice(private):
    from ds_full_run import roster
    _, panel, _, refs = roster(private)
    from advice_roles import SINGLE
    keys = sorted(refs)
    out = {}
    for label, filename in (("Qwen","two_writer_scores.json"), ("DS","ds_full_scores.json")):
        rows = tw.read(HERE / filename)
        groups = defaultdict(list)
        roles = Counter()
        for k,row in zip(keys,rows,strict=True):
            assert row[:2] == list(refs[k][:2])
            _, records, source = panel[k]
            raw = source["intent_type"]
            codes = SINGLE[raw] if isinstance(source["persona"], str) else raw
            assert len(codes) == row[1] == len(records) and set(codes) <= set("ABC")
            n = len(codes)-codes.count("A")
            if len(codes) == 1:
                groups["single_use" if n else "single_ignore"].append(row)
            else:
                roles.update(codes)
                groups["multi_use" if n else "multi_ignore"].append(row)
                if 2*n > len(codes):
                    groups["majority"].append(row)
                if "C" in codes:
                    groups["decisive"].append(row)
        assert roles == {"A":1282,"B":158,"C":166}
        def summary(batch):
            def tally(j):
                return [sum(r[2+m][j][1] for r in batch) for m in range(len(tw.METHODS))]
            return dict(n=len(batch),questions=len(set(r[0] for r in batch)),Qwen=tally(0),GLM=tally(1))
        out[label] = {name:summary(g) for name,g in sorted(groups.items())}
        # Maintain the same Qwen/MemAdapter pairing across all three strata.
        if label == "Qwen":
            from study.replay_letters import interval
            m = tw.METHODS.index("MemAdapter")
            for name, batch in (("single", groups["single_ignore"]+groups["single_use"]),
                                ("multi_ignore",groups["multi_ignore"]),("multi_use",groups["multi_use"])):
                strata = defaultdict(list)
                for row in batch:
                    strata[row[0]].append(row[-1][0][1]-row[m+2][0][1])
                out[label][name+"_paired_memadapter"] = interval(
                    [sum(c) for c in strata.values()],[len(c) for c in strata.values()])
    return out


def correspondence():
    def read(name):
        return json.loads((HERE / name).read_bytes())
    rows = read("letter_panel.json")["rows"]
    index = {r["i"]:r["task"] for r in rows}
    pilot = {index[r["i"]] for r in read("joint_edit.json")["cases"]}
    follow = {index[r["i"]] for r in read("letter_extend.json")["cases"]}
    assert not pilot & follow and (len(pilot),len(follow)) == (8,31)
    g = letters.panel()["deliveries"]
    tasks = list(dict.fromkeys(r["task"] for r in rows))
    assert set(tasks) == pilot | follow
    cases = defaultdict(Counter)
    per_request = defaultdict(Counter)
    for task,group in zip(tasks,g,strict=True):
        assert len(group) == 30
        for row in group:
            profiles,draw,need,direct,edited = row[:5]
            arm = "direct" if direct else "delegated"
            sample = "pilot" if task in pilot else "other"
            scores = dict(n=1)
            for name,(hits,bad,c) in zip(("full","des","unshortened","qamc"),row[5:9],strict=True):
                scores[name] = int(hits==need and bad==0 and c==5)
            per_request[task].update(scores)
            for key in ("total",sample,arm,sample+"_"+arm):
                cases[key].update(scores)
    assert cases["total"] == dict(n=1170,full=313,des=521,unshortened=631,qamc=676)
    diffs = [per_request[t]["qamc"] - per_request[t]["des"] for t in sorted(follow)]
    rng = Random(20261215)
    dist = sorted(sum(rng.choices(diffs, k=31)) for _ in range(10000))
    cases["other_ci_pp"] = [round(100*dist[i]/930,2) for i in (250,9750)]
    return dict(cases)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("private",type=Path)
    p.add_argument("--save",type=Path)
    opts = p.parse_args()
    result = dict(methods=tw.METHODS,advice=advice(opts.private),letters=correspondence())
    print(result["letters"])
    if opts.save:
        opts.save.write_text(json.dumps(result,indent=2)+"\n",encoding="utf8")
