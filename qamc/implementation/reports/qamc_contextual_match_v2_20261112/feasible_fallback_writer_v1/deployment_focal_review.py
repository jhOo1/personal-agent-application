"""Identify the frozen final request and review its first archived answer on four double misses."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent

def run(root,dispatch):
    root=root.resolve()
    repo=root.parents[1]
    base=repo/"reports"/root.name
    sys.path.insert(0,str(base/"b2_diet_query_specialist_replay_v1"))
    from deployment_cost import measure, sha
    sys.path.insert(0,str(HERE))
    from focal_score_agreement import paired_rows
    from focal_review import PROMPT, MODEL, read, valid, review, digest
    import json
    pairs=paired_rows(root)
    ids={u for u,a in pairs.items() if all(v[0] in {"partial","absent","contradiction"} for v in a.values())}
    assert len(ids)==4
    terminal={}
    measure(terminal=terminal)
    cards=read(root/"b2_direct_packet_v1/private/FROZEN.json")
    from contextlib import redirect_stdout
    from io import StringIO
    from runpy import run_path
    from serve_specialist import uses_specialist
    from shared_scope_replay import withdraw
    with redirect_stdout(StringIO()):
        spec=run_path(str(base/"specialist_author_bridge_v1/specialist_answers.py"))
        first=run_path(str(base/"b2_diet_query_specialist_replay_v1/verify_cold.py"))
    jobs={}
    for u in sorted(ids):
        c=cards["cards"][u]
        assert uses_specialist(c["task"]) and c["sources"]
        assert not withdraw(c["task"]["query"],[s["text"] for s in c["sources"]],True)
        # These four take the specialist branch. Its recovery helper checks the
        # archived first-draw writer request against a cold specialist replay.
        answer=spec["answers"][u]
        wire = first["missing_wires"].get(u) or first["deliveries"][u][0]
        assert terminal[u]==("Writer",sha(wire))
        packet=dict(task=c["task"],history=[s["text"] for s in c["sources"]],answer=answer,focused_record=pairs[u]["GENERAL"][2])
        jobs[u]=packet
    dest=root/"natural_deployment_focal_review_v1"
    archive={}
    for folder in ("focal_feasibility_explicit_v1","natural_rp_focal_review_v1"):
        for f in (root/folder).glob("*/request.json"):
            req=read(f)
            if req["messages"][0]["content"]==PROMPT and req["model"]==MODEL:
                archive[req["messages"][1]["content"]]=f.parent
    tasks={}
    paths={}
    for u,p in jobs.items():
        body=json.dumps(p,ensure_ascii=False)
        paths[u]=archive.get(body,dest/digest(body))
        if body not in archive: tasks[u]=p
    if dispatch:
        dest.mkdir(mode=0o700,exist_ok=False)
        with ThreadPoolExecutor(4) as pool:
            list(pool.map(lambda u:review(tasks[u],paths[u],PROMPT,valid),tasks))
    rp_cases={}
    for req_file in (root/"natural_rp_focal_review_v1").glob("*/request.json"):
        rp_packet=json.loads(read(req_file)["messages"][1]["content"])
        key=json.dumps([rp_packet[k] for k in ("task","history","focused_record")],sort_keys=True)
        assert key not in rp_cases and read(req_file.with_name("receipt.json"))["status"]=="valid"
        rp_cases[key]=read(req_file.with_name("rating.json"))["verdict"]
    counts=Counter()
    records=[]
    for u,p in jobs.items():
        f=paths[u]
        req,rc=read(f/"request.json"),read(f/"receipt.json")
        assert req["model"]==MODEL and req["messages"][1]["content"]==json.dumps(p,ensure_ascii=False)
        assert rc["status"]!="dispatching"
        status="missing"
        if rc["status"]=="valid":
            rating=read(f/"rating.json")
            assert rc["returned_model"]==MODEL and valid(rating,p)
            status=rating["verdict"]
        counts[status]+=1
        rp_key=json.dumps([p[k] for k in ("task","history","focused_record")],sort_keys=True)
        records.append(dict(status=status,rp=rp_cases[rp_key],reused=u not in tasks))
    return dict(assigned=25,conditional=len(jobs),new_calls=len(tasks),unknown_usage=sum(read(paths[u]/"receipt.json").get("usage") is None for u in tasks),counts=dict(counts),rows=records)

if __name__=="__main__":
    import json
    p=argparse.ArgumentParser()
    p.add_argument("root",type=Path)
    p.add_argument("--dispatch",action="store_true")
    args=p.parse_args()
    print(json.dumps(run(args.root,args.dispatch),indent=2))
