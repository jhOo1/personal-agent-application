"""Audit all frozen logical Actor slots, including withheld and unknown deliveries."""
import argparse
from collections import Counter, defaultdict
import fcntl
import json
from pathlib import Path

from hashlib import sha256


def get_plan(run):
    return json.loads((run / "private" / "FREEZE.json").read_bytes())


def request_sha(value):
    raw = json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return sha256(raw.encode()).hexdigest()


def inventory(plan, run):
    observed = {}
    for f in run.glob("A*/visible/*/record.json"):
        receipt = json.loads(f.read_bytes())
        unit = receipt["unit"]
        draw = int(unit["stage"][1])
        wire = plan["cases"][unit["root_id"]]["repeats"][draw][unit["method"]]
        model = "qwen3.8-flash" if unit["stage"].endswith("Flash") else "qwen3.8-max"
        digest = request_sha(dict(wire,model=model))
        assert receipt["request_sha256"] == digest
        assert receipt["reference_config_sha256"] == plan["service_reference_sha256"]
        key = (unit["root_id"],draw,unit["method"],model)
        assert key not in observed
        observed[key] = (receipt, f)
    rows, answers = [], []
    for uid, case in plan["cases"].items():
        for draw, paths in enumerate(case["repeats"]):
            for path, wire in paths.items():
                for model in ("qwen3.8-flash","qwen3.8-max"):
                    rec, f = observed.get((uid,draw,path,model),({}, None))
                    used = (rec.get("usage") or {}).get("total_tokens")
                    rows.append(dict(uid=uid,draw=draw,path=path,model=model,benchmark=case["benchmark"],
                                     request_sha256=request_sha(dict(wire,model=model)),
                                     status=rec.get("status","UNISSUED"),error=rec.get("error"),
                                     usage=used,reported_retry=rec.get("automatic_retries",0)))
                    answer = None
                    if rec.get("status") == "OK":
                        answer = json.loads(f.with_name("response.json").read_bytes())["answer"]
                        assert answer.strip()
                    answers.append(dict(uid=uid,draw=draw,path=path,model=model,answer=answer,
                                        status=rec.get("status","UNISSUED"),
                                        request_sha256=rows[-1]["request_sha256"],
                                        origin="LOCAL_RECEIPT" if f else "NO_DISPATCH"))
    assert len(rows) == 52
    assert len(observed) == sum(r["status"] != "UNISSUED" for r in rows)
    by = defaultdict(Counter)
    for r in rows:
        by[r["benchmark"]][r["status"]] += 1
    return dict(rows=rows,states=Counter(r["status"] for r in rows),by_benchmark=by,
                errors=Counter(r["error"] for r in rows if r["error"]),
                observed_started=len(observed),tokens=sum(r["usage"] or 0 for r in rows),
                unknown_usage=sum(r["usage"] is None and r["status"] != "UNISSUED" for r in rows),
                retries=sum(r["reported_retry"] for r in rows)), answers


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("run",type=Path)
    cli.add_argument("--seal-actors",action="store_true")
    args = cli.parse_args()
    plan = get_plan(args.run)
    if args.seal_actors:
        with (args.run/"runner.lock").open("a") as lock:
            fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
            summary, answers = inventory(plan,args.run)
            assert not summary["states"].get("PENDING_DELIVERY_UNKNOWN")
            with (args.run/"private"/"ACTORS.json").open("x") as handle:
                json.dump(answers,handle,ensure_ascii=False,indent=2)
    else:
        summary, _ = inventory(plan,args.run)
    print(json.dumps(summary,ensure_ascii=False,sort_keys=True,indent=2))
