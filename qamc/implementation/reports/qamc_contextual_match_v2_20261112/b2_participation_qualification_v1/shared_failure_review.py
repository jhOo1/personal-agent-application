"""Verify an unblinded lower-bound reading of the archived 14 double failures.

Position numbers annotate four original rubric explanations, not the generator.
"""
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import sys
from current_anchor import analyze,read

# Exposed development rows only. Values are one-based author preference positions.
COMMON = {"explicit/005":1,"explicit/008":5,"explicit/014":5,"explicit/057":2,
          "explicit/133":4,"explicit/143":3,"implicit/048":2,"implicit/070":2,
          "implicit/123":5,"implicit/147":7}
TRACKS=("DetailedJudge","Figure14Judge")
ARMS=("FULL","GENERAL","FEASIBLE")


def digest(s):
    return hashlib.sha256(s.encode()).hexdigest()


def evaluate(root):
    run=root/"feasible_fallback_writer_v1"
    settled=read(run/"private/SETTLED.json")
    index={}
    for track in (*TRACKS,"Writer"):
        for path in (run/track/"visible").glob("*/record.json"):
            meta=read(path)
            key=(track,meta["unit"]["root_id"],meta["unit"]["method"])
            assert key not in index
            index[key]=path
    def project(targets,result,cards,*unused):
        rows=[]
        total=Counter()
        for uid in targets:
            if any(result[uid][m] is not False for m in ("anchor","rp","adapter")) or uid not in settled["writers"]:
                continue
            grades=settled["grades"]
            n=cards[uid]["positions"]
            if any(all((grades[t][uid][a].get("match",grades[t][uid][a]))["matched"]==n for t in TRACKS)
                   for a in ("GENERAL","FEASIBLE")):
                continue
            short="/".join(uid.split("/")[-2:])
            roles=re.search(r"【intent】[：:]\s*([ABC]+)",cards[uid]["score_frames"]["DetailedJudge"]["messages"][-1]["content"])[1]
            assert len(roles)==n
            pos=COMMON.get(short)
            hashes=[]
            for t in TRACKS:
                for a in ("GENERAL","FEASIBLE"):
                    p=index[t,uid,a]
                    raw=read(p.with_name("response.json"))["answer"]
                    parsed=json.JSONDecoder().raw_decode(raw[raw.index("{"):])[0]
                    reason=parsed.get("reason") or parsed["Reason"]
                    assert reason.strip()
                    hashes.append(digest(reason))
            packet=[json.loads(read(index["Writer",uid,a].with_name("request.json"))["messages"][1]["content"])
                    for a in ("GENERAL","FEASIBLE")]
            assert packet[0]==packet[1]
            total["assessed"]+=1
            if pos is not None:
                assert roles[pos-1]=="A"
                mid=cards[uid]["sources"][pos-1]["memory_id"]
                visible=mid in {s["memory_id"] for s in packet[0]["history"]}
                role=packet[0]["uses"]["influence"]["positions"].get(mid)
                total["common_explicit_A"]+=1
                total["cited_A_visible"]+=visible
                total["cited_A_predicted_"+str(role)]+=1
            rows.append(dict(reason_sha256=hashes,common_position=pos))
        assert len(rows)==14 and total["common_explicit_A"]==len(COMMON)==10
        return dict(counts=total,reviewed_reasons=rows)
    return analyze(root,project)


if __name__=="__main__":
    print(json.dumps(evaluate(Path(sys.argv[1])),indent=2))
