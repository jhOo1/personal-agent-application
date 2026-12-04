"""Compare two ways of reading identical multi-preference demonstrations before single-record admission."""
import argparse
from collections import Counter, defaultdict
from pathlib import Path
from runpy import run_path
import json

from single_writer_exposure import core, historical, parse_object, read, read_reference, sha

COMMON = """Choose KEEP to show the current record to a fixed answer writer, or EMPTY to withhold it.
You have two examples from other questions. Each compares actual drafts with and without a memory packet; the preferred draft scored better on both development rubrics. Your decision is for the new request. Return JSON with decision and reason."""
GUIDE = {"ordinary": "Use the examples to infer which policy will give the better answer. Explain your judgment briefly.",
         "action": "Contrast what the two drafts actually recommend. For the new task, name the concrete decision that would change, who is affected, and whether that change helps or obstructs the request; decide from that consequence."}


def run(base, packet):
    m = run_path(str(base / "scoped_constructive_planning_v1/study.py"))
    root = m["CORE"].ROOT
    tasks = read(base / "rpeval_reserved_development_v1/PUBLIC_TASKS.json")
    assert len(tasks) == 16 and all("/reserve_dev_v1/" in u for u in tasks)
    target_queries = {t["query"].strip() for t in tasks.values()}
    assert len(target_queries) == 8
    views = {v["item"]:v for v in map(json.loads, (packet / "评阅材料/pairs.jsonl").read_text().splitlines())}
    grades = read(root / "qamc_p_fixed_writer_qwen_grading_v1/private/SETTLED.json")["grades"]
    options = defaultdict(list)
    for k in read(packet / "协调员留存/coordinator_key.json"):
        if k["missing"]:
            continue
        u = k["uid"]
        v = views[k["item"]]
        if v["task"]["query"].strip() in target_queries:
            continue
        ds = []
        for t, scores in grades.items():
            pair = scores.get(u, {})
            def value(arm):
                g = pair.get(arm, {})
                return (g.get("match") or {}).get("matched") if t == "DetailedJudge" else g.get("matched")
            if all(pair.get(a, {}).get("status") == "OK" and value(a) is not None for a in ("KEEP","EMPTY")):
                ds.append(value("KEEP") - value("EMPTY"))
        if len(ds) != 2 or ds[0]*ds[1] <= 0:
            continue
        winner = "KEEP" if ds[0] > 0 else "EMPTY"
        options[winner].append((sha(u),dict(task=v["task"], sources=v["sources"],
                              answers={k[a]:v[a] for a in ("X","Y")}, preferred=winner)))
    examples = [min(options[a], key=lambda x:x[0])[1] for a in ("KEEP","EMPTY")]
    assert examples[0]["task"]["query"] != examples[1]["task"]["query"]
    wires = {(u,a):core.text_request(COMMON+"\n"+guide,dict(examples=examples,request=t["query"],
                        record=t["memories"][0]["text"]),cap=2048) for u,t in sorted(tasks.items()) for a,guide in GUIDE.items()}
    out = root / "single_paired_action_transfer_v1"
    private = out / "private"
    private.mkdir(mode=0o700,parents=True,exist_ok=True)
    pin = dict(inputs=sha(tasks),examples=sha(examples),requests=sha(list(wires.values())),
               service=read_reference()[1],limits={"Admission":32}, invalid="report missing")
    cls=m["Dispatch"]
    cls.__init__.__globals__.update(RUN=out,PRIVATE=private)
    with m["PROBE"].runner_lock(out/"runner.lock"):
        m["PROBE"].freeze(private/"FROZEN.json",pin)
        replies=cls(pin).stage("Admission",wires)
        grades={(u,a):n for u,a,n in read(root/"single_writer_exposure_v1/private/SETTLED.json")["grades"]}
        refs=read(base/"rpeval_reserved_development_v1/EVALUATION_ONLY.json")
        counts=defaultdict(Counter)
        paired=Counter()
        for u in tasks:
            decisions=[]
            for a in GUIDE:
                r=replies[u,a]
                try:
                    d=parse_object(r["answer"])["decision"] if r["status"]=="OK" else None
                except (TypeError,KeyError,ValueError):
                    d=None
                decisions.append(d)
                label=historical.LABELS[refs[u]["intent_type"]]
                cell=counts[a+"/"+label]
                cell["assigned"]+=1
                if d in ("KEEP","EMPTY"):
                    cell["valid"]+=1
                    cell["opened"]+=int(d=="KEEP")
                    cell["match"]+=grades[u,d]
            paired[str(decisions[0])+"/"+str(decisions[1])]+=1
        result=dict(arms=dict(counts),ordinary_then_action=dict(paired), eligible_examples={k:len(v) for k,v in options.items()})
        m["PROBE"].freeze(private/"SETTLED.json",result)
        print(json.dumps(result,indent=2))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("base",type=Path)
    p.add_argument("packet",type=Path)
    a=p.parse_args()
    run(a.base.resolve(),a.packet.resolve())
