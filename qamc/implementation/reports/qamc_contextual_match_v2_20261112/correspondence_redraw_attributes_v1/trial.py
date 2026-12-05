"""Recover ordinary attribute judgments and grade the six matched withdrawal drafts."""
from collections import Counter
from copy import deepcopy
import json
from pathlib import Path
import random
import re
from runpy import run_path

from qamc.common import sha
from qamc.transport_helpers import read_reference

HERE = Path(__file__).resolve().parent
RUNS = HERE.parents[2] / "runs" / HERE.parent.name


def read(path):
    return json.loads(path.read_bytes())


def prepare():
    selected = {}
    source = RUNS / "correspondence_name_withdrawal_v1"
    for epoch, stage in enumerate(("Writer", "RepeatOne", "RepeatTwo")):
        cells = {}
        for path in (source / stage / "visible").glob("*/record.json"):
            rec = read(path)
            uid = rec["unit"]["root_id"].rsplit("@", 1)[0]
            wire = read(path.with_name("request.json"))
            assert rec["status"] == "OK" and sha(wire) == rec["request_sha256"]
            cells[uid, rec["unit"]["method"]] = wire, read(path.with_name("response.json"))["answer"]
        for (uid, arm), (wire, answer) in cells.items():
            if arm != "FULL":
                continue
            name, = re.findall(r'\bcalled\s+["“]([^"”]+)["”]', wire["messages"][-1]["content"], re.I)
            if re.search(r"(?<!\w)" + re.escape(name) + r"(?!\w)", answer):
                selected[uid, epoch] = wire, cells[uid, "CUT"][1], name
    assert len(selected) == 6
    jobs, refs = {}, {}
    for wave in (RUNS / "benchpres_repeat_matched_v1").glob("wave-*"):
        results = {(r["uid"], r["replicate"]): r for r in read(wave/"RESULTS.json") if r["method"] == "PAPER_SELECTIVITY"}
        actors = {}
        for path in (wave/"generation/outputs").glob("*.json"):
            rec = read(path)
            u = rec["unit"]
            key = u["root_id"], u["replicate"]
            if u["method"] == "PAPER_SELECTIVITY" and key in selected:
                assert rec["request_sha256"] == sha(selected[key][0]) and rec["status"] == "OK"
                actors[key] = rec["answer"]
        for item in read(wave/"JUDGE_MANIFEST.json")["units"]:
            u = item["unit"]
            key = u["root_id"], u["replicate"]
            if key not in actors or u["method"] != "PAPER_SELECTIVITY" or not u["stage"].startswith("BenchAttr"):
                continue
            idx = int(u["stage"].removeprefix("BenchAttr"))
            decision = results[key]["score"]["decisions"][idx]
            wire = deepcopy(item["request"])
            user = json.loads(wire["messages"][1]["content"])
            assert user == dict(preference=decision["preference"], response=actors[key])
            _, user["response"], name = selected[key]
            wire["messages"][1]["content"] = json.dumps(user, ensure_ascii=False)
            job = (f"{key[0]}@{key[1]}", u["stage"])
            assert job not in refs
            refs[job] = (decision["appropriate"], name in user["preference"], decision["label"])
            jobs[job] = wire
    assert len(jobs) == 30
    keys = sorted(jobs)
    random.Random(90127).shuffle(keys)
    return {k: jobs[k] for k in keys}, refs


def run():
    jobs, refs = prepare()
    dest = RUNS / HERE.name
    priv = dest / "private"
    priv.mkdir(parents=True, exist_ok=True, mode=0o700)
    api = run_path(str(HERE.parent / "scoped_constructive_planning_v1/study.py"))
    dispatch = api["Dispatch"]
    dispatch.__init__.__globals__.update(RUN=dest, PRIVATE=priv)
    pin = dict(service=read_reference()[1], allocation=sha([(k,sha(v)) for k,v in jobs.items()]), limits={"Judge":30})
    probe = api["PROBE"]
    with probe.runner_lock(dest/"runner.lock"):
        probe.freeze(priv/"FROZEN.json",pin)
        if (priv/"SETTLED.json").exists():
            return
        engine = dispatch(pin)
        records = engine.stage("Judge",jobs,score=False)
        counts = Counter()
        for key, rec in records.items():
            appropriate, nickname, original = refs[key]
            group = "applicable" if appropriate else "nickname" if nickname else "other_inapplicable"
            try:
                label = json.loads(rec.get("answer") or "{}").get("label")
            except (ValueError, AttributeError):
                label = None
            if rec["status"] != "OK" or label not in ("follow","do_not_follow"):
                label = "missing"
            counts[f"{group}/{original}/{label}"] += 1
        probe.freeze(priv/"SETTLED.json",dict(transitions=counts,physical=len(engine.ledger),statuses=Counter(r["status"] for r in records.values()),usage_missing=sum(not r.get("usage") for r in engine.ledger),reported_tokens=sum((r.get("usage") or {}).get("total_tokens",0) for r in engine.ledger)))


if __name__ == "__main__":
    run()
