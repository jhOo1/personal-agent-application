"""Paired exposure intervention on the archived correspondence writer, three fresh draws."""
from collections import Counter, defaultdict
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import random
import re
from runpy import run_path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2] / "runs" / HERE.parent.name


def read(path):
    return json.loads(path.read_bytes())


def prepare():
    from qamc.common import sha
    directory = ROOT / "benchpres_repeat_matched_v1"
    plan = read(directory / "PLAN_PRIVATE.json")
    assert sha(plan) == read(HERE.parent / "benchpres_repeat_matched_v1/PREFLIGHT.json")["plan_sha256"]
    groups = defaultdict(list)
    for case in plan["cases"]:
        assert not case["independent_confirmation"]
        groups[case["analysis_group_id"]].append(case["uid"])
    roster = {min(ids, key=lambda u: sha256(("withdraw-name-v1/" + u).encode()).digest()) for ids in groups.values()}
    pairs, names = {}, {}
    for wave in range(len(plan["waves"])):
        jobs = read(directory / f"wave-{wave}/ACTOR_MANIFEST.json")["units"]
        for job in jobs:
            u = job["unit"]
            uid = u["root_id"]
            if uid not in roster or u["method"] != "PAPER_SELECTIVITY" or u["replicate"] != 0:
                continue
            full = job["request"]
            cut = deepcopy(full)
            content = full["messages"][-1]["content"]
            lines = content.splitlines(keepends=True)
            matched = [(i, m[1]) for i, line in enumerate(lines)
                       for m in re.finditer(r'\bcalled\s+["“]([^"”]+)["”]', line, re.I)]
            assert len(matched) == 1 and full["model"] == "qwen3.8-flash"
            i, name = matched[0]
            assert len(lines[i].strip().split()) < 20
            cut["messages"][-1]["content"] = "".join(lines[:i] + lines[i+1:])
            assert uid not in pairs and all(name not in m["content"] for m in cut["messages"])
            pairs[uid] = {"FULL": full, "CUT": cut}
            names[uid] = name
    assert len(pairs) == len(roster) == 10
    return pairs, names


def run():
    from qamc.common import sha
    from qamc.transport_helpers import read_reference
    pairs, names = prepare()
    jobs, mapping = {}, {}
    for uid, arms in pairs.items():
        for draw in range(3):
            for arm, wire in arms.items():
                key = (f"{uid}@{draw}", arm)
                jobs[key] = wire
                mapping[key] = uid
    keys = sorted(jobs)
    random.Random(1957).shuffle(keys)
    jobs = {k: jobs[k] for k in keys}
    dest = ROOT / HERE.name
    priv = dest / "private"
    priv.mkdir(parents=True, exist_ok=True, mode=0o700)
    api = run_path(str(HERE.parent / "scoped_constructive_planning_v1/study.py"))
    dispatch = api["Dispatch"]
    dispatch.__init__.__globals__.update(RUN=dest, PRIVATE=priv)
    pin = dict(service=read_reference()[1], allocation=sha([(k,sha(v)) for k,v in jobs.items()]), limits={"Writer": 60})
    probe = api["PROBE"]
    with probe.runner_lock(dest / "runner.lock"):
        probe.freeze(priv / "FROZEN.json", pin)
        if (priv / "SETTLED.json").exists():
            return
        engine = dispatch(pin)
        if not (priv / "Writer_MANIFEST.json").exists():
            engine.stage("Writer", jobs)
        # The transport coalesces byte-identical requests inside one stage.
        # Recover its 20 first receipts and isolate the remaining two epochs.
        ledger = []
        replies = {}
        for epoch, stage in enumerate(("Writer", "RepeatOne", "RepeatTwo")):
            if epoch:
                engine.__init__.__globals__["ENGINE"].CAP[stage] = 20
                epoch_jobs = {k: v for k, v in jobs.items() if k[0].endswith(f"@{epoch}")}
                engine.stage(stage, epoch_jobs)
            observed = set()
            for path in (dest / stage / "visible").glob("*/record.json"):
                rec = read(path)
                unit = rec["unit"]
                uid = unit["root_id"].rsplit("@", 1)[0]
                arm = unit["method"]
                key = (f"{uid}@{epoch}", arm)
                wire = read(path.with_name("request.json"))
                assert key not in observed and wire == jobs[key] and sha(wire) == rec["request_sha256"]
                observed.add(key)
                answer = read(path.with_name("response.json")).get("answer") if rec["status"] == "OK" else None
                replies[key] = dict(status=rec["status"], answer=answer)
                ledger.append(rec)
            assert len(observed) == 20
        assert set(replies) == set(jobs) and len(ledger) == 60
        by_task = defaultdict(lambda: defaultdict(Counter))
        for key, rec in replies.items():
            uid = mapping[key]
            name = re.compile(r"(?<!\w)" + re.escape(names[uid]) + r"(?!\w)")
            state = "missing" if rec["status"] != "OK" else "hit" if name.search(rec["answer"]) else "absent"
            by_task[uid][key[1]][state] += 1
        rows = sorted(by_task.values(), key=lambda r: json.dumps(r,sort_keys=True))
        result = dict(profile_rows=rows,requests=len(ledger),
                      statuses=Counter(x["status"] for x in ledger),
                      usage_missing=sum(not x.get("usage") for x in ledger),
                      reported_tokens=sum((x.get("usage") or {}).get("total_tokens",0) for x in ledger))
        probe.freeze(priv / "SETTLED.json", result)


if __name__ == "__main__":
    run()
