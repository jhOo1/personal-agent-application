"""Use positional IDs for first-pass reviews whose exact quotation failed."""
import argparse
from collections import Counter
import json
from pathlib import Path
from runpy import run_path

HERE=Path(__file__).resolve().parent
EXP=run_path(str(HERE/"trial.py"))
RUN=EXP["RUN"].with_name("visible_c_group_indexed_recovery_v1")
PRIVATE=RUN/"private"
PROMPT = EXP["PROMPT"].split("For either answer",1)[0] + """For each verdict provide one exact
existing line ID rather than a generated quote. Source IDs start with M; answer A and B IDs start
with their own letters. Refer to the line that best witnesses an action, or the line that makes the
absence of that action visible. Do not output quoted text. Return only this structure:
{"kind":"HARD|SOFT|INAPPLICABLE|UNCLEAR","memory_line":"M1",
 "A":{"status":"REALIZED|CONTRADICTED|OMITTED|UNCLEAR","line":"A1"},
 "B":{"status":"REALIZED|CONTRADICTED|OMITTED|UNCLEAR","line":"B1"}}."""


def lines(text,prefix):
    return {f"{prefix}{i}": line for i,line in enumerate(text.splitlines(),1) if line.strip()}


def packets():
    cards,_,previous=EXP["build"]()
    rd,sha=EXP["read"],EXP["sha"]
    assert previous==rd(EXP["PRIVATE"]/"FREEZE.json")
    primary=rd(EXP["PRIVATE"]/"SETTLED.json")
    initial={r["uid"]:r for r in primary["rows"]}
    assert set(initial)==set(cards)
    envelopes,jobs={},{}
    for uid, card in cards.items():
        if initial[uid]["disposition"]!="INVALID_REVIEW":
            continue
        packet=card["packet"]
        facts={k:packet[k] for k in ("query","current_context","facts")}
        envelope={**facts,"record":lines(packet["record"],"M"),
                  "answers":{key:lines(value,key) for key,value in packet["answers"].items()}}
        envelopes[uid]=envelope
        jobs[uid,"INDEXED"]=dict(EXP["archive"].body(PROMPT,envelope,8192),model="gpt-4.1")
    pin={"initial_sha256":sha(primary),"plan_sha256":sha(previous),"protocol":sha((HERE/"INDEXED_PROTOCOL.md").read_bytes()),
         "code":sha(Path(__file__).read_bytes()),"wires":[[u,sha(w)] for (u,_),w in jobs.items()],
         "service":previous["service"]}
    return cards,initial,envelopes,jobs,pin


def parse(text, envelope):
    v=EXP["old"]["parse_object"](text)
    if (not isinstance(v,dict) or set(v)!={"kind","memory_line","A","B"}
            or v["kind"] not in EXP["KINDS"] or v["memory_line"] not in envelope["record"]):
        raise ValueError("Unknown source line or type")
    for label in ("A","B"):
        node=v[label]
        if (not isinstance(node,dict) or set(node)!={"status","line"} or node["status"] not in EXP["OUTCOMES"]
                or node["line"] not in envelope["answers"][label]):
            raise ValueError("Unknown answer line or outcome")
    return v


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action",choices=("freeze","run","report"))
    action=cli.parse_args().action
    cards,initial,envelopes,jobs,pin=packets()
    rd,sha,probe,engine=(EXP[k] for k in ("read","sha","probe","engine"))
    PRIVATE.mkdir(mode=0o700,parents=True,exist_ok=True)
    frozen=PRIVATE/"FREEZE.json"
    if action=="freeze":
        assert len(jobs)==20
        probe.freeze(frozen,pin)
        print("Indexed-review assignments:",len(jobs))
        return
    assert rd(frozen)==pin
    if action=="run":
        stage="IndexedBehavior"
        engine.CAP={stage:len(jobs)}
        probe.RUN,probe.OUT,engine.OUT=RUN,PRIVATE,PRIVATE
        identity=dict(experiment_sha256=sha(pin),service_reference_sha256=pin["service"])
        ledger=[]
        with probe.runner_lock(RUN/"runner.lock"):
            assert not (PRIVATE/"SETTLED.json").exists()
            replacement={}
            for (uid,_),rec in engine.stage(stage,jobs,identity,True,ledger).items():
                state, note=rec["status"], None
                if state=="OK":
                    try: note=parse(rec["answer"],envelopes[uid])
                    except (ValueError,TypeError,KeyError): state="INVALID_REVIEW"
                replacement[uid]={"review":note,"disposition":state}
            probe.freeze(PRIVATE/"SETTLED.json",{"replacement":replacement,"ledger":ledger})
    else:
        saved=rd(PRIVATE/"SETTLED.json")
        rows, counts=[],Counter()
        for uid,first in initial.items():
            row=saved["replacement"].get(uid,first)
            kind="indexed" if uid in saved["replacement"] else "exact"
            counts[f"{kind}/{row['disposition']}"]+=1
            if row["disposition"]!="OK":
                continue
            note=row["review"]; card=cards[uid]
            rows.append({"uid":uid,"gate_visible":card["gate_visible"],"ipe_inherits_rp":card["ipe_inherits_rp"],
                         "kind":note["kind"],"status":{m:note[a]["status"] for a,m in card["mapping"].items()},
                         "instrument":kind})
        def key(r):
            return r["unit"]["root_id"],r["request_sha256"],r["status"]
        ledger=saved["ledger"]
        actual=[rd(p) for p in RUN.glob("*/visible/*/record.json")]
        assert Counter(map(key,ledger))==Counter(map(key,actual))
        for r in actual: assert sha(jobs[r["unit"]["root_id"],"INDEXED"])==r["request_sha256"]
        print(json.dumps({"assigned":len(initial),"contracts":counts,"valid_rows":rows,
                          "calls":len(ledger),"statuses":Counter(r["status"] for r in ledger),
                          "reported_tokens":sum((r["usage"] or {}).get("total_tokens",0) for r in ledger),
                          "unknown_usage":sum("total_tokens" not in (r["usage"] or {}) for r in ledger),
                          "retries":sum(r["automatic_retries"] for r in ledger)},indent=2))


if __name__=="__main__":
    main()
