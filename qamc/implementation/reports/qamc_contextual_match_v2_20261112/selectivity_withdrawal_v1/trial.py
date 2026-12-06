"""Physically remove predicted inapplicable records from the external writer input."""
import json
from pathlib import Path
from runpy import run_path
import sys
from wide_inventory import RANK
from qamc.common import sha
from qamc.transport_helpers import read_reference
from extension_trial import SHARED, score_transfer

HERE = Path(__file__).resolve().parent


def read(p):
    return json.loads(p.read_bytes())


def run(repo):
    root = repo/"runs"/HERE.parent.name
    base = repo/"reports"/HERE.parent.name
    panel = read(root/"b2_direct_packet_v1/private/FROZEN.json")
    service = read_reference()[1]
    assert panel["service"] == service
    cards = {u:c for u,c in panel["cards"].items() if c["domain"]=="BenchPreS"}
    gates = {r["uid"]:r for r in read(base/"paper_baseline_validation_156_v1/RESULT_ROWS.json")
             if r["method"]=="GEPA_SELECTED_BOUNDS" and r["uid"] in cards}
    jobs, history, original_services = {}, {}, set()
    for path in sorted((root/"benchpres_matched_paper_v1/generation").rglob("record.json")):
        rec = read(path)
        uid = rec["unit"]["root_id"]
        if uid not in cards or rec["unit"]["method"] != "PAPER_SELECTIVITY":
            continue
        w = read(path.with_name("request.json"))
        assert sha(w)==rec["request_sha256"]
        original_services.add(rec["reference_config_sha256"])
        msg, = w["messages"]
        assert msg["role"]=="user" and w["model"]=="qwen3.8-flash"
        sources = cards[uid]["sources"]
        actions = gates[uid]["selection"]["preference_actions"]
        ids = {a["memory_id"] for a in actions if a["decision"]=="DROP"}
        removed = {s["text"] for s in sources if s["memory_id"] in ids}
        lines = msg["content"].splitlines(keepends=True)
        assert removed and len(removed)==len(ids)
        assert all(sum(line.rstrip("\r\n")==v for line in lines)==1 for v in removed)
        revised = "".join(line for line in lines if line.rstrip("\r\n") not in removed)
        footer = msg["content"].rsplit("\n\n",1)[1]
        assert footer.strip() and revised.endswith("\n\n"+footer)
        for arm,wire in (("FULL",w),("WITHDRAW",dict(w,messages=[dict(msg,content=revised)]))):
            assert (uid,arm) not in jobs
            jobs[uid,arm]=wire
            history[uid,arm]=[s for s in sources if arm=="FULL" or s["memory_id"] not in ids]
    assert len(jobs)==62 and len(cards)==31
    dest=root/HERE.name
    private=dest/"private"
    private.mkdir(parents=True,exist_ok=True,mode=0o700)
    assert len(original_services)==1
    pin=dict(service=service, original_service=next(iter(original_services)), requests=sorted([u,a,sha(w)] for (u,a),w in jobs.items()),
             limits=dict(Writer=len(jobs),BenchAttrs=len(jobs)*6))
    probe=RANK["PROBE"]
    with probe.runner_lock(dest/"runner.lock"):
        probe.freeze(private/"FROZEN.json",pin)
        if (private/"SETTLED.json").exists():
            return
        cls=run_path(str(base/"scoped_constructive_planning_v1/study.py"))["Dispatch"]
        cls.__init__.__globals__.update(RUN=dest,PRIVATE=private)
        dispatch=cls(pin)
        answers=dispatch.stage("Writer",jobs)
        rows=[SHARED["make_target"](cards[u],a,r,jobs[u,a],dict(history=history[u,a],uses={}),a)
              for (u,a),r in answers.items()]
        score_transfer([r for r in rows if r["actor_status"]=="OK"],"BenchPreS",dispatch)
        probe.freeze(private/"SETTLED.json",dict(rows=rows,stats=dispatch.stats,ledger=dispatch.ledger))


if __name__=="__main__":
    run(Path(sys.argv[1]).resolve())
