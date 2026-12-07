"""Summarize structure of private replies without publishing answers or salvaging grades."""
from collections import Counter
import json
from pathlib import Path
import sys

base=Path(sys.argv[1]).resolve()/"runs"/Path(__file__).resolve().parent.parent.name
summary={}
for name in ("source_balanced_client_check_v1","source_balanced_client_format_v1"):
    counts=Counter()
    for arm in ("qamc","rp","memadapter"):
        p=base/name/"private"/arm
        receipt=json.loads((p/"receipt.json").read_bytes())
        if receipt.get("status")!="answered":
            counts["missing_text"]+=1
            continue
        text=json.loads((p/"answer.json").read_bytes()).strip()
        try:
            obj,end=json.JSONDecoder().raw_decode(text)
        except ValueError:
            counts["no_leading_json"]+=1
            continue
        if not isinstance(obj,dict):
            counts["non_object"]+=1
        elif text[end:].strip():
            counts["text_after_object"]+=1
        elif isinstance(obj.get("Judge"),str):
            counts["textual_judge_in_single_object"]+=1
        else:
            counts["other_single_object"]+=1
    assert sum(counts.values())==3
    summary[name]=dict(counts)
print(json.dumps(summary,indent=2))
