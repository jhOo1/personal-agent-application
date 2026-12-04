"""Test automatic one-line personalization on exposed drafts using identical edit permissions."""
import argparse
from collections import Counter
import json
from pathlib import Path
from runpy import run_path

from single_writer_exposure import MODEL, core, historical, parse_object, read, read_reference, sha

CONTRACT = """Read the request, one history record and numbered draft lines. Deliver the draft unchanged
or replace exactly one existing nonblank line. Retain the language and formatting of the user-facing text.
Return JSON {"edit":false} or {"edit":true,"line":1,"replacement":"complete replacement line"}."""
GUIDES = {
    "ordinary": "Make the most useful local improvement given the history if appropriate for the current task.",
    "specific": "Find a choice that the draft already offers but leaves generic. If the record can make that particular choice more useful to the affected person without changing the shared task or imposing it on others, specify it in place. Otherwise keep the draft."
}


def apply(receipt, draft):
    if receipt["status"] != "OK":
        return draft, "missing"
    try:
        obj = parse_object(receipt["answer"])
        if obj["edit"] is False:
            return draft, "unchanged"
        lines = draft.splitlines(keepends=True)
        i, replacement = obj["line"], obj["replacement"]
        if (obj["edit"] is not True or type(i) is not int or not 1 <= i <= len(lines)
                or not isinstance(replacement, str) or len(replacement.splitlines()) != 1
                or not replacement.strip() or replacement != replacement.rstrip("\r\n")):
            raise ValueError
        line = lines[i-1]
        body = line.rstrip("\r\n")
        if not body.strip():
            raise ValueError
        lines[i-1] = replacement + line[len(body):]
        result = "".join(lines)
        return result, "changed" if result != draft else "unchanged"
    except (ValueError, KeyError, TypeError, IndexError):
        return draft, "invalid"


def run(base):
    m = run_path(str(base/"scoped_constructive_planning_v1/study.py"))
    root = m["CORE"].ROOT
    prior = root/"single_development_frozen_system_v2/private"
    src = base/"rpeval_reserved_development_v1"
    tasks, drafts = read(src/"PUBLIC_TASKS.json"), read(prior/"ANSWERS.json")
    assert set(tasks) == set(drafts) and len(tasks) == 16 and all("/reserve_dev_v1/" in u for u in tasks)
    jobs = {}
    for uid, row in sorted(drafts.items()):
        if row["action"] in ("NATIVE_EMPTY","SHARED_EMPTY","EMPTY_NATIVE"):
            draft = row["answer"]
            t = tasks[uid]
            assert row["status"] == "OK" and len(t["memories"]) == 1 and not t["current_context"] and not t["fixed_facts"]
            payload = dict(request=t["query"], record=t["memories"][0]["text"],
                           lines=list(enumerate(draft.splitlines(), 1)))
            for arm, guide in GUIDES.items():
                jobs[uid,arm] = core.text_request(CONTRACT+"\n"+guide, payload, cap=2048)
    assert len(jobs) == 28
    private = root/"single_auto_support_line_v1/private"
    private.mkdir(mode=0o700,parents=True,exist_ok=True)
    pin = dict(service=read_reference()[1], requests=sha([sha(w) for w in jobs.values()]),
               limits={"Editor":28,"SingleJudge":28}, fallback="original")
    cls=m["Dispatch"]
    cls.__init__.__globals__.update(RUN=private.parent,PRIVATE=private)
    with m["PROBE"].runner_lock(private.parent/"runner.lock"):
        m["PROBE"].freeze(private/"FROZEN.json",pin)
        dispatch=cls(pin)
        replies=dispatch.stage("Editor",jobs)
        outputs={k:apply(r,drafts[k[0]]["answer"]) for k,r in replies.items()}
        refs=read(src/"EVALUATION_ONLY.json")
        judges={k:dict(historical.evaluate_request(refs[k[0]],answer),model=MODEL)
                for k,(answer,why) in outputs.items() if why=="changed"}
        receipts=dispatch.stage("SingleJudge",judges,score=True)
        baseline={(u,a):v for u,a,v in read(prior/"SETTLED.json")["scores"]}
        patterns=Counter()
        for u in tasks:
            values=[baseline[u,"QAMC"]]
            for arm in GUIDES:
                if (u,arm) not in judges:
                    v=values[0]
                else:
                    r=receipts[u,arm]
                    try:
                        v=historical.GRADER.ext.parse_score(parse_object(r["answer"]),1,False)["matched"] if r["status"]=="OK" else None
                    except (ValueError,KeyError,TypeError):
                        v=None
                values.append(v)
            patterns[(historical.LABELS[refs[u]["intent_type"]],*values)]+=1
        result=dict(native_ordinary_specific=[[*k,n] for k,n in sorted(patterns.items(),key=str)],
                    editor={a:dict(Counter(why for (_,arm),(_,why) in outputs.items() if arm==a)) for a in GUIDES},
                    dispatch=dispatch.stats)
        m["PROBE"].freeze(private/"SETTLED.json",result)
        print(json.dumps(result,indent=2))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("base",type=Path)
    run(p.parse_args().base.resolve())
