"""Score two fixed answers under the other development history."""
import json
from pathlib import Path
from runpy import run_path
import sys
from wide_inventory import CORE, CROSS, RANK
from qamc.common import sha
from qamc.transport_helpers import read_reference

def read(path):
    return json.loads(path.read_bytes())

def run(repo):
    name = "sleep_history_crossover_v1"
    base = Path("reports/qamc_contextual_match_v2_20261112")
    root = repo / "runs" / base.name
    pin = read(root/"b2_direct_packet_v1/private/FROZEN.json")
    service = read_reference()[1]
    assert service == pin["service"]
    ids = ["rpeval/formal_multi_v1/implicit/" + x for x in ("024", "082")]
    cards = pin["cards"]
    assert cards[ids[0]]["task"] == cards[ids[1]]["task"]
    answers = {}
    for path in (root/"qamc_p_fixed_writer_history_v1/Writer/visible").glob("*/record.json"):
        rec = read(path)
        u = rec["unit"]["root_id"]
        if u in ids and rec["unit"]["method"] == "KEEP":
            assert u not in answers and rec["status"] == "OK"
            answers[u] = read(path.with_name("response.json"))["answer"]
    assert len(set(answers.values())) == 2
    jobs = {}
    report = {}
    grades = root/"qamc_p_fixed_writer_qwen_grading_v1"
    own = read(grades/"private/SETTLED.json")["grades"]
    for track in ("DetailedJudge", "Figure14Judge"):
        jobs[track] = {}
        report[track] = {}
        for i, u in enumerate(ids):
            def wire(answer):
                return dict(CORE.judge_wire_for(cards[u]["score_frames"][track], answer), model="qwen3.8-flash")
            previous = [p for p in grades.glob(track+"*/visible/*/record.json")
                        if (read(p)["unit"]["root_id"], read(p)["unit"]["method"]) == (u, "KEEP")]
            p, = previous
            assert read(p.with_name("request.json")) == wire(answers[u])
            previous_grade = own[track][u]["KEEP"]
            assert previous_grade["status"] == "OK"
            report[track][u[-3:]] = {"positions": cards[u]["positions"], "own": previous_grade.get("match",previous_grade)["matched"]}
            jobs[track][u,"CROSS"] = wire(answers[ids[1-i]])
    dest = root/name
    private = dest/"private"
    private.mkdir(mode=0o700,parents=True,exist_ok=True)
    spec = dict(service=service, limits={t:2 for t in jobs},
                hashes={t:[sha(w) for w in v.values()] for t,v in jobs.items()})
    probe = RANK["PROBE"]
    with probe.runner_lock(dest/"runner.lock"):
        probe.freeze(private/"FROZEN.json",spec)
        if (private/"SETTLED.json").exists():
            return read(private/"SETTLED.json")
        cls = run_path(str(repo/base/"scoped_constructive_planning_v1/study.py"))["Dispatch"]
        cls.__init__.__globals__.update(RUN=dest,PRIVATE=private)
        dispatch = cls(spec)
        for track,wires in jobs.items():
            for (u,_),reply in dispatch.stage(track,wires,score=True).items():
                score = CROSS["score"](reply,cards[u]["positions"],track)
                report[track][u[-3:]].update(status=score["status"],cross=score.get("match",score).get("matched"))
        meta = [read(p) for p in dest.glob("*/visible/*/record.json")]
        out = dict(report=report,dispatch=dispatch.stats,physical=len(meta),
                   reported_tokens=sum((m.get("usage") or {}).get("total_tokens",0) for m in meta),
                   unknown_usage=sum(not m.get("usage") for m in meta))
        probe.freeze(private/"SETTLED.json",out)
        return out

if __name__=="__main__":
    print(json.dumps(run(Path(sys.argv[1]).resolve()), indent=2))
