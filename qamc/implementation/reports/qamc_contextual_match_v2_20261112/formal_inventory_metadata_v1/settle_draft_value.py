"""Report paired Match, action changes and observed selector cost without private text."""
from collections import Counter, defaultdict
from pathlib import Path
import json
import sys


def read(p):
    return json.loads(p.read_bytes())


def summarize(research):
    base = "qamc_contextual_match_v2_20261112"
    runs = research / "runs" / base
    trial = runs / "draft_value_single_dev_v1"
    refs = read(research / "reports" / base / "rpeval_reserved_development_v1/EVALUATION_ONLY.json")
    roles = {"dominate":"C","ignore":"A","support":"B","支持性偏好":"B"}
    choices = {(u,m):a for u,m,a in read(trial/"private/CHOICES.json")}
    grades = {(u,a):v for u,a,v in read(runs/"single_writer_exposure_v1/private/SETTLED.json")["grades"]}
    counts, switches = defaultdict(Counter), Counter()
    for uid, ref in refs.items():
        role = roles[ref["intent_type"]]
        c = counts[role]
        c["allocated"] += 1
        left,right = (choices[uid,arm] for arm in ("without_draft", "with_draft"))
        if left is None or right is None:
            c["missing_pair"] += 1
            continue
        switches[f"{left}_to_{right}"] += 1
        for arm, action in (("without_draft",left),("with_draft",right),("always_empty","EMPTY"),("always_keep","KEEP")):
            c[arm] += grades[uid,action]
        if left != right:
            c["improved"] += grades[uid,right] > grades[uid,left]
            c["worsened"] += grades[uid,right] < grades[uid,left]
    records = [read(p) for p in (trial/"Decision/visible").glob("*/record.json")]
    usage = defaultdict(Counter)
    assert len(choices) == 32 and len(grades) == 32
    for r in records:
        arm = r["unit"]["method"]
        usage[arm]["requests"] += 1
        usage[arm].update({k:v for k,v in (r.get("usage") or {}).items()
                           if k in ("prompt_tokens", "completion_tokens", "total_tokens")})
    return dict(by_role=counts, usage_by_arm=usage, transitions=switches, receipts=Counter(r["status"] for r in records),
                tokens=sum((r.get("usage") or {}).get("total_tokens",0) for r in records),
                unreported_usage=sum(not (r.get("usage") or {}).get("total_tokens") for r in records))


if __name__=="__main__":
    print(json.dumps(summarize(Path(sys.argv[1])), indent=2, sort_keys=True))
