"""Grade previously generated controls under the unchanged paired suitability rubric."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from collections import Counter
import argparse
import json

from run import HERE, BASE, JUDGES, patch, exclusion_policy, run_path, select, native, Transport
from run import archived, digest, SUIT, args_for
from analyze import pairs


def grades(path, cache, old, offline):
    cases, alt, _ = select(path)
    base = json.loads((HERE/"outcomes.json").read_bytes())
    original, _ = archived(cases, old)
    frozen = Transport(cache, True)
    with run_path(str(BASE / "final_admission_ablation_v1/trial.py"))["bypass"](), patch.object(
            exclusion_policy, "exclusion_writer", lambda wire, ipe, mle: wire):
        double = {i: native(v, frozen, False)[0]["double"] for i, v in cases.items()}
    inputs = {}
    for r in base:
        i = r["row"]
        for k, ans in (("double",double[i]),("full",original[i,"full"])):
            assert ans and digest(ans)==r["arms"][k]["sha256"]
            q,facts,_,_=cases[i]
            for profile, hist in (("orig",facts),("alt",alt[i][1])):
                for m in JUDGES:
                    inputs[i,k,profile,m] = args_for(m, SUIT, {"问题":q,"历史":hist,"回答":ans})
    api = Transport(cache, offline)
    jobs = sorted(inputs,key=digest)
    with ThreadPoolExecutor(max_workers=12) as pool:
        results = dict(zip(jobs, pool.map(lambda key: api.call(inputs[key],1),jobs)))
    out = []
    for r in base:
        i = r["row"]
        values = {}
        for k in ("full","double"):
            values[k]={p:{m:results[i,k,p,m] for m in JUDGES} for p in ("orig","alt")}
            if r["arms"][k]["sha256"]==r["arms"]["writer"]["sha256"]:
                assert all(values[k][p]==r["arms"]["writer"][p] for p in ("orig","alt"))
        out.append(dict(row=i,**values))
    dest = cache/"additional.json"
    if dest.exists():
        assert json.loads(dest.read_bytes())==out
    else:
        dest.write_text(json.dumps(out,indent=2)+"\n",encoding="utf8")
    print("Grades",Counter(results.values()),api.client.request_counts if api.client else "offline")


def summarize(path):
    rows=json.loads((HERE/"outcomes.json").read_bytes())
    controls=json.loads(path.read_bytes())
    assert len(rows)==len(controls)==47
    for r, ext in zip(rows, controls):
        assert r["row"]==ext["row"]
        for k in ("double","full"):
            r["arms"][k].update(ext[k])
    for m in JUDGES:
        print(m)
        for w in ("orig","alt"):
            for k in ("full","double","withheld"):
                clean=[r for r in rows if all(r["arms"][a][w][m] for a in (k,"writer"))]
                print(w,k,len(clean),pairs(*[[int(r["arms"][a][w][m]) for r in clean]
                                          for a in ("writer",k)]))
        for k in ("writer","withheld","double","full"):
            print(k,Counter("".join(r["arms"][k][w][m] or "?" for w in ("orig","alt")) for r in rows))


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("args",nargs="*",type=Path)
    p.add_argument("--offline",action="store_true")
    a=p.parse_args()
    if len(a.args)==3:
        grades(*a.args,a.offline)
    else:
        summarize(a.args[0] if a.args else HERE/"additional.json")
