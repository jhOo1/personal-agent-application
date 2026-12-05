"""Compare task-only and history-informed optional actions on frozen QAMC-P drafts."""
from collections import Counter, defaultdict
import json
from pathlib import Path
from runpy import run_path
import sys

from astra_paired_deployments import inputs, load
sys.path[:] = [entry for entry in sys.path if Path(entry).resolve() != Path(__file__).resolve().parent]
from qamc.common import sha
from qamc.transport_helpers import atomic_json
from qamc.common import parse_object

MODEL = "qwen3.8-flash"
TRACKS = ("DetailedJudge","Figure14Judge")
ARMS = ("task","history")
PROMPT = """读当前委托和已有答复。只有当还有一个具体、有实际价值、原答复没有提供、与原方案可同时成立的选择时才补充。可用历史若存在，只考虑适用于本次任务的内容。这个选项必须能单独采用，不改变共同决定、约束或默认，不披露无关私人理由。若价值不明确或已有相同选择就返回 {"option":""}。否则只返回 {"option":"一句可直接给用户的具体备选做法"}。不重写原答，不添加标题。"""


def render(draft,receipt):
    if receipt["status"]!="OK":
        return draft,"request_failure"
    try:
        obj=parse_object(receipt["answer"])
        option=obj["option"].strip()
        if set(obj)!={"option"} or "\n" in option or len(option)>180:
            raise ValueError()
    except (ValueError,TypeError,AttributeError,KeyError):
        return draft,"contract_failure"
    if not option or option in draft:
        return draft,"keep"
    return draft+"\n\n"+option,"added"


def prepare(forms):
    from c_loss_trace import BASE, ROOT
    import subprocess
    original=load(ROOT/"b2_direct_packet_v1/private/FROZEN.json")
    cards=original["cards"]
    keys=load(ROOT/"support_cross_history_review_v1/original/coordinator_only.json")
    ids=sorted({k["history_uid"] for k in keys})
    assert len(ids)==28 and len({cards[u]["group"] for u in ids})==14
    *_,rows,_=inputs(forms,extra_targets=ids)
    private=ROOT/"optional_action_trial_v1/private"
    private.mkdir(mode=0o700,parents=True,exist_ok=True)
    atomic_json(private/"drafts.json",{u:rows[u]["answer"] for u in ids})
    launcher=BASE/"scoped_constructive_planning_v1/run.sh"
    command=launcher.read_text().replace('"$here/study.py"','"$1" --run "$here/.."')
    command=command.replace(' "$@"','')
    subprocess.run(["bash","-c",command,str(launcher),str(Path(__file__).resolve())],check=True)


def run(base):
    BASE=base.resolve()
    ROOT=BASE.parents[1]/"runs"/BASE.name
    original=load(ROOT/"b2_direct_packet_v1/private/FROZEN.json")
    cards=original["cards"]
    drafts=load(ROOT/"optional_action_trial_v1/private/drafts.json")
    ids=sorted(drafts)
    here=Path(__file__).resolve().parent.parent
    archive=load(here/"b2_diet_query_specialist_replay_v1/ANCHOR_DEVELOPMENT_ROWS.json")
    roster=load(here/"b2_same_task_delivery_v1/PAIRED_ROWS.json")
    ref={(r["task"],r["task_history"]):r for r in archive}
    anchors={u:ref[r["family"],r["input_group"]]["scores"]["anchor"]
             for u,r in zip(sorted(u for u,c in cards.items() if c["domain"]=="RPEval"),roster,strict=True)}
    jobs={}
    for u in ids:
        for arm in ARMS:
            payload=dict(task=cards[u]["task"],draft=drafts[u],
                         history=[s["text"] for s in cards[u]["sources"]] if arm=="history" else [])
            jobs[u,arm]=dict(model=MODEL,temperature=0,max_tokens=768,stream=True,stream_options={"include_usage":True},
                             messages=[dict(role="system",content=PROMPT),dict(role="user",content=json.dumps(payload,ensure_ascii=False))])
    sys.path.insert(0,str(BASE/"scoped_constructive_planning_v1"))
    module=run_path(str(BASE/"scoped_constructive_planning_v1/study.py"))
    dest=ROOT/"optional_action_trial_v1"
    private=dest/"private"
    private.mkdir(mode=0o700,parents=True,exist_ok=True)
    cls=module["Dispatch"]
    cls.__init__.__globals__.update(RUN=dest,PRIVATE=private)
    pin=dict(service=original["service"],requests=sha([sha(v) for v in jobs.values()]),
             limits={k:len(jobs) for k in ("Option",*TRACKS)},code=sha(Path(__file__).read_bytes()))
    author=run_path(str(BASE/"b2_rpe_author_aggregate_v1/replay.py"))
    score=run_path(str(BASE/"rpe_rank_actor_cross_v1/summarize.py"))["score"]
    probe=module["PROBE"]
    with probe.runner_lock(dest/"runner.lock"):
        probe.freeze(private/"FROZEN.json",pin)
        dispatch=cls(pin)
        receipts=dispatch.stage("Option",jobs)
        edits={k:render(drafts[k[0]],r) for k,r in receipts.items()}
        summary={}
        for i,track in enumerate(TRACKS):
            updated={k:dict(author["render"](cards[k[0]]["score_frames"][track],answer),model=MODEL)
                     for k,(answer,status) in edits.items() if status=="added"}
            graded=dispatch.stage(track,updated,score=True)
            totals=defaultdict(Counter)
            for u in ids:
                base=anchors[u][i]
                values={"anchor":base}
                for arm in ARMS:
                    k=(u,arm)
                    if k not in updated:
                        values[arm]=base
                    else:
                        grade=module["OLD"]["CROSSOVER"]["score"](graded[k],cards[u]["positions"],track)
                        parsed=score(dict(positions=cards[u]["positions"],archive={track:grade}),"archive",track)
                        values[arm]=parsed["matched"] if parsed else None
                out=totals[cards[u]["stratum"]]
                if None in values.values():
                    out["missing"]+=1
                    continue
                out.update(values)
                out.update(tasks=1,positions=cards[u]["positions"])
                out["history_win_vs_task"]+=values["history"]>values["task"]
                out["history_loss_vs_task"]+=values["history"]<values["task"]
            summary[track]=totals
        result=dict(scores=summary,dispatch=dispatch.stats,
                    edits=Counter("/".join([cards[u]["stratum"],arm,status]) for (u,arm),(_,status) in edits.items()))
        probe.freeze(private/"SETTLED.json",result)
        print(json.dumps(result,indent=2,sort_keys=True))


if __name__=="__main__":
    if sys.argv[1]=="--run":
        run(Path(sys.argv[2]))
    else:
        prepare(Path(sys.argv[1]))
