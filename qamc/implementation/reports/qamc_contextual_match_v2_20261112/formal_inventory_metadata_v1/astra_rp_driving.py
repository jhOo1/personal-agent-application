"""Same-history action review of the archived RP answer on all 24 exposed driving inputs."""
from argparse import ArgumentParser
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from runpy import run_path
import json

from astra_crossed_drive import load, prepare
from astra_crossed_support import MODEL, PROMPT, review, valid


def verdict(path, payload):
    req=load(path/"request.json")
    assert req["model"]==MODEL and req["messages"][0]["content"]==PROMPT
    assert json.loads(req["messages"][1]["content"])==payload
    receipt=load(path/"receipt.json")
    if receipt["status"]!="valid":
        return "missing"
    result=load(path/"rating.json")
    assert valid(result,payload) and receipt["returned_model"]==MODEL
    return result["verdict"]


def main(forms, runs, dispatch):
    jobs, panels=prepare(forms,runs)
    uids={k["family"]:k["original_uid"] for k in load(forms/"coordinator_only.json")}
    dev=load(runs/"b2_direct_packet_v1/private/FROZEN.json")["cards"]
    frames=load(runs/"admission_rp_reference_v1/private/FROZEN.json")["jobs"]
    replay=run_path(str(runs.parents[1]/"reports"/runs.name/"b2_rpe_author_aggregate_v1/replay.py"))
    rows=replay["original_rows"](set(uids.values()))
    old=runs/"astra_crossed_drive_v1"
    dest=runs/"astra_rp_driving_v1"
    payloads={}
    for family,panel in panels.items():
        u=uids[family]
        answer=rows[u]["answer"]
        for track in ("DetailedJudge","Figure14Judge"):
            wire=replay["render"](dev[u]["score_frames"][track],answer)
            assert wire["messages"]==frames[u][track]["messages"]
        payloads[family]={**jobs[panel["KEEP","drive"]],"answer":answer}
    assert len(payloads)==24
    if dispatch:
        dest.mkdir(mode=0o700,exist_ok=False)
        with ThreadPoolExecutor(6) as pool:
            list(pool.map(lambda f:review(payloads[f],dest/str(f),PROMPT,valid),sorted(payloads)))
    records=Counter()
    aligned=Counter()
    keep_grades=load(runs/"qamc_p_fixed_writer_qwen_grading_v1/private/SETTLED.json")["grades"]
    rp_grades=load(runs/"admission_rp_reference_v1/private/SETTLED.json")
    for f,panel in panels.items():
        vals=[verdict(old/panel[a,"drive"],jobs[panel[a,"drive"]]) for a in ("KEEP","EMPTY")]
        rp=verdict(dest/str(f),payloads[f])
        records["/".join([*vals,rp])]+=1
        if vals==["fail","fail"] and rp=="pass":
            for track in ("DetailedJudge","Figure14Judge"):
                keep=keep_grades[track].get(uids[f],{}).get("KEEP",{})
                other=rp_grades[track]["cells"].get(uids[f],{})
                if keep.get("status")==other.get("status")=="OK":
                    if track=="DetailedJudge":
                        keep,other=keep["match"],other["match"]
                    assert keep["positions"]==other["positions"]
                    delta=other["matched"]-keep["matched"]
                    aligned[track+("_RP_higher" if delta>0 else "_KEEP_higher" if delta<0 else "_tie")]+=1
                    aligned[track+"_positions"]+=keep["positions"]
                    aligned[track+"_RP"]+=other["matched"]
                    aligned[track+"_KEEP"]+=keep["matched"]
    return dict(order=["KEEP","EMPTY","RP"], counts=records, rescue_subset_qwen=aligned,requests=len(payloads),
                missing_usage=sum(load(dest/str(f)/"receipt.json").get("usage") is None for f in payloads))


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("forms",type=Path)
    p.add_argument("runs",type=Path)
    p.add_argument("--dispatch",action="store_true")
    a=p.parse_args()
    print(json.dumps(main(a.forms.resolve(),a.runs.resolve(),a.dispatch),indent=2,sort_keys=True))
