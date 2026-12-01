"""Use the identical two frozen grading frames on an already generated external baseline."""
import argparse
from collections import Counter
import json
from pathlib import Path
from runpy import run_path

from wide_development import ARMS, PRIVATE as WIDE_PRIVATE, READ, ROOT, RUN as WIDE, ext, sha
from wide_summary import metrics, paired_source_robustness, rpe_cells

HERE = Path(__file__).resolve().parent
RUN = ROOT / HERE.name
PRIVATE = RUN / "private"
JUDGE = run_path(str(HERE.parent / "qwen_fixed_judge_crossover_v1/trial.py"))
RP = "RPR_PAPER_FULL"
TRACKS = JUDGE["TRACKS"]


def prepare():
    wide = READ(WIDE_PRIVATE / "FROZEN.json")
    admitted = READ(ROOT / "ipe_admitted_generalist_v1/private/FROZEN.json")
    old = READ(ROOT / "rpe_external_coverage_v1/private/PLAN.json")["cards"]
    if admitted["parent"] != sha(wide):
        raise ValueError("Wrong admission version")
    cards = {u:c for u,c in wide["cards"].items() if c["partition"]=="development" and c["domain"]=="RPEval"}
    if set(cards) != set(admitted["selected"]) or len(cards)!=151:
        raise ValueError("Unexpected development inventory")
    jobs = {}
    for row in READ(HERE.parent/"rpeval_formal_multi_coverage_v1/RESULT_ROWS.json"):
        uid=row["uid"]
        if uid not in cards or row["method"]!=RP:
            continue
        card, archive = cards[uid], old[uid]
        previous=archive["arms"][RP]
        if (uid in jobs or row["actor_status"]!="OK" or sha(row["actor_request"])!=row["actor_request_sha256"]
                or sha(row["answer"])!=previous["answer_sha256"] or card["positions"]!=archive["positions"]
                or card["group"]!=archive["group"]):
            raise ValueError("Archived RP generator or comparison roster changed")
        jobs[uid]={}
        for track in TRACKS:
            original=JUDGE["DATA"].judge_wire_for(card["score_frames"][track],row["answer"])
            if track=="Figure14Judge" and original!=previous["wire"]:
                raise ValueError("Figure 14 differs from the historical RP comparison")
            jobs[uid][track]={**original,"model":"qwen3.8-flash"}
    if jobs.keys()!=cards.keys():
        raise ValueError("Missing historical RP answers")
    return {"parent":sha(wide), "service":wide["service"], "jobs":jobs,
            "limits":{track:len(jobs) for track in TRACKS},
            "files":{f:sha((HERE/f).read_bytes()) for f in ("run.sh","PROTOCOL.md","compare_rp.py")}}


def run(pin):
    cls = run_path(str(HERE.parent/"scoped_constructive_planning_v1/study.py"))["Dispatch"]
    cls.__init__.__globals__.update(RUN=RUN,PRIVATE=PRIVATE)
    runner=cls(pin)
    cards=READ(WIDE_PRIVATE/"FROZEN.json")["cards"]
    tracks={}
    for track in TRACKS:
        path=PRIVATE/(track+"_CELLS.json")
        if not path.is_file():
            jobs={(u,RP):v[track] for u,v in pin["jobs"].items()}
            receipts=runner.stage(track,jobs,score=True)
            cells={u:JUDGE["CROSS"]["score"](v,cards[u]["positions"],track) for (u,_),v in receipts.items()}
            ext.PROBE.freeze(path,{"cells":cells,"dispatch":runner.stats[track]})
        tracks[track]=READ(path)
        if tracks[track]["cells"].keys()!=pin["jobs"].keys():
            raise ValueError("Incomplete score ledger")
    ext.PROBE.freeze(PRIVATE/"SETTLED.json",tracks)


def readout(pin):
    plan=READ(WIDE_PRIVATE/"FROZEN.json")
    route=READ(ROOT/"ipe_admitted_generalist_v1/private/FROZEN.json")["selected"]
    cells_by_track=READ(PRIVATE/"SETTLED.json")
    cards=[plan["cards"][u] for u in route]
    caps={c["uid"]:c["positions"] for c in cards}
    rows={}
    for w,ids in plan["waves"].items():
        if w.startswith("development"):
            rows.update({(x["uid"],x["method"]):x for x in READ(WIDE/w/"private/SETTLED.json")["rows"] if x["uid"] in route})
    results={}
    for track in TRACKS:
        cells=rpe_cells(cards,rows,track)
        for u,baseline in route.items():
            arm=baseline if rows[u,ARMS[0]]["visible_ids"] else "NATIVE"
            cells[u,"GUARDED"]=cells[u,arm]
            raw=cells_by_track[track]["cells"][u]
            grade=metrics.RPE_METRICS["score"]({"positions":caps[u],"arms":{RP:{"scores":{track:raw}}}},RP,track)
            cells[u,RP]=None if grade is None else dict(primary=grade["matched"],positions=caps[u],
                                                        full_match=int(grade["exact"]),**grade["metrics"])
        for subset in ("all",*(sorted({c["stratum"] for c in cards}))):
            scope=[c for c in cards if subset=="all" or c["stratum"]==subset]
            pair=metrics.compare(scope,cells,caps,"GUARDED",RP)
            results[track+"/"+subset]={"pair":pair,"source":paired_source_robustness(scope,cells,"GUARDED",RP),
                                        "common":metrics.common(scope,cells,("GUARDED",RP,*metrics.RPE_BASES))}
    records=[READ(f) for track in TRACKS for f in (RUN/track/"visible").glob("*/record.json")]
    usage=[(r.get("usage") or {}).get("total_tokens") for r in records]
    return {"results":results,"dispatch":{t:x["dispatch"] for t,x in cells_by_track.items()},
            "physical":dict(Counter(x["status"] for x in records)),"reported_tokens":sum(v for v in usage if v is not None),
            "unknown_usage":usage.count(None)}


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("action",choices=("freeze","run","read"))
    action=ap.parse_args().action
    pin=prepare()
    PRIVATE.mkdir(mode=0o700,parents=True,exist_ok=True)
    with ext.PROBE.runner_lock(RUN/"runner.lock"):
        if action=="freeze":
            ext.PROBE.freeze(PRIVATE/"FROZEN.json",pin)
        elif pin!=READ(PRIVATE/"FROZEN.json") or pin["service"]!=ext.PROBE.read_reference()[1]:
            raise ValueError("Wrong grading inputs or service")
        elif action=="read":
            print(json.dumps(readout(pin),indent=2))
            return
        elif not (PRIVATE/"SETTLED.json").exists():
            run(pin)
    print(json.dumps({"tasks":len(pin["jobs"]),"pin":sha(pin)}))


if __name__=="__main__":
    main()
