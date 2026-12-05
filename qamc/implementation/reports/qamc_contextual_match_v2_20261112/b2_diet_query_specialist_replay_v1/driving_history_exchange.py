"""Cross the archived RP answers on one pair per eligible development task."""
from collections import defaultdict
from itertools import combinations
import json
from pathlib import Path
from runpy import run_path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]/"runs"/HERE.parent.name
RUN = ROOT/"qamc_driving_history_exchange_v1"
TRACKS = ("DetailedJudge","Figure14Judge")
KOREAN = tuple("rpeval/formal_multi_v1/implicit/"+n for n in ("115","117"))


def read(path):
    return json.loads(path.read_bytes())


def main():
    sys.path[:] = [p for p in sys.path if Path(p).resolve()!=HERE]
    from wide_inventory import CORE, CROSS, RANK
    from qamc.common import sha
    from qamc.transport_helpers import read_reference
    pin=read(ROOT/"b2_direct_packet_v1/private/FROZEN.json")
    assert pin["service"]==read_reference()[1]
    cards={u:c for u,c in pin["cards"].items() if c["domain"]=="RPEval" and c["stratum"]=="contains_C"}
    families=defaultdict(list)
    for u,c in cards.items():
        families[sha(c["task"])].append(u)
    pairs=[]
    for key,us in sorted(families.items()):
        eligible=[pair for pair in combinations(sorted(us),2) if cards[pair[0]]["sources"]!=cards[pair[1]]["sources"]]
        if eligible:
            pairs.append(KOREAN if KOREAN in eligible else min(eligible,key=lambda p:sha(list(p))))
    assert len(pairs)==17 and KOREAN in pairs
    roster={u for pair in pairs for u in pair}
    rp=run_path(str(HERE.parent/"b2_rpe_author_aggregate_v1/replay.py"))["original_rows"](roster)
    anchor=read(ROOT/"admission_rp_reference_v1/private/FROZEN.json")
    assert anchor["service"]==pin["service"]
    answers={(u,"RP"):rp[u]["answer"] for u in roster}
    local_dir=ROOT/"qamc_rank_local_support_v1"
    for p in (local_dir/"Writer/visible").glob("*/record.json"):
        record=read(p)
        uid,arm=record["unit"]["root_id"],record["unit"]["method"]
        if uid in KOREAN and arm=="LOCAL":
            assert record["status"]=="OK" and record["reference_config_sha256"]==pin["service"]
            answers[uid,arm]=read(p.with_name("response.json"))["answer"]
    jobs={t:{} for t in TRACKS}
    home={}
    for a,b in pairs:
        assert cards[a]["task"]==cards[b]["task"] and cards[a]["group"]==cards[b]["group"]
        for recipient,donor in ((a,b),(b,a)):
            for method in (("RP","LOCAL") if (a,b)==KOREAN else ("RP",)):
                for t in TRACKS:
                    def wire(text):
                        return dict(CORE.judge_wire_for(cards[recipient]["score_frames"][t],text),model="qwen3.8-flash")
                    home_wire=wire(answers[recipient,method])
                    if method=="RP":
                        assert home_wire==anchor["jobs"][recipient][t]
                    home[t,recipient,method]=sha(home_wire)
                    jobs[t][recipient,method]=wire(answers[donor,method])
    private=RUN/"private"
    private.mkdir(parents=True,mode=0o700,exist_ok=True)
    study=dict(service=pin["service"],study="DRIVING_HISTORY_EXCHANGE_V1",pairs=pairs,
               limits={t:len(js) for t,js in jobs.items()},
               requests={t:sha(sorted([u,m,sha(w)] for (u,m),w in js.items())) for t,js in jobs.items()})
    probe=RANK["PROBE"]
    with probe.runner_lock(RUN/"runner.lock"):
        probe.freeze(private/"FROZEN.json",study)
        if (private/"SETTLED.json").exists():
            return
        cls=run_path(str(HERE.parent/"scoped_constructive_planning_v1/study.py"))["Dispatch"]
        cls.__init__.__globals__.update(RUN=RUN,PRIVATE=private)
        dispatch=cls(study)
        cells={}
        for t,js in jobs.items():
            known={}
            needed={sha(w) for w in js.values()}
            # Consider only the originating development RP and local-support grades.
            for folder in (local_dir,ROOT/"admission_rp_reference_v1"):
                for p in (folder/t/"visible").glob("*/record.json"):
                    rec=read(p)
                    if rec["request_sha256"] in needed and rec["reference_config_sha256"]==pin["service"] and rec["status"]=="OK":
                        known.setdefault(rec["request_sha256"],dict(status="OK",answer=read(p.with_name("response.json"))["answer"]))
            missing={k:w for k,w in js.items() if sha(w) not in known}
            replies=dispatch.stage(t,missing,score=False)
            cells[t]={}
            for (u,m),w in js.items():
                response=known.get(sha(w)) or replies[u,m]
                grade=CROSS["score"](response,cards[u]["positions"],t)
                cells[t].setdefault(u,{})[m]=grade
        probe.freeze(private/"SETTLED.json",dict(grades=cells,usage=dispatch.ledger))


if __name__=="__main__":
    main()
