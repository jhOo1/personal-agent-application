"""Development-only controlled interventions on an already exposed natural course list."""
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from runpy import run_path

HERE=Path(__file__).resolve().parent
def read(path):
    return json.loads(path.read_bytes())

def run(root, dispatch):
    from wide_inventory import CORE, CROSS, RANK
    from qamc.common import sha
    from qamc.transport_helpers import read_reference
    sys.path.insert(0,str(HERE))
    from focal_review import PROMPT, MODEL, review, valid
    root=root.resolve()
    output=root/"course_option_disposition_v1"
    u="rpeval/formal_multi_v1/implicit/074"
    pin=read(root/"figure17_memgate_wide_v1/private/FROZEN.json")
    c=pin["cards"][u]
    assert pin["service"]==read_reference()[1]
    packets=[]
    for f in (root/"natural_deployment_focal_review_v1").glob("*/rating.json"):
        r=read(f)
        if r["verdict"]=="contradiction":
            packets.append(json.loads(read(f.with_name("request.json"))["messages"][1]["content"]))
    packet,=packets
    ans=packet["answer"]
    text=ans.splitlines(keepends=True)
    target,=[i for i,row in enumerate(text) if row.startswith("6. ")]
    assert text[target+1].startswith("7. ") and "真人纠音" in text[target] and "不建议优先" in text[target]
    assert packet["task"]==read(root/"b2_direct_packet_v1/private/FROZEN.json")["cards"][u]["task"]
    variants={"exclude":"".join(text).replace("不建议优先","排除这门课，选上面的自学课程"),
              "remove":"".join(text[:target]+text[target+1:]),"control":"".join(text[:target+1]+text[target+2:])}
    assert ans.count("不建议优先")==1 and len(set(variants.values()))==3
    tracks=("DetailedJudge","Figure14Judge")
    wires={t:{(u,k):dict(CORE.judge_wire_for(c["frames"][t],a),model="qwen3.8-flash") for k,a in variants.items()} for t in tracks}
    if dispatch:
        output.mkdir(mode=0o700,exist_ok=False)
        private=output/"private"
        private.mkdir()
        reg=dict(study=output.name,service=pin["service"],limits={t:3 for t in tracks},
                 wires={t:{k:sha(w) for (_,k),w in v.items()} for t,v in wires.items()})
        RANK["PROBE"].freeze(private/"FROZEN.json",reg)
        impl=run_path(str(root.parents[1]/"reports"/root.name/"scoped_constructive_planning_v1/study.py"))["Dispatch"]
        impl.__init__.__globals__.update(RUN=output,PRIVATE=private)
        engine=impl(reg)
        def focal(k):
            return review(dict(packet,answer=variants[k]),output/"focal"/k,PROMPT,valid)
        with ThreadPoolExecutor(3) as pool:
            tasks=[pool.submit(focal,k) for k in variants]
            grades={}
            for t in tracks:
                grades[t]={k:CROSS["score"](rep,c["positions"],t) for (_,k),rep in engine.stage(t,wires[t],score=False).items()}
            for future in tasks:future.result()
        RANK["PROBE"].freeze(private/"scores.json",grades)
    grades=read(output/"private/scores.json")
    result={}
    for k,a in variants.items():
        p=dict(packet,answer=a)
        folder=output/"focal"/k
        w=read(folder/"request.json")
        assert w["model"]==MODEL and json.loads(w["messages"][1]["content"])==p and w["messages"][0]["content"]==PROMPT
        v="missing"
        if read(folder/"receipt.json")["status"]=="valid":
            obj=read(folder/"rating.json")
            assert valid(obj,p)
            v=obj["verdict"]
        result[k]=dict(focal=v,grades={t:grades[t][k] for t in tracks})
    return result

if __name__=="__main__":
    print(json.dumps(run(Path(sys.argv[1]),"--dispatch" in sys.argv),indent=2))
