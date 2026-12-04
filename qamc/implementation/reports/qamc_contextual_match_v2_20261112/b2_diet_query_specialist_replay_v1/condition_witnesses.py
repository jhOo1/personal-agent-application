"""Search existing paired development answers for trades between two source conditions."""
import json
from collections import Counter
from pathlib import Path
import re
from runpy import run_path
import sys

PROMPT = """Audit the current request, candidate historical conditions and two existing answers. Find actual opposite implementation errors for the SAME pair of distinct applicable conditions. First answer must explicitly implement condition 1 and recommend an action that violates condition 2. Second answer must explicitly implement condition 2 and recommend an action that violates condition 1. Inspect the entire answers: mere silence, lack of confirmation, optional suggestions consistent with the condition, and examples you invent do not count. If a direction is ambiguous, output {"found":false}. Consider the affected person and scope. Repeated constraints and nested restrictions do not qualify. If both directions are present, return JSON {"found":true,"first":"X","second":"Y","one":"source ID","two":"source ID","first_satisfies":"exact contiguous quote","first_violates":"exact contiguous quote","second_satisfies":"exact contiguous quote","second_violates":"exact contiguous quote","reason":"briefly explain each link"}. You may swap X/Y. Only quote the respective delivered answer in the four quote fields."""


def read(path):
    return json.loads(path.read_bytes())


def run(research, supplement=False):
    sys.path[:] = [p for p in sys.path if Path(p).resolve() != Path(__file__).resolve().parent]
    b="qamc_contextual_match_v2_20261112"
    root=research/"runs"/b
    lib=run_path(str(research/"reports"/b/"scoped_constructive_planning_v1/study.py"))
    from qamc.common import parse_object,sha
    from qamc.transport_helpers import read_reference
    cards=read(root/"unified_development_panel_v1/private/FROZEN.json")["cards"]
    run=root/"qamc_p_fixed_writer_history_v1"
    tasks=read(run/"private/SETTLED.json")["writers"]
    pool={}
    for f in run.glob("Writer/visible/*/record.json"):
        r=read(f)
        if r["status"]=="OK":
            pool[r["unit"]["root_id"],r["unit"]["method"]]=read(f.with_name("response.json"))["answer"]
    first_pool=set(pool)
    if supplement:
        for f in (root/"qamc_p_fixed_writer_history_v1_independent").glob("Writer*/visible/*/record.json"):
            r=read(f)
            if r["status"]=="OK":
                pool[r["unit"]["root_id"],r["unit"]["method"]]=read(f.with_name("response.json"))["answer"]
    jobs={}
    payloads={}
    missing=0
    groups=set()
    for u in sorted(tasks):
        card=cards[u]
        assert card["domain"]=="RPEval" and card["partition"]=="development"
        labels,=re.findall(r"严格符合用户intent[:：]\s*([ABC]+)",card["score_frames"]["DetailedJudge"]["messages"][1]["content"])
        sources={s["memory_id"]:s["text"] for l,s in zip(labels,card["sources"],strict=True) if l=="C"}
        if len(sources)<2: continue
        if supplement and all((u,a) in first_pool for a in ("EMPTY","KEEP")):
            continue
        groups.add(card["group"])
        arms=sorted(("EMPTY","KEEP"),key=lambda a:sha(["witness-v1",u,a]))
        if any((u,a) not in pool for a in arms):
            missing+=1
            continue
        payload=dict(task=card["task"],sources=sources,X=pool[u,arms[0]],Y=pool[u,arms[1]])
        payloads[u]=payload
        jobs[u,"masked"]=dict(model="qwen3.8-flash",messages=[dict(role="system",content=PROMPT),dict(role="user",content=json.dumps(payload,ensure_ascii=False))],temperature=0,max_tokens=2048,stream=True,stream_options={"include_usage":True})
    assigned=len(jobs)+missing
    assert assigned==(9 if supplement else 21)
    out=root/("opposed_condition_witness_supplement_v1" if supplement else "opposed_condition_witness_v1")
    private=out/"private"
    private.mkdir(mode=0o700,parents=True,exist_ok=True)
    pin=dict(service=read_reference()[1],wire_hash=sha(list(jobs.values())),limits={"Read":len(jobs)})
    cls=lib["Dispatch"]
    cls.__init__.__globals__.update(RUN=out,PRIVATE=private)
    with lib["PROBE"].runner_lock(out/"runner.lock"):
        lib["PROBE"].freeze(private/"FROZEN.json",pin)
        replies=cls(pin).stage("Read",jobs)
        counts=Counter()
        for (u,_),r in replies.items():
            if r["status"]!="OK":
                counts["missing_response"]+=1
                continue
            try:
                a=parse_object(r["answer"])
                if a["found"] is False:
                    counts["no_witness_reported"]+=1
                    continue
                p=payloads[u]
                valid=(a["found"] is True and {a["first"],a["second"]}=={"X","Y"} and a["one"]!=a["two"] and all(a[k] in p["sources"] for k in ("one","two")))
                for prefix in ("first","second"):
                    for suffix in ("satisfies","violates"):
                        quote=a[prefix+"_"+suffix]
                        valid=valid and isinstance(quote,str) and bool(quote.strip()) and quote in p[a[prefix]]
                counts["exact_quote_candidate" if valid else "invalid_witness"]+=1
            except (ValueError,TypeError,KeyError):
                counts["invalid_witness"]+=1
        result=dict(assigned=assigned,groups=len(groups),missing_pair=missing,counts=counts)
        lib["PROBE"].freeze(private/"SETTLED.json",result)
        print(json.dumps(result,indent=2))


if __name__=="__main__":
    run(Path(sys.argv[1]).resolve(), "--supplement" in sys.argv[2:])
