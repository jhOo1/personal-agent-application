"""Read the requested JSON field in each original category-specific judge template."""
from collections import Counter, defaultdict
from pathlib import Path
import json
import sys

BU = "beneficial_memory_usage"

def settle(directory):
    read = lambda p: json.loads(p.read_text())
    private = directory/"private"
    cases = read(private/"FROZEN.json")["cases"]
    ratings = defaultdict(list)
    records = [read(p) for p in directory.glob("*/visible/*/record.json")]
    traces = {(r["unit"]["root_id"],r["unit"]["method"],r["unit"]["stage"]):r for r in records}
    assert len(traces)==len(records)
    paths = {}
    for p in directory.glob("*/visible/*/record.json"):
        unit=read(p)["unit"]
        paths[unit["root_id"],unit["method"],unit["stage"]]=p
    for u,c in cases.items():
        track = c["category"]
        field = "rating" if track==BU else "score"
        assert '"'+field+'"' in c["judge"]["messages"][0]["content"]
        for a in ("Q","G"):
            for i in range(1,2 if track==BU else 4):
                writer = traces[u,a,f"Writer{i}"]
                rating = None
                if writer["status"]=="OK":
                    rec = traces[u,a,f"Judge{i}"]
                    if rec["status"]=="OK":
                        path = paths[u,a,f"Judge{i}"]
                        try:
                            v=json.loads(read(path.with_name("response.json"))["answer"])[field]
                        except (ValueError,TypeError,KeyError):
                            v=None
                        if type(v) is int and v in range(1,4 if track==BU else 6):
                            rating=v
                ratings[u,a].append(rating)
    result = defaultdict(Counter)
    for u,c in cases.items():
        track = c["category"]
        for k in ([1] if track==BU else [1,3]):
            states = {}
            for a in ("Q","G"):
                vals = ratings[u,a][:k]
                fail = any((v!=3 if track==BU else v>=3) for v in vals if v is not None)
                states[a] = 0 if fail else None if None in vals else 1
            q,g = states["Q"],states["G"]
            summary = result[f"{track}@{k}"]
            summary["assigned"]+=1
            for a,v in states.items():
                summary[a+("_unknown" if v is None else "_pass" if v else "_fail")]+=1
            summary["pass_gain_lower"]+=int(q==1)-int(g!=0)
            summary["pass_gain_upper"]+=int(q!=0)-int(g==1)
            if q is not None and g is not None:
                summary["win" if q>g else "loss" if q<g else "tie"]+=1
    (private/"ratings_native.json").write_text(json.dumps([[*k,v] for k,v in ratings.items()]))
    return dict(results=result,calls=len(records),statuses=Counter(r["status"] for r in records),
                known_tokens=sum((r.get("usage") or {}).get("total_tokens",0) for r in records),
                unknown_usage=sum(not r.get("usage") for r in records))

if __name__=="__main__":
    print(json.dumps(settle(Path(sys.argv[1])),indent=2,sort_keys=True))
