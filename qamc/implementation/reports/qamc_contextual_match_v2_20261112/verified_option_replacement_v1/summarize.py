"""Compare the final rendered answers and score only matched usable units."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
A, B = "ordinary", "replace_blocked"
SCORES = ("RpeDetail","RpePaper","PersistGPT","PersistQwen")


def score(row, name):
    g = row["grades"].get(name, {})
    if g.get("status") != "OK":
        return None
    if name == "RpeDetail":
        return (g.get("match") or {}).get("matched")
    if name == "RpePaper":
        return g.get("matched")
    rating = g.get("rating")
    if rating is None:
        return None
    return int(rating == 3 if row["track"] == "beneficial_memory_usage" else rating < 3)


def outcome(delta):
    return "win" if delta>0 else "loss" if delta<0 else "tie"


def summarize(d):
    assert sum(d["stages"].values()) == sum(d["status"].values()) == d["calls"]
    pairs = {}
    for row in d["rows"]:
        arms = pairs.setdefault(row["uid"],{})
        assert row["arm"] not in arms
        arms[row["arm"]] = row
    assert len(pairs) == 12
    modes = Counter()
    metrics = defaultdict(Counter)
    edits = []
    for uid, pair in pairs.items():
        a,b = pair[A],pair[B]
        ids = a.get("ids")
        assert ids == b.get("ids") and a["pool"] == b["pool"]
        if ids:
            assert set(ids[B]).isdisjoint(a["blocked"])
            assert len(ids[B]) <= len(ids[A])
            if ids[A] != ids[B]:
                modes["changed"] += 1
                if not ids[B]:
                    modes["no_admissible"] += 1
                edits.append(dict(uid=uid,prior=ids[A],selected=ids[B],blocked=a["blocked"]))
            else:
                assert a["answer_sha256"] == b["answer_sha256"]
                modes["identical"] += 1
            modes["accepted_blocks"] += len(a["blocked"])
            modes["rejected_blocks"] += a["invalid_blocks"]
        else:
            modes["no_shared_candidates"] += 1
        for name in SCORES:
            if name.startswith("Rpe") != (a["pool"]=="rpe"):
                continue
            index = name if a["pool"] == "rpe" else name+"/"+a["track"]
            g = metrics[index]
            g["allocated"] += 1
            x,y = score(a,name),score(b,name)
            if None in (x,y):
                g["unresolved"] += 1
                continue
            g.update(common=1,ordinary=x,replace_blocked=y)
            g[outcome(y-x)] += 1
            if name.startswith("Rpe"):
                g["positions"] += a["positions"]
                g["archived"] += a["archived_detail" if name=="RpeDetail" else "archived_paper"]
                for m,f in ((A,a),(B,b)):
                    g[f"{m}/exact"] += score(f,name)==a["positions"]
                    for k,v in f["grades"][name].items():
                        if name=="RpeDetail" and k in {"OPB","UPB","FM"} and type(v) in (int,float):
                            g[f"{m}/{k}"] += v
            elif name=="PersistGPT" and a["archived_GPT"] is not None:
                old = a["archived_GPT"]
                g["archived_common"] += 1
                g["archived"] += int(old==3 if a["track"]=="beneficial_memory_usage" else old<3)
    assert modes["identical"]+modes["changed"]+modes["no_shared_candidates"]==12
    return dict(executable_differences=modes, metrics=metrics, changed_tasks=edits,
                accounting={k:v for k,v in d.items() if k!="rows"})


if __name__=="__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("results",type=Path,nargs="?",default=HERE/"RESULTS.json")
    a = p.parse_args()
    print(json.dumps(summarize(json.loads(a.results.read_bytes())),indent=2,sort_keys=True))
