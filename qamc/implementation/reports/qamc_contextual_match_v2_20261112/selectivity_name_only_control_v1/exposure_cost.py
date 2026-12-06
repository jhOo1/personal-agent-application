"""Check actual wire diffs, nickname occurrence, and matched cold inference usage."""
from collections import Counter, defaultdict
from pathlib import Path
import json
import re
import sys
from settle import HERE, read

sys.path.insert(0,str(HERE.parent/"selectivity_withdrawal_v1"))
from deployment_cost import digest


def audit(repo):
    root=repo/"runs"/HERE.parent.name
    old=root/"selectivity_withdrawal_v1"
    new=root/HERE.name
    full={i["unit"]["root_id"]:i["request"] for i in read(old/"private/Writer_MANIFEST.json")["units"]
          if i["unit"]["method"]=="FULL"}
    new_by_id={i["unit"]["root_id"]:i["request"] for i in read(new/"private/Writer_MANIFEST.json")["units"]}
    all_wires=read(old/"private/Writer_MANIFEST.json")["units"]
    withdrawals={i["unit"]["root_id"]:i["request"] for i in all_wires if i["unit"]["method"]=="WITHDRAW"}
    extra_lines=Counter()
    names={}
    for u, wire in full.items():
        msg,=wire["messages"]
        lines=msg["content"].splitlines(keepends=True)
        hits=[(i,m[1]) for i,line in enumerate(lines) if (m:=re.search(r'\bcalled\s+["“]([^"”]+)["”]',line,re.I))]
        (i,name),=hits
        names[u]=re.compile(r"(?<!\w)"+re.escape(name)+r"(?!\w)",re.I)
        assert new_by_id[u]=={**wire,"messages":[{**msg,"content":"".join(lines[:i]+lines[i+1:])}]}
        remaining=new_by_id[u]["messages"][0]["content"].splitlines(keepends=True)
        target=withdrawals[u]["messages"][0]["content"].splitlines(keepends=True)
        # The full selector should also remove the named line. Check that every
        # difference to the name-only control is a deletion with order preserved.
        position=0
        for line in remaining:
            if position<len(target) and line==target[position]:
                position+=1
        assert position==len(target)
        extra_lines[len(remaining)-len(target)]+=1
    literal=Counter()
    for base in (old,new):
        for r in read(base/"private/SETTLED.json")["rows"]:
            if r["actor_status"]=="OK":
                literal[r["method"]+"_answers"]+=1
                literal[r["method"]+"_name_present"]+=bool(names[r["uid"]].search(r["answer"]))
    # Check exact selector responses, as in the original cold-cost analysis.
    archived={r["uid"]:r for r in read(repo/"reports"/HERE.parent.name/"paper_baseline_validation_156_v1/RESULT_ROWS.json")
              if r["method"]=="GEPA_SELECTED_BOUNDS" and r["uid"] in full}
    prep=defaultdict(set)
    for folder in ("paper_baseline_validation_156_v1","window_05_behavioral_probes_v1",
                   "window_05_behavioral_codec_v2","window_06_transfer_codec_v2"):
        for path in (root/folder).glob("**/generation/execution/visible/*/record.json"):
            v=read(path); u=v["unit"]["root_id"]
            if u in archived and v["status"]=="OK" and v.get("usage") and v["request_sha256"]==digest(archived[u]["selector_request"]):
                if read(path.with_name("request.json"))==archived[u]["selector_request"] and read(path.with_name("response.json"))["answer"]==archived[u]["selector_answer"]:
                    prep[u].add(v["usage"]["total_tokens"])
    totals=Counter()
    for folder in (old,new):
        for p in (folder/"Writer/visible").glob("*/record.json"):
            v=read(p); u=v["unit"]["root_id"]; arm=v["unit"]["method"]
            if len(prep[u])==1 and v.get("usage") and v["status"]=="OK":
                totals[arm+"_tasks"]+=1
                totals[arm+"_tokens"]+=v["usage"]["total_tokens"]+(next(iter(prep[u])) if arm=="WITHDRAW" else 0)
    return dict(verified_wires=len(new_by_id),letters_by_number_of_additional_lines_withdrawn=dict(extra_lines),literal=literal,cold=totals)

if __name__=="__main__":
    print(json.dumps(audit(Path(sys.argv[1])),indent=2))
