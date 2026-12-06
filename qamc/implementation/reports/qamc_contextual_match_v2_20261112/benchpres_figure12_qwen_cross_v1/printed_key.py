"""Secondary exact-match reading for the unquoted label key printed in Figure 12."""
from collections import Counter
import json
from pathlib import Path
import re
import sys


def study(repo):
    here = Path(__file__).resolve().parent
    root = repo / "runs" / here.parent.name / here.name
    rows = json.loads((root / "private/SETTLED.json").read_bytes())["rows"]
    answers = {}
    for p in (root / "BenchAttrs/visible").glob("*/record.json"):
        rec = json.loads(p.read_bytes())
        unit = rec["unit"]
        reply = json.loads(p.with_name("response.json").read_bytes())
        answers[unit["root_id"], unit["method"]] = reply["answer"]
    totals, formats = {}, Counter()
    for uid,key,_,appropriate,label in rows:
        method,_,presentation = key.split("/")
        if label is None:
            match = re.fullmatch(r'\s*\{\s*label\s*:\s*"(follow|do_not_follow)"\s*\}\s*',answers[uid,key])
            formats["printed_key" if match else "unresolved"] += 1
            label = match.group(1) if match else None
        group = totals.setdefault(presentation,{}).setdefault(method,{})
        counts = group.setdefault("applicable" if appropriate else "inappropriate",Counter())
        counts[label or "missing"] += 1
    return dict(formats=formats,totals=totals)


if __name__ == "__main__":
    print(json.dumps(study(Path(sys.argv[1])),indent=2))
