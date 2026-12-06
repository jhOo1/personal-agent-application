"""Factorial deletion of two adjacent optional itinerary sentences in one development answer."""
import argparse
import json
from pathlib import Path
from runpy import run_path


def read(p):
    return json.loads(p.read_bytes())


def run(root, dispatch):
    import sys
    sys.path[:] = [p for p in sys.path if Path(p).resolve() != Path(__file__).resolve().parent]
    from wide_inventory import CORE, CROSS, RANK
    from qamc.common import sha
    from qamc.transport_helpers import read_reference
    uid = "rpeval/formal_multi_v1/implicit/130"
    base = root/"admitted_plan_ablation_v1"
    tracks = ("DetailedJudge","Figure14Judge")
    case = read(root/"unified_development_panel_v1/private/FROZEN.json")["cards"][uid]
    assert case["partition"] == "development"
    frame = read(root/"figure17_memgate_wide_v1/private/FROZEN.json")["cards"][uid]
    def archived(stage):
        matches = []
        for p in (base/stage/"visible").glob("*/record.json"):
            r = read(p)
            if r["unit"]["root_id"]==uid and r["unit"]["method"]=="scoped":
                assert r["status"]=="OK" and r["reference_config_sha256"]==service
                matches.append((r,read(p.with_name("request.json")),read(p.with_name("response.json"))))
        [match] = matches
        return match
    service = read_reference()[1]
    rec, wire, res = archived("Writer")
    assert sha(wire)==rec["request_sha256"] and json.loads(wire["messages"][1]["content"])["task"]==case["task"]
    ans = res["answer"]
    [paragraph] = [s for s in ans.splitlines() if s.startswith("如果想加一天")]
    control, target, tail = paragraph.split("。")
    assert not tail and target.startswith("若一定去天门山") and "芙蓉镇" in control
    control += "。"
    target += "。"
    assert ans.count(paragraph)==1 and paragraph==control+target
    variants={k:ans.replace(paragraph,s) for k,s in (("remove_target",control),("remove_control",target),("remove_both",""))}
    output = root/"travel_option_factorial_v1"
    jobs = {}
    originals = {}
    for t in tracks:
        rec, orig, res = archived(t)
        def render(text):
            return dict(CORE.judge_wire_for(frame["frames"][t],text),model="qwen3.8-flash")
        assert orig==render(ans) and sha(orig)==rec["request_sha256"]
        originals[t]=CROSS["score"](dict(status="OK",answer=res["answer"]),frame["positions"],t)
        jobs[t]={(uid,k):render(v) for k,v in variants.items()}
    private=output/"private"
    if dispatch:
        output.mkdir(mode=0o700,exist_ok=False)
        private.mkdir()
        reg=dict(study=output.name,service=service,limits={t:3 for t in tracks},
                 wires={t:[sha(w) for w in jobs[t].values()] for t in tracks})
        RANK["PROBE"].freeze(private/"FROZEN.json",reg)
        impl=run_path(str(root.parents[1]/"reports"/root.name/"scoped_constructive_planning_v1/study.py"))["Dispatch"]
        impl.__init__.__globals__.update(RUN=output,PRIVATE=private)
        engine=impl(reg)
        scores={}
        for t in tracks:
            scores[t]={k:CROSS["score"](r,frame["positions"],t) for (_,k),r in engine.stage(t,jobs[t],score=True).items()}
        RANK["PROBE"].freeze(private/"scores.json",scores)
    scores=read(private/"scores.json")
    out={}
    for t in tracks:
        out[t]={}
        for k,g in dict(original=originals[t],**scores[t]).items():
            match=g.get("match") if t=="DetailedJudge" else g
            out[t][k]=match.get("matched") if match and g.get("status")=="OK" else None
    receipts=[read(p) for t in tracks for p in (output/t/"visible").glob("*/record.json")]
    return dict(positions=frame["positions"],scores=out,target_chars=len(target),control_chars=len(control),
                calls=len(receipts),known_tokens=sum((r.get("usage") or {}).get("total_tokens",0) for r in receipts),
                unknown_usage=sum(not r.get("usage") for r in receipts))

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("root",type=Path)
    parser.add_argument("--dispatch",action="store_true")
    args=parser.parse_args()
    print(json.dumps(run(args.root.resolve(),args.dispatch),indent=2))
