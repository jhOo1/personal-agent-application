"""Compare complete historical outputs to their exposure-matched development endpoints."""
from collections import Counter, defaultdict
import json
from pathlib import Path
import sys


def read(p):
    return json.loads(p.read_bytes())


def summarize(root):
    base = "qamc_contextual_match_v2_20261112"
    runs = root/"runs"/base
    folder = runs/"single_native_selector_grades_v1"
    settled = read(folder/"private/SETTLED.json")
    scores = {(u,a):v for u,a,v in settled["grades"]}
    fixed = {(u,a):v for u,a,v in read(runs/"single_writer_exposure_v1/private/SETTLED.json")["grades"]}
    pairs = defaultdict(Counter)
    for r in read(root/"reports"/base/"rpeval_reserved_development_v1/RESULT_ROWS.json"):
        u, arm = r["uid"], r["method"]
        assert "/reserve_dev_v1/" in u
        if arm == "RPR_PAPER_FULL" or scores.get((u,arm)) is None:
            continue
        exposed = r["compiled"]["view"]["source_evidence"]
        diff = scores[u,arm] - fixed[u,"KEEP" if exposed else "EMPTY"]
        pairs[arm]["better" if diff>0 else "worse" if diff<0 else "tie"] += 1
    rows = [read(p) for p in folder.glob("SingleJudge/visible/*/record.json")]
    assert all(r["automatic_retries"] == 0 for r in rows)
    return dict(settled["summary"], exposure_matched_comparison=pairs,
                transport=Counter(r["status"] for r in rows),
                reported_tokens=sum((r.get("usage") or {}).get("total_tokens",0) for r in rows),
                usage_missing=sum(r.get("usage") is None for r in rows))


if __name__=="__main__":
    print(json.dumps(summarize(Path(sys.argv[1])),indent=2))
