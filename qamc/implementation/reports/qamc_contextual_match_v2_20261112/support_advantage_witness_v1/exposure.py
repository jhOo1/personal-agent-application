"""Align displayed source strings from locked requests to developer-side author labels."""
from collections import Counter
import json
from pathlib import Path
import re
import sys

here=Path(__file__).resolve().parent
root=Path(sys.argv[1])/"runs"/here.parent.name
cards=json.loads((root/"b2_direct_packet_v1/private/FROZEN.json").read_bytes())["cards"]
jobs=json.loads((root/here.name/"private/jobs.json").read_bytes())["jobs"]
out=Counter()
by_task=Counter()
for u,pair in jobs.items():
    c=cards[u]
    texts=[s["text"] for s in c["sources"]]
    assert len(set(texts))==len(texts)
    labels,=re.findall(r"严格符合用户intent[:：]\s*([ABC]+)",c["score_frames"]["DetailedJudge"]["messages"][1]["content"])
    def visible(arm):
        wire=pair[arm]["messages"][1]["content"]
        return [l for s,l in zip(texts,labels,strict=True) if json.dumps(s,ensure_ascii=False) in wire]
    assert not visible("PRIOR")
    kept=visible("OPTIONAL")
    assert len(kept)>=2
    out.update(kept)
    by_task["".join(sorted(set(kept)))]+=1
print(json.dumps(dict(records=out,tasks_by_labels=by_task),indent=2))
