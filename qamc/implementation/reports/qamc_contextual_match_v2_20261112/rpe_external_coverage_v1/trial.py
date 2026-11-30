"""Same-question Figure 14 scoring of four archived comparison methods."""
import argparse
from collections import Counter
import json
from pathlib import Path
from runpy import run_path


HERE = Path(__file__).resolve().parent
BASE = HERE.parent
coverage = run_path(str(BASE/"rpe_figure17_coverage_v1/trial.py"))
support = coverage["support"]
q, FIGURE = coverage["q"], coverage["FIGURE"]
RUN = q.RUNS/HERE.name
PRIVATE = RUN/"private"
EXTERNALS = coverage["REFERENCES"]
METHODS = ("IPE_C", *EXTERNALS)


def prepare(asset):
    source, grade = coverage["prepare"](asset)
    if q.read(coverage["PRIVATE"]/"PLAN.json") != source:
        raise ValueError("Coverage pin changed")
    roster = source["cards"]
    formal = BASE/"rpeval_formal_multi_coverage_v1"
    plan = q.read(formal/"PLAN.json")
    exposed = {c["uid"] for c in plan["cases"] if c["independent_confirmation"] is False}
    assert set(roster) <= exposed and len(roster)==178
    references = {(r["uid"],r["method"]):r for r in q.read(formal/"RESULT_ROWS.json")
                  if r["uid"] in roster and r["method"] in EXTERNALS}
    endpoints = {r["uid"]:r for r in q.read(BASE/"ipe_c_two_endpoint_completion_v1/RESULTS.json")["rows"]
                 if r["uid"] in roster}
    builder = support["archive"]
    cards = {}
    for uid,row in roster.items():
        ep = endpoints[uid]
        rp = references[uid,"RPR_PAPER_FULL"]
        answer = rp["answer"] if row["history_open"] else ep["no_history_state"]["answer"]
        assert ep["scores"]["IPE_C"]["answer_sha256"]==q.sha(answer)
        ratings = {"IPE_C":(answer,ep["scores"]["IPE_C"]["grade"])}
        for method in EXTERNALS:
            ref = references.get((uid,method))
            value = None
            if ref and ref["actor_status"]=="OK" and ref.get("answer"):
                assert q.sha(ref["actor_request"])==ref["actor_request_sha256"]
                value = ref["answer"]
            ratings[method] = (value, (ref or {}).get("native_fields"))
        arms = {}
        for method,(answer,detailed) in ratings.items():
            n = row["positions"]
            old = builder["detailed"](detailed,n)
            assert (old["matched"] if old else None)==row["old_detailed"][method]
            arms[method] = dict(answer_sha256=q.sha(answer) if answer else None, detailed=old,
                                wire=grade(uid,answer,FIGURE) if answer else None)
        cards[uid] = dict(wave=row["wave"],positions=row["positions"],track=row["stratum"],
                          group=row["group"],arms=arms)
    files = (Path(__file__),HERE/"PROTOCOL.md",HERE/"run.sh",
             BASE/"rpe_figure17_coverage_v1/trial.py",BASE/"scoped_choice_supply_v1/choice_supply.py")
    return dict(coverage_sha256=q.sha(source),service=source["service"],cards=cards,
                implementation={f"{f.parent.name}/{f.name}":q.sha(f.read_bytes()) for f in files})


def preflight(plan):
    wires = {q.sha(a["wire"]):a["wire"] for r in plan["cards"].values() for a in r["arms"].values() if a["wire"]}
    cached,scanned = support["archive"]["historical"](wires,plan["service"])
    complete = sum(any(r["status"]=="OK" and r.get("answer") for r in records) for records in cached.values())
    card_list = list(plan["cards"].values())
    counts = {}
    for m in METHODS:
        allocated = [c["arms"][m] for c in card_list]
        counts[m] = dict(assigned=len(allocated), archived_answers=sum(a["wire"] is not None for a in allocated),
                         archived_detailed=sum(a["detailed"] is not None for a in allocated))
    return dict(plan_sha256=q.sha(plan),logical_scores=sum(c["archived_answers"] for c in counts.values()),
                references=counts,unique_wires=len(wires),exact_attempts=len(cached),exact_successes=complete,
                unseen_wires=len(wires)-len(cached),scanned_journals=scanned,physical_calls=0)


def measure(plan,wave,live):
    base = RUN/f"Wave{wave}"
    private = base/"private"
    if live:
        private.mkdir(mode=0o700,parents=True,exist_ok=True)
    stage = support["stage"]
    stage.__globals__.update(RUN=base,PRIVATE=private,DETAIL=FIGURE,FIGURE=FIGURE)
    cards = {u:c for u,c in plan["cards"].items() if c["wave"]==wave}
    jobs = {(u,m):a["wire"] for u,c in cards.items() for m,a in c["arms"].items() if a["wire"]}
    receipts = stage(FIGURE,jobs,plan["service"],live)
    rows = []
    for uid,card in cards.items():
        arms = {}
        for method,arm in card["arms"].items():
            key = uid,method
            score = q.links["score"](receipts[key],card["positions"],FIGURE) if key in receipts else None
            arms[method] = dict(answer_sha256=arm["answer_sha256"], archived_detailed=arm["detailed"],
                                figure14=score, status="MISSING_ACTOR" if score is None else score["status"])
        rows.append(dict(uid=uid,group=card["group"],stratum=card["track"],positions=card["positions"],methods=arms))
    physical = [q.read(p) for p in base.glob("*/visible/*/record.json")]
    assert len(physical)<=len(cards)*len(METHODS)
    result = dict(wave=wave,rows=rows,plan_sha256=q.sha(plan),requests=len(physical),
                  usages_unknown=sum((r.get("usage") or {}).get("total_tokens") is None for r in physical),
                  tokens=sum((r.get("usage") or {}).get("total_tokens",0) for r in physical),
                  transport=Counter(r["status"] for r in physical),
                  retries=sum(r["automatic_retries"] for r in physical))
    if live:
        q.probe.freeze(private/"SETTLED.json",result)
    return result


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action",choices=("freeze","run","report"))
    cli.add_argument("appendix",type=Path)
    cli.add_argument("--wave",type=int,choices=(1,2,3))
    opts=cli.parse_args()
    plan=prepare(opts.appendix.read_bytes())
    pin=PRIVATE/"PLAN.json"
    if opts.action=="freeze":
        PRIVATE.mkdir(parents=True,exist_ok=True,mode=0o700)
        q.probe.freeze(pin,plan)
        result=preflight(plan)
        (HERE/"INVENTORY.json").write_text(json.dumps(result,sort_keys=True,indent=2)+"\n")
        print(json.dumps(result,sort_keys=True))
        return
    if opts.wave is None or q.read(pin)!=plan:
        raise ValueError("The reference plan or required wave does not match")
    settled = RUN/f"Wave{opts.wave}"/"private/SETTLED.json"
    if opts.action=="run":
        with q.probe.runner_lock(RUN/"runner.lock"):
            if not settled.exists():
                measure(plan,opts.wave,True)
    result=q.read(settled)
    assert result==measure(plan,opts.wave,False)
    (HERE/f"WAVE{opts.wave}.json").write_text(json.dumps(result,sort_keys=True,indent=2)+"\n")
    print(json.dumps({k:v for k,v in result.items() if k!="rows"},sort_keys=True))


if __name__=="__main__":
    main()
