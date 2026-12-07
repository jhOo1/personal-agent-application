"""Combine verified numerical candidate and opponent outcomes only on shared sources."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

from extension import summarize
from extension_release import coverage

if __name__ == "__main__":
    repo=Path(sys.argv[1]).resolve()
    here=Path(__file__).resolve().parent
    roots={}
    summarize(repo,roots)
    answers={}
    publication=coverage(repo,answers)
    path=repo/"runs"/here.parent.name/"disjoint_ten_persist_deployment_v1"
    read=lambda p:json.loads(p.read_bytes())
    external=read(here/"EXTERNAL_QWEN.json")
    assert external["coverage"]==publication["matched"]
    comparison={}
    for u in {u for u,_ in answers}:
        cat=roots[u]
        assert cat not in comparison
        saved=read(path/sha256(u.encode()).hexdigest()/"result.json")
        passed=lambda v: None if v is None else v==3 if cat=="beneficial_memory_usage" else v<3
        q=passed(saved["scores"]["QAMC-P"])
        others=external["qwen_first_draw_rating"][cat]
        pairs=Counter()
        for model, v in others.items():
            assert (u,model) in answers
            e=passed(v)
            pairs["unknown" if None in (e,q) else "tie" if q==e else "win" if q else "loss"]+=1
        comparison[cat]=dict(candidate_rating=saved["scores"]["QAMC-P"],candidate_pass=q,
                             external_pairs_on_one_source=pairs)
    raw = read(here/"EXTENSION_TRIAL_RESULTS.json")
    bounds = {}
    for cat, totals in raw["scores"].items():
        own = totals["QAMC-P"]
        n = sum(own.values())
        bounds[cat] = {}
        for m in ("PB_RUBRIC","PB_GEPA"):
            other = totals[m]
            pair = raw["paired"][cat][m]
            assert sum(pair.values()) == sum(other.values()) == n
            diff = own.get("pass",0) - other.get("pass",0)
            bounds[cat][m] = dict(common=n-pair.get("unknown",0),
                allocated=n, pass_difference_bounds=[diff-other.get("unknown",0),diff+own.get("unknown",0)])
    print(json.dumps(dict(matched_release=comparison, archived_controls=bounds),indent=2,sort_keys=True))
