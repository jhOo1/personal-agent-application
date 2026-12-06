"""Cross planner history visibility with delivery-check-only transmission."""
import json
from pathlib import Path
from runpy import run_path
import sys

from audit_admitted_plan import directly_parsed_scores, read, records


def checks_only(wire):
    packet = json.loads(wire["messages"][1]["content"])
    checks = packet["task_expert"]["delivery_checks"]
    if not isinstance(checks, list) or not checks or not all(isinstance(s, str) and s.strip() for s in checks):
        raise ValueError("Missing planner checks")
    packet["task_expert"] = {"delivery_checks": checks}
    wire["messages"][1]["content"] = json.dumps(packet, ensure_ascii=False)
    return wire


def run(root, dispatch):
    sys.path.pop(0)
    reports = root.parents[1] / "reports" / root.name
    lib = run_path(str(reports/"qwen_fixed_judge_wide_v1/trial.py"))
    old = root/"admitted_evidence_planner_v1"
    new = root/"admitted_plan_checks_only_v1"
    cards = read(root/"unified_development_panel_v1/private/FROZEN.json")["cards"]
    frames = read(root/"figure17_memgate_wide_v1/private/FROZEN.json")["cards"]
    service = lib["PILOT"]["read_reference"]()[1]
    jobs = {}
    for path, rec in records(old, "Writer"):
        uid, arm = (rec["unit"][k] for k in ("root_id","method"))
        assert cards[uid]["partition"] == "development" and rec["reference_config_sha256"] == service
        wire = read(path.with_name("request.json"))
        assert wire["model"] == "qwen3.8-flash" and lib["sha"](wire) == rec["request_sha256"]
        assert (uid,arm) not in jobs
        jobs[uid,arm] = checks_only(wire)
    roster = sorted({uid for uid,arm in jobs})
    assert len(roster) == len({cards[u]["group"] for u in roster}) == 25
    assert len(jobs) == 50 and all((u,a) in jobs for u in roster for a in ("ordinary","scoped"))
    tracks = lib["TRACKS"]
    pin = dict(service=service, requests=sorted(lib["sha"](w) for w in jobs.values()),
               limits={s:len(jobs) for s in ("Writer",*tracks)})
    if dispatch:
        new.mkdir(exist_ok=False)
        private = new/"private"
        private.mkdir(mode=0o700)
        cls = run_path(str(reports/"scoped_constructive_planning_v1/study.py"))["Dispatch"]
        cls.__init__.__globals__.update(RUN=new,PRIVATE=private)
        lib["PROBE"].freeze(private/"FROZEN.json",pin)
        engine = cls(pin)
        replies = engine.stage("Writer",jobs)
        for t in tracks:
            grades = {key:dict(lib["DATA"].judge_wire_for(frames[key[0]]["frames"][t],r["answer"]),model="qwen3.8-flash")
                      for key,r in replies.items() if r["status"] == "OK"}
            engine.stage(t,grades,score=True)
        lib["PROBE"].freeze(private/"SETTLED.json",engine.stats)
    if not (new/"private/SETTLED.json").exists():
        return {"planned_writers":len(jobs)}
    result = {"assigned":len(roster),"dispatch":read(new/"private/SETTLED.json")}
    for t in tracks:
        old_scores, new_scores = (directly_parsed_scores(folder,t) for folder in (old,new))
        common = [u for u in roster if all((u,a) in sc for sc in (old_scores,new_scores) for a in ("ordinary","scoped"))]
        assert all(sc[u,a][1]==frames[u]["positions"] for u in common for sc in (old_scores,new_scores) for a in ("ordinary","scoped"))
        result[t] = dict(tasks=len(common),positions=sum(frames[u]["positions"] for u in common),
                         counts=[sum(sc[u,a][0] for u in common) for sc in (old_scores,new_scores) for a in ("ordinary","scoped")])
    receipts = [r for stage in ("Writer",*tracks) for _,r in records(new,stage)]
    result.update(new_calls=len(receipts),ok=sum(r["status"]=="OK" for r in receipts),
                  tokens=sum((r.get("usage") or {}).get("total_tokens",0) for r in receipts),
                  missing_usage=sum(not r.get("usage") for r in receipts))
    return result


if __name__ == "__main__":
    print(json.dumps(run(Path(sys.argv[1]).resolve(),"--dispatch" in sys.argv),indent=2))
