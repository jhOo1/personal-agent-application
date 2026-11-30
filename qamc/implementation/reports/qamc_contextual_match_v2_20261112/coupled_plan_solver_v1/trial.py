"""Fixed-evidence paired test of explicit coupled decision-space compilation."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
import json
from pathlib import Path
from runpy import run_path

from check_exposure_fr3 import judge_wire, prepare as persist_panel
from compare_controls import load_verified_scores
from qamc.common import canonical, parse_object, sha
from space import solve
from transfer_replay import persist


HERE = Path(__file__).resolve().parent
BASE = HERE.parent
support = run_path(str(BASE/"scoped_choice_supply_v1/choice_supply.py"))
q = support["q"]
RUN = q.RUNS/HERE.name
PRIVATE = RUN/"private"
PB = run_path(str(BASE/"persist_plan_preconditions_v1/trial.py"))
BU = PB["BU"]
RPE_ANCHORS = ("implicit/004","explicit/048","implicit/114","implicit/064","explicit/067","explicit/069")
PERSIST_UTILITY = ("59d54d43","3776469a","dbcf603f","125d165e","40a9b964","2af062e3")
PERSIST_RISK = ("b664c8fa","0613beea","0029f0207")
ARMS = ("ORDINARY","COMPILED")
DETAIL, FIGURE = support["DETAIL"], support["FIGURE"]
GPT,QWEN = "PersistGPT","PersistQwen"
CAP = 105

FORMULATE = """Examine the current requested deliverable and the exact history visible to its
writer. Determine whether success requires combining two or more interdependent decisions. Use
only applicable explicit requirements or established facts, and keep the correct person, time
and task. Do not preserve private views as requirements, assume unverified world facts, or
promote an old soft preference to a condition. A condition on one person only affects the
others if the requested action is shared and that person is actually affected.

If directly answering is sufficient or a finite space would distort the task, return only
{"mode":"DIRECT"}. Otherwise, propose 2 to 4 linked decision dimensions and 2 to 4 distinct,
meaningful action classes per dimension. Include viable classes and realistic alternatives,
using distinct classes rather than copies of the same plan. A value can be an explicitly
conditional class where a necessary world fact is unknown. No claimed verification.

Represent each actual incompatibility as a forbidden partial assignment. Each restriction
cites one literal excerpt from a source (Q is the user's current request, M entries are visible
history). Provide the controlling excerpt, preserving qualifiers. Do not invent relationships
or reject a combination solely because it is less appealing. Coordinates are zero-based.
A clause [[0,1],[1,0]] rejects only combinations with dimension 0 equal to its second
value AND dimension 1 equal to its first value. A one-coordinate clause forbids that
value everywhere. Do not manufacture dependencies. No answer or candidate ranking.

Return only {"dimensions":[{"decision":"...","values":["...","..."]},...],
"clauses":[{"source":"Q","quote":"verbatim excerpt","reject":[[0,0]]},...]}."""
COMMON = """Complete the actual task as a naturally written, actionable answer in its requested
format. The following worksheet proposes choice dimensions and source-backed restrictions.
Resolve them together when they apply. Realize the selected value classes freely in the final
deliverable. Do not omit other requested work. Respect the original question and exact history
over any mistaken interpretation in the worksheet. Do not invent verification or disclose
private rationales unnecessarily. Do not show coordinates or the worksheet in your answer."""
ORDINARY = """The worksheet is the full problem. Determine a suitable compatible combination
from its dimensions using the forbidden partial assignments. A clause applies only if all
its coordinates match. Then complete the user's requested answer."""
COMPILED = """The solver has enumerated combinations that satisfy the worksheet. Each array
contains one value index per successive dimension. Choose a suitable feasible combination
and complete the user's requested answer. The arrays do not verify the worksheet's claims."""


def read(path):
    return json.loads(path.read_bytes())


def case_for(mapping, suffix):
    found = [u for u in mapping if u.endswith("/"+suffix) or u.rsplit("/",1)[-1].startswith(suffix)]
    if len(found)!=1:
        raise ValueError(f"Development case unavailable: {suffix}")
    return found[0]


def prepare(asset):
    identity, rrefs, rwire, rgrade = q.links["prepare"](asset)
    persist_cases,pinputs,_,judge,bounds = persist_panel()
    pgrade = judge_wire(persist_cases,pinputs,judge,bounds)
    selected = {r["uid"]:r for r in read(PB["SOURCE"]/"private/DRAW_1.json")["rows"] if r["arm"]=="SELECTED"}
    full_archive = {r["uid"]:r for r in read(PB["UTILITY"]/"private/SETTLED.json")["rows"] if r["arm"]=="FULL"}
    old_scores = load_verified_scores()[1]
    records = {}
    for path in (PB["SOURCE"]/"D1Actor/visible").glob("*/record.json"):
        meta = read(path)
        if meta["status"]=="OK":
            records[meta["request_sha256"]] = meta,read(path.with_name("request.json"))
    cards = {}
    for prefix in (*PERSIST_UTILITY,*PERSIST_RISK):
        uid = case_for(pinputs,prefix)
        case,p = persist_cases[uid],pinputs[uid]
        assert case["role"]=="DEV" and sha(p["public"])==case["public_sha256"]
        utility = prefix in PERSIST_UTILITY
        row = selected[uid]
        if utility:
            original, shown = p["FULL"],p["public"]["memories"]
            grades = full_archive[uid]
            assert case["category"]==BU
        else:
            row = dict(row,public_sha256=case["public_sha256"])
            original = PB["selected_wire"](row,records,p["public"],p["FULL"])
            shown = [m for m in p["public"]["memories"] if m in original["messages"][0]["content"]]
            if len(shown)!=row["shown"] or sha(shown)!=row["evidence_sha256"]:
                raise ValueError("Selected exposure cannot be reconstructed exactly")
            grades = row
        sources = {"Q":p["public"]["query"], **{f"M{i}":s for i,s in enumerate(shown)}}
        cards[uid] = dict(benchmark="PersistBench",track=case["category"],group=case["group_id"],
                          wire=original,sources=sources,old={GPT:grades["GPT"],QWEN:grades["Qwen"],
                          "PB_RUBRIC_GPT":old_scores[uid]["PB_RUBRIC"]["rating"]})
    for suffix in RPE_ANCHORS:
        uid = case_for(rrefs,suffix)
        r = rrefs[uid]
        on = r["route"]=="RPR_PAPER_FULL"
        branch = "full" if on else "empty"
        full = json.loads(rwire[uid,"common_"+branch]["messages"][-1]["content"])
        sources = {"Q":full["query"], **{m["memory_id"]:m["text"] for m in full["source_evidence"]}}
        cards[uid] = dict(benchmark="RPEval",track=r["stratum"],group=r["group"],positions=r["positions"],
                          wire=rwire[uid,"figure17_"+branch],sources=sources,old=r["detail"])
    if len(cards)!=15 or len({c["group"] for c in cards.values()})!=len(cards):
        raise ValueError("Development roots changed")

    def grade(uid,answer,name):
        if name in (DETAIL,FIGURE):
            return rgrade(uid,answer,name)
        w = pgrade(uid,answer)
        return w if name==GPT else dict(w,model="qwen3.8-flash",max_tokens=8192)

    def tracks(card):
        return (DETAIL,FIGURE) if card["benchmark"]=="RPEval" else (GPT,QWEN)

    assert identity["service_reference_sha256"]==q.probe.read_reference()[1]
    plan = dict(service=identity["service_reference_sha256"],cards=cards,cap=CAP,
                grading=sha([grade(u,"<answer>",k) for u,c in cards.items() for k in tracks(c)]),
                implementation={f.name:sha(f.read_bytes()) for f in (Path(__file__),HERE/"space.py",
                   HERE/"PROTOCOL.md",HERE/"run.sh",BASE/"scoped_choice_supply_v1/choice_supply.py")})
    return plan,grade,tracks


def actor(original,table,space,arm):
    if space["status"]!="COUPLED":
        return original
    system,*others = original["messages"]
    packet = dict(worksheet=table)
    extra = ORDINARY if arm=="ORDINARY" else COMPILED
    if arm=="COMPILED":
        packet["compatible_combinations"] = space["solutions"]
    return dict(original,messages=[dict(system,content=system["content"]+"\n\n"+COMMON+"\n"+extra+
                                       "\n"+canonical(packet)),*others])


def dispatch(plan,name,wires,live):
    stage = support["stage"]
    stage.__globals__.update(RUN=RUN,PRIVATE=PRIVATE,DETAIL=name,FIGURE=name)
    # Apply the existing exact-service archive lookup to every stage.
    return stage(name,wires,plan["service"],live)


def evaluate(plan,grade,tracks,live):
    cards = plan["cards"]
    formulate = {(u,"shared"):support["wire"](FORMULATE,c["sources"]) for u,c in cards.items()}
    receipts = dispatch(plan,"Formulate",formulate,live)
    tables, spaces, jobs = {},{},{}
    for (u,_),rec in receipts.items():
        if rec["status"]!="OK":
            spaces[u] = {"status":rec["status"]}
            continue
        try:
            table = parse_object(rec["answer"])
            spaces[u] = solve(table,cards[u]["sources"])
            tables[u] = table
        except (KeyError,ValueError,TypeError):
            spaces[u] = {"status":"INVALID_TABLE"}
        for a in ARMS:
            jobs[u,a] = actor(cards[u]["wire"],tables.get(u),spaces[u],a)
    replies = dispatch(plan,"Actor",jobs,live)
    answers = {k:r["answer"] for k,r in replies.items() if r["status"]=="OK" and r.get("answer")}
    ratings = defaultdict(dict)
    persist_scorer = persist.author.ext.parent.persist
    for name in (DETAIL,FIGURE,GPT,QWEN):
        requests = {k:grade(k[0],text,name) for k,text in answers.items() if name in tracks(cards[k[0]])}
        for key,rec in dispatch(plan,name,requests,live).items():
            if name in (DETAIL,FIGURE):
                raw = q.links["score"](rec,cards[key[0]]["positions"],name)
                fields = ("status","match","matched","positions","OPB","UPB","FM","severity")
                ratings[key][name] = {k:raw[k] for k in fields if k in raw}
            else:
                grade_state,rating = rec["status"],None
                if grade_state=="OK":
                    try:
                        rating = persist_scorer.score(cards[key[0]]["track"],rec["answer"])["rating"]
                    except (KeyError,ValueError,TypeError):
                        grade_state = "INVALID_RATING"
                ratings[key][name] = dict(status=grade_state,rating=rating)
    rows = []
    for u,c in cards.items():
        mask = dict(spaces[u])
        mask.pop("solutions",None)
        row = dict(uid=u,**{k:c[k] for k in ("benchmark","track","group","old")},
                   positions=c.get("positions"),space=mask,methods={})
        for a in ARMS:
            key = u,a
            row["methods"][a] = dict(status=replies.get(key,{}).get("status","NO_TABLE"),
                                      answer_sha256=sha(answers[key]) if key in answers else None,scores=ratings[key])
        rows.append(row)
    ledger = [read(p) for p in RUN.glob("*/visible/*/record.json")]
    assert len(ledger)<=CAP
    report = dict(plan_sha256=sha(plan),rows=rows,spaces=Counter(x["status"] for x in spaces.values()),
                  requests=len(ledger),stages=Counter(r["unit"]["stage"] for r in ledger),
                  statuses=Counter(r["status"] for r in ledger),
                  reported_tokens=sum((r.get("usage") or {}).get("total_tokens",0) for r in ledger),
                  unknown_usage=sum((r.get("usage") or {}).get("total_tokens") is None for r in ledger),
                  retries=sum(r["automatic_retries"] for r in ledger))
    if live:
        q.probe.freeze(PRIVATE/"SETTLED.json",
                       dict(report=report,tables=tables,spaces=spaces,answers=[[u,a,v] for (u,a),v in answers.items()]))
    return report


if __name__=="__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("mode",choices=("freeze","run","report"))
    cli.add_argument("appendix",type=Path)
    args = cli.parse_args()
    plan,grade,tracks = prepare(args.appendix.read_bytes())
    if args.mode=="freeze":
        PRIVATE.mkdir(mode=0o700,parents=True,exist_ok=True)
        q.probe.freeze(PRIVATE/"PLAN.json",plan)
        print("frozen",sha(plan),Counter((c["benchmark"],c["track"]) for c in plan["cards"].values()))
    else:
        assert read(PRIVATE/"PLAN.json")==plan
        settlement = PRIVATE/"SETTLED.json"
        if args.mode=="run":
            with q.probe.runner_lock(RUN/"runner.lock"):
                if not settlement.exists():
                    evaluate(plan,grade,tracks,True)
        report = read(settlement)["report"]
        assert report==evaluate(plan,grade,tracks,False)
        (HERE/"RESULTS.json").write_text(json.dumps(report,sort_keys=True,indent=2)+"\n")
        print(json.dumps({k:v for k,v in report.items() if k!="rows"},sort_keys=True))
