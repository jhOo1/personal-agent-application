"""Bind the exposed empty-native score cells to their original wide assignment and physical grade."""
import json
import os
from pathlib import Path
import sqlite3
import sys
from collections import Counter,defaultdict

HERE=Path(__file__).resolve().parent
if __name__=="__main__" and not os.environ.get("QAMC_VERIFY_EMPTY_GRADE"):
    launcher=HERE.parent/"b2_rpe_released_memadapter_v1/trial.sh"
    os.environ["QAMC_VERIFY_EMPTY_GRADE"]=str(Path(__file__).resolve())
    old='script="$1/released_comparison.py"'
    assert launcher.read_text().count(old)==1
    os.execvp("bash",["bash","-c",launcher.read_text().replace(old,'script="$QAMC_VERIFY_EMPTY_GRADE"'),str(launcher),*sys.argv[1:]])

from count_gap import REPO,ROOT,READ,sha,require,receipt,offline,guarded_delivery
from closure_audit import rpe_score
from proposals.qamc_protocol_alignment.sampling import sampling_key


def project(path,array,condition,allowed):
    with sqlite3.connect(":memory:") as db:
        sql="SELECT value FROM json_each(?,?) WHERE json_extract(value,?) IN (SELECT value FROM json_each(?))"
        return [json.loads(v) for v, in db.execute(sql,(path.read_bytes(),array,condition,json.dumps(sorted(allowed))))]


def check(donors):
    root=ROOT/"qwen_fixed_judge_wide_v1";priv=root/"private"
    parent=ROOT/"b2_direct_packet_v1/private"
    base=READ(parent/"FROZEN.json");settled=READ(parent/"SETTLED.json");service=base["service"]
    require(settled["freeze"]==sha(base),"Changed incumbent")
    allowed=set(base["cards"])
    require(sha(donors)==READ(HERE/"ARCHIVED_COUNTS.json")["physical_donor_map_sha256"],"Development donor map changed")
    grades={(u,t):(h,REPO/p) for u,a,t,h,p in donors["grades"] if a=="EMPTY_NATIVE"}
    writer={u:(h,REPO/p) for u,a,h,p in donors["writers"] if a=="EMPTY_NATIVE"}
    target={u for u,t in grades}
    frames=defaultdict(list)
    for u,t,a,ah,_,w in project(priv/"FROZEN.json","$.wires","$[0]",target):
        if (u,t) in grades and sha(w)==grades[u,t][0]:frames[u,t].append((a,ah,w))
    out=Counter()
    for t in ("DetailedJudge","Figure14Judge"):
        cells={(u,a):s for u,a,s in project(priv/(t+"_EXACT_SCORE_CELLS.json"),"$.scores","$[0]",target)}
        bywire=defaultdict(set)
        for u,a,e in project(priv/(t+"_ARCHIVE.json"),"$","$[0]",allowed):
            bywire[e["request_sha256"]].add((REPO/e["archive"]).parent/"visible"/e["archive_unit"]/"record.json")
        for row in project(priv/(t+"_MANIFEST.json"),"$.units","$.unit.root_id",allowed):
            bywire[sha(row["request"])].add(root/t/"visible"/sampling_key(row["unit"])/"record.json")
        for u in sorted(target):
            h,p=grades[u,t]
            require(bywire[h]=={p},"Previous dispatch/cached representative differs from selected physical scorer")
            wh,wp=writer[u];ww=READ(wp.with_name("request.json"));card=base["cards"][u]
            tr=settled["traces"][u]["GENERAL_ONE"]
            require(sha(ww)==wh and len(frames[u,t])>0,"Missing exact logical cell")
            delivered=guarded_delivery(receipt(str(wp),ww,service)["answer"],tr["permission_packet"],card["sources"])
            for a,ah,w in frames[u,t]:
                require(sha(delivered)==ah and READ(p.with_name("request.json"))==w and
                        rpe_score(receipt(str(p),w,service),card,t)==cells[u,a],
                        "Wrong logical task, delivered text, physical grade, or parsed grade")
            out["logical_bound"]+=1
            out["same_uid" if READ(p)["unit"]["root_id"]==u else "different_physical_uid"]+=1
            out["wide_physical" if p.is_relative_to(root) else "wide_import_from_crossover"]+=1
    require(out["logical_bound"]==110,"Archived score allocation changed")
    return {**out,"tasks":len(target),"score_donors":len({p for h,p in grades.values()}),"new_calls":0}


if __name__=="__main__":
    sys.addaudithook(offline)
    print(json.dumps(check(READ(Path(sys.argv[1]))),sort_keys=True,indent=2))
