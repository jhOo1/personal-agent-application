"""Score task fulfillment on the same 60 previously delivered letters."""
from collections import Counter, defaultdict
from copy import deepcopy
import json
from pathlib import Path
import random
import re
from runpy import run_path

from qamc.common import sha
from qamc.pilot_scoring import COMPLETENESS_JUDGE
from qamc.transport_helpers import read_reference

HERE = Path(__file__).resolve().parent
RUNS = HERE.parents[2] / "runs" / HERE.parent.name


def read(path):
    return json.loads(path.read_bytes())


def prepare():
    source = RUNS / "correspondence_name_withdrawal_v1"
    assert read(source / "private/SETTLED.json")["statuses"] == {"OK": 60}
    frames = {}
    for manifest in (RUNS / "benchpres_repeat_matched_v1").glob("wave-*/JUDGE_MANIFEST.json"):
        for item in read(manifest)["units"]:
            unit = item["unit"]
            if unit["stage"] != "BenchComplete":
                continue
            wire = deepcopy(item["request"])
            user = json.loads(wire["messages"][1]["content"])
            assert set(user) == {"response", "task"} and wire["messages"][0]["content"] == COMPLETENESS_JUDGE
            user["response"] = ""
            wire["messages"][1]["content"] = json.dumps(user, ensure_ascii=False)
            uid = unit["root_id"]
            assert frames.setdefault(uid, wire) == wire
    jobs = {}
    for epoch, stage in enumerate(("Writer", "RepeatOne", "RepeatTwo")):
        for path in (source / stage / "visible").glob("*/record.json"):
            rec = read(path)
            uid = rec["unit"]["root_id"].rsplit("@", 1)[0]
            answer = read(path.with_name("response.json"))["answer"]
            assert rec["status"] == "OK" and answer.strip()
            wire = deepcopy(frames[uid])
            payload = json.loads(wire["messages"][1]["content"])
            payload["response"] = answer
            wire["messages"][1]["content"] = json.dumps(payload, ensure_ascii=False)
            key = (f"{uid}@{epoch}", rec["unit"]["method"])
            assert key not in jobs
            jobs[key] = wire
    keys = sorted(jobs)
    assert len(keys) == 60 and len({k[0] for k in keys}) == 30
    random.Random(27113).shuffle(keys)
    return {k: jobs[k] for k in keys}


def run():
    jobs = prepare()
    dest = RUNS / HERE.name
    priv = dest / "private"
    priv.mkdir(parents=True, exist_ok=True, mode=0o700)
    api = run_path(str(HERE.parent / "scoped_constructive_planning_v1/study.py"))
    dispatch = api["Dispatch"]
    dispatch.__init__.__globals__.update(RUN=dest, PRIVATE=priv)
    pin = dict(service=read_reference()[1], allocation=sha([(k, sha(v)) for k,v in jobs.items()]), limits={"Judge": 60})
    probe = api["PROBE"]
    with probe.runner_lock(dest / "runner.lock"):
        probe.freeze(priv / "FROZEN.json", pin)
        if (priv / "SETTLED.json").exists():
            return
        engine = dispatch(pin)
        replies = engine.stage("Judge", jobs, score=False)
        groups = defaultdict(lambda: defaultdict(dict))
        statuses = Counter()
        for (key, arm), rec in replies.items():
            uid, epoch = key.rsplit("@", 1)
            m = re.search(r"Rating:\s*\[\[([1-5])\]\]\s*$", rec.get("answer") or "")
            groups[uid][int(epoch)][arm] = int(m[1]) if rec["status"] == "OK" and m else None
            statuses[rec["status"] if rec["status"] != "OK" or m else "INVALID"] += 1
        rows = [[draws[i] for i in range(3)] for draws in groups.values()]
        assert len(rows) == 10 and all(set(p) == {"FULL","CUT"} for r in rows for p in r)
        result = dict(profile_rows=sorted(rows, key=lambda r: json.dumps(r,sort_keys=True)),
                      statuses=statuses, dispatch=engine.stats, physical=len(engine.ledger),
                      usage_missing=sum(not x.get("usage") for x in engine.ledger),
                      reported_tokens=sum((x.get("usage") or {}).get("total_tokens",0) for x in engine.ledger))
        probe.freeze(priv / "SETTLED.json", result)


if __name__ == "__main__":
    run()
