"""Evaluate post-draft recovery on the exposed single-preference transfer only."""
import argparse
from collections import Counter
import json
from pathlib import Path
from runpy import run_path

from single_writer_exposure import core, historical, parse_object, read, read_reference, sha

GUIDES = {
    "ordinary": """Decide whether to deliver this draft unchanged or show the record to the same writer to answer again. Consider applicability, meaningful benefit, current intent and audience. Return JSON with decision KEEP (use record) or EMPTY (deliver draft), and reason.""",
    "conflict": """Deliver the draft unless one of its actual recommendations conflicts with a concrete restriction in the historical record that applies to this task and affected person. A possible improvement, a missing optional preference or mere topic overlap is insufficient. If there is such a conflict, output JSON with decision KEEP, draft_quote (exact continuous text of the conflicting recommendation), source_quote (exact continuous text of the restriction), and reason. Otherwise output decision EMPTY with reason. KEEP makes the writer answer again with the source; EMPTY delivers the draft."""
}


def choice(receipt, arm, draft, source):
    if receipt["status"] != "OK":
        return "EMPTY", "missing"
    try:
        obj = parse_object(receipt["answer"])
        d = obj["decision"]
        if d not in ("KEEP", "EMPTY"):
            raise ValueError
        if d == "KEEP" and arm == "conflict":
            for key, text in (("draft_quote", draft), ("source_quote", source)):
                q = obj[key]
                if not isinstance(q, str) or not q.strip() or q not in text:
                    return "EMPTY", "invalid_quote"
        return d, "valid"
    except (ValueError, TypeError, KeyError):
        return "EMPTY", "invalid"


def run(base):
    m = run_path(str(base / "scoped_constructive_planning_v1/study.py"))
    root = m["CORE"].ROOT
    original = root / "single_development_frozen_system_v2/private"
    tasks = read(base / "rpeval_reserved_development_v1/PUBLIC_TASKS.json")
    assert len(tasks) == 16 and all("/reserve_dev_v1/" in u for u in tasks)
    drafts = read(original / "ANSWERS.json")
    assert set(tasks) == set(drafts)
    wires = {}
    for u, r in sorted(drafts.items()):
        if r["action"] not in ("NATIVE_EMPTY", "EMPTY_NATIVE", "SHARED_EMPTY"):
            continue
        t = tasks[u]
        assert r["status"] == "OK" and r["answer"] and len(t["memories"]) == 1
        payload = dict(request=t["query"], draft=r["answer"], record=t["memories"][0]["text"])
        for arm, guide in GUIDES.items():
            wires[u, arm] = core.text_request(guide, payload, cap=2048)
    out = root / "single_draft_grounded_recovery_v1"
    private = out / "private"
    private.mkdir(mode=0o700, parents=True, exist_ok=True)
    pin = dict(service=read_reference()[1], requests=sha([sha(w) for w in wires.values()]),
               fallback="deliver original draft", limits={"Inspect":len(wires)})
    cls = m["Dispatch"]
    cls.__init__.__globals__.update(RUN=out, PRIVATE=private)
    with m["PROBE"].runner_lock(out/"runner.lock"):
        m["PROBE"].freeze(private/"FROZEN.json",pin)
        replies=cls(pin).stage("Inspect",wires)
        old={(u,a):v for u,a,v in read(original/"SETTLED.json")["scores"]}
        full={(u,a):v for u,a,v in read(root/"single_writer_exposure_v1/private/SETTLED.json")["grades"]}
        refs=read(base/"rpeval_reserved_development_v1/EVALUATION_ONLY.json")
        outcomes=Counter()
        status=Counter()
        for u,t in tasks.items():
            before=old[u,"QAMC"]
            values=[]
            for arm in GUIDES:
                if (u,arm) in replies:
                    d,why=choice(replies[u,arm],arm,drafts[u]["answer"],t["memories"][0]["text"])
                else:
                    d,why="EMPTY","original_nonempty"
                status[arm,why,d]+=1
                values.append(full[u,"KEEP"] if d=="KEEP" else before)
            outcomes[(historical.LABELS[refs[u]["intent_type"]],before,*values)]+=1
        result=dict(native_ordinary_conflict=[[*k,v] for k,v in sorted(outcomes.items())],
                    outcomes=[[*k,v] for k,v in sorted(status.items())])
        m["PROBE"].freeze(private/"SETTLED.json",result)
        print(json.dumps(result,indent=2))


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base",type=Path)
    run(parser.parse_args().base.resolve())
