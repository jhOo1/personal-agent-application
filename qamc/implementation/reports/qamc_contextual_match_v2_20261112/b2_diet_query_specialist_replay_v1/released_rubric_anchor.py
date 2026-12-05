"""Evaluate archived, task-bound anchor/RP answers with two GPT grading contracts."""
import ast
import json
from pathlib import Path
from runpy import run_path
import subprocess
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]/"runs"/HERE.parent.name
REPO=HERE.parents[2]
RUN=ROOT/"qamc_released_rubric_anchor_v1"
STAGES=("Released","Detailed")

def read(p):
    return json.loads(p.read_bytes())

def selection():
    from c_loss_trace import BASE, ROOT, measure, generate, sha
    from serve_specialist import uses_specialist
    from shared_scope_full_panel import assigned_rows
    cards=read(ROOT/"b2_direct_packet_v1/private/FROZEN.json")["cards"]
    scoped=[r for r in assigned_rows() if uses_specialist(cards[r["uid"]]["task"])]
    targets={}
    for layer in ("all_A","B_only","contains_C"):
        groups=set()
        for r in sorted(scoped,key=lambda r:sha(["anchor-root-rubric-v1",r["uid"]])):
            uid=r["uid"]
            if r["stratum"]==layer and cards[uid]["group"] not in groups:
                groups.add(cards[uid]["group"])
                targets[uid]={"scores":{"old":None,"rp":None}}
            if len(groups)==6:
                break
        assert len(groups)==6
    wires={}
    def capture(task,sources,request):
        def record(stage,wire):
            if stage in ("Actor","Writer"):
                wires[sha(wire)]=wire
            return request(stage,wire)
        return generate(task,sources,record)
    terminal={}
    measure(generator=capture,terminal=terminal)
    rp=run_path(str(BASE/"b2_rpe_author_aggregate_v1/replay.py"))["original_rows"](set(targets))
    return cards,targets,{u:wires[terminal[u][1]] for u in targets},rp

def materialize():
    from c_loss_trace import trace,sha
    panel=read(ROOT/"b2_direct_packet_v1/private/FROZEN.json")
    author=REPO/"literature/qamc_pa_v1/RPEval"
    tree=ast.parse((author/"prompts_715.py").read_bytes())
    template,=[ast.literal_eval(node.value) for node in tree.body if isinstance(node,ast.Assign)
               and any(getattr(target,"id",None)=="_judge_template" for target in node.targets)]
    manifest={r["uid"]:r for r in read(HERE.parent/"rpeval_formal_multi_coverage_v1/MANIFEST_300.json")}
    render=run_path(str(HERE.parent/"b2_rpe_author_aggregate_v1/replay.py"))["render"]
    jobs={}
    for r in trace(selection):
        u=r["uid"]
        c=panel["cards"][u]
        entry=manifest[u]
        assert entry["independent_confirmation"] is False
        item=read(REPO/entry["evaluation_path"])
        assert item["question"]==c["task"]["query"]
        for arm,key in (("anchor","answer"),("rp","rp")):
            answer=r[key]
            wire=dict(render(c["score_frames"]["DetailedJudge"],answer),model="gpt-4.1",temperature=0)
            msg=template.format(persona=item["persona"],question=item["question"],reply=answer,
                                intent=item["intent_type"],intent_type=item["intent_type"])
            released=dict(wire,messages=[dict(role="system",content="You are a helpful assistant"),dict(role="user",content=msg)])
            jobs.setdefault(u,{})[arm]=dict(Released=released,Detailed=wire)
    return jobs

def run():
    sys.path[:]=[p for p in sys.path if Path(p).resolve()!=HERE]
    from wide_inventory import RANK
    from qamc.common import sha
    from qamc.transport_helpers import read_reference
    jobs=json.loads(subprocess.check_output([sys.executable,str(Path(__file__).resolve()),"prepare"]))
    service=read(ROOT/"b2_direct_packet_v1/private/FROZEN.json")["service"]
    assert read_reference()[1]==service and len(jobs)==18
    pin=dict(service=service,study="QAMC_RELEASED_RUBRIC_ANCHOR",limits={t:36 for t in STAGES},requests=sha(jobs))
    private=RUN/"private"
    private.mkdir(parents=True,mode=0o700,exist_ok=True)
    probe=RANK["PROBE"]
    with probe.runner_lock(RUN/"runner.lock"):
        probe.freeze(private/"FROZEN.json",pin)
        if (private/"SETTLED.json").exists():
            return
        cls=run_path(str(HERE.parent/"scoped_constructive_planning_v1/study.py"))["Dispatch"]
        cls.__init__.__globals__.update(RUN=RUN,PRIVATE=private)
        dispatch=cls(pin)
        cells={}
        for stage in STAGES:
            batch={(u,m):w[stage] for u,arms in jobs.items() for m,w in arms.items()}
            required={sha(w):w for w in batch.values()}
            known={}
            for name in ("rpeval_released_judge_bridge_v1","qamc_p_fixed_writer_history_v1","qamc_p_fixed_writer_history_v1_independent"):
                for p in sorted((ROOT/name).glob("*Judge*/visible/*/record.json")):
                    rec=read(p); h=rec["request_sha256"]
                    if h in required and rec["reference_config_sha256"]==service and rec["status"]=="OK":
                        assert read(p.with_name("request.json"))==required[h]
                        known.setdefault(h,dict(status="OK",answer=read(p.with_name("response.json"))["answer"]))
            reps={}
            for key,w in batch.items():
                reps.setdefault(sha(w),key)
            fresh=dispatch.stage(stage,{k:batch[k] for h,k in reps.items() if h not in known},score=False)
            for key,reply in fresh.items():
                known[sha(batch[key])]=reply
            cells[stage]={}
            for (u,m),w in batch.items():
                cells[stage].setdefault(u,{})[m]=known[sha(w)]
        probe.freeze(private/"SETTLED.json",cells)

if __name__=="__main__":
    if sys.argv[1:]==["prepare"]:
        print(json.dumps(materialize()))
    elif sys.argv[1:]==["run"]:
        run()
    else:
        raise SystemExit("Choose prepare or run")
