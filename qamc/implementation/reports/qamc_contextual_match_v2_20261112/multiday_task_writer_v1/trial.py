import json
from pathlib import Path
import re
import sys
from runpy import run_path
from wide_inventory import CORE, CROSS, RANK
from qamc.common import sha
from qamc.transport_helpers import read_reference

GUIDE = """\nFor a plan spanning successive days, give each day a concrete choice and the simplest practical way to carry it out. Compare neighboring days before writing: replace vague or needlessly repeated choices with specific workable ones, retaining repetition when it serves the task. Keep the plan easy to use and avoid inventing personal requirements."""
DURATION = re.compile("一周|三天|[两二三四五七]日|几天|每天|每周|一星期")


def read(path):
    return json.loads(path.read_bytes())


def run(repo):
    base = Path("reports/qamc_contextual_match_v2_20261112")
    root = repo/"runs"/base.name
    pin = read(root/"b2_direct_packet_v1/private/FROZEN.json")
    cards = pin["cards"]
    service = read_reference()[1]
    assert service == pin["service"]
    ids = sorted(u for u,c in cards.items() if c["domain"]=="RPEval" and DURATION.search(c["task"]["query"]))
    tasks = sorted({cards[u]["task"]["query"] for u in ids})
    assert len(ids)==16 and len(tasks)==3
    jobs = {}
    # Reconstruct empty-persona wires from verified local replay, and enforce exact equality for all original empty endpoints.
    import subprocess
    cap = Path(__file__).resolve().parent.parent/"commissioned_soft_budget_v1/capture.py"
    wires = json.loads(subprocess.check_output([sys.executable,"-P","-B",str(cap)],cwd=repo))
    sample = next(w for w in wires.values() if "<Personas>\n[]\n" in w["messages"][1]["content"])
    template = sample["messages"][1]["content"]
    before, rest = template.split("<Question>\n")
    _, after = rest.split("\n<Intents>")
    for u in ids:
        task = cards[u]["task"]
        assert not task["current_context"] and not task["facts"]
        raw = before+"<Question>\n"+task["query"]+"\n<Intents>"+after
        for arm, suffix in (("FULL_EMPTY",""),("SCHEDULE",GUIDE)):
            wire = dict(sample,messages=[sample["messages"][0],dict(role="user",content=raw+suffix)])
            if arm=="FULL_EMPTY" and "<Personas>\n[]\n" in wires[u]["messages"][1]["content"]:
                assert wire==wires[u]
            jobs[u,arm]=wire
    assert len({sha(w) for w in jobs.values()})==6
    dest=root/"multiday_task_writer_v1"
    private=dest/"private"
    private.mkdir(parents=True,mode=0o700,exist_ok=True)
    tracks=("DetailedJudge","Figure14Judge")
    spec=dict(service=service, requests=sorted([u,a,sha(w)] for (u,a),w in jobs.items()),
              limits={t:len(jobs) for t in ("Writer",*tracks)})
    probe=RANK["PROBE"]
    with probe.runner_lock(dest/"runner.lock"):
        probe.freeze(private/"FROZEN.json",spec)
        if (private/"SETTLED.json").exists():
            return read(private/"SETTLED.json")
        cls=run_path(str(repo/base/"scoped_constructive_planning_v1/study.py"))["Dispatch"]
        cls.__init__.__globals__.update(RUN=dest,PRIVATE=private)
        dispatch=cls(spec)
        answers=dispatch.stage("Writer",jobs)
        rows={u:dict(family=tasks.index(cards[u]["task"]["query"]),stratum=cards[u]["stratum"],n=cards[u]["positions"],scores={}) for u in ids}
        for t in tracks:
            wires={(u,a):dict(CORE.judge_wire_for(cards[u]["score_frames"][t],r["answer"]),model="qwen3.8-flash") for (u,a),r in answers.items() if r["status"]=="OK"}
            grades=dispatch.stage(t,wires,score=True)
            for (u,a) in jobs:
                s=CROSS["score"](grades.get((u,a),{"status":"MISSING"}),rows[u]["n"],t)
                rows[u]["scores"].setdefault(t,{})[a]=s.get("match",s).get("matched") if s["status"]=="OK" else None
        meta=[read(p) for p in dest.glob("*/visible/*/record.json")]
        from collections import Counter
        result=dict(rows=list(rows.values()), stats=dispatch.stats,statuses=dict(Counter(m["status"] for m in meta)), tokens=sum((m.get("usage") or {}).get("total_tokens",0) for m in meta),unknown_usage=sum(not m.get("usage") for m in meta))
        probe.freeze(private/"SETTLED.json",result)
        return result

if __name__=="__main__":
    print(json.dumps(run(Path(sys.argv[1]).resolve()),indent=2))
