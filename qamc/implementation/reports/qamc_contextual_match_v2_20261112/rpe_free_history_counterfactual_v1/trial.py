"""Freeze a task-only free rewrite by removing a single input field's contents."""
from argparse import ArgumentParser
from collections import Counter
import json
from pathlib import Path
from runpy import run_path
import sys

from qamc.common import canonical, sha

HERE = Path(__file__).resolve().parent
PARENT = HERE.with_name("rpe_late_choice_v1")
sys.path.insert(0, str(PARENT))
old = run_path(str(PARENT / "trial.py"))
RUN = old["RUN"].with_name(HERE.name)
PRIVATE = RUN / "private"
SOURCE = old["PRIVATE"]
read, engine, probe = (old[k] for k in ("read", "engine", "probe"))
DETAIL, FIGURE = old["DETAIL"], old["FIGURE"]
ACTOR = "FreeTaskOnly"
CAP = {ACTOR: 15, DETAIL: 24, FIGURE: 24}


def prepare(asset):
    pin, cards, meta, _, grade = old["prepare"](asset)
    assert pin == read(SOURCE / "FROZEN.json")
    baseline = read(SOURCE / "SETTLED.json")
    proved = read(SOURCE / f'{old["FREE"]}_MANIFEST.json')["units"]
    receipts = {sha(u["request"]): u["request"] for u in proved}
    outcomes = read(SOURCE / "OUTCOMES.json")
    drafts = {u: text for u, arm, text in outcomes["answers"] if arm == "baseline"}
    actual = {(u, arm): text for u, arm, text in outcomes["answers"]}
    cases = {r["uid"]: r for r in baseline["rows"]}
    assert set(cases) == set(meta) == set(drafts)
    jobs, reused = {}, {}
    for uid, row in cases.items():
        if row["pool_status"] == "INVALID_OPTIONS":
            reused[uid] = drafts[uid]
            assert actual[uid, "memory_free"] == reused[uid]
        if row["pool_status"] != "OK":
            continue
        card = cards[uid]
        packet = dict(card, draft=drafts[uid], options={
            k: {f: v for f, v in option.items() if f != "begin"}
            for k, option in outcomes["options"][uid].items()
        })
        with_history = old["wire"](old["FREE_PROMPT"], packet)
        assert receipts[sha(with_history)] == with_history
        matched_answer = actual[uid, "memory_free"]
        assert row["methods"]["memory_free"]["answer_sha256"] == sha(matched_answer)
        jobs[uid, "task_free"] = old["wire"](old["FREE_PROMPT"], dict(packet, supporting_history=[]))
    assert len(jobs) == 24 and len({sha(w) for w in jobs.values()}) == 15 and len(reused) == 1
    freeze = dict(service=pin["service_reference_sha256"], roster=sha(cases), old_requests=sha(proved),
                  old_pin=sha(pin), new_requests=sha(list(jobs.values())), fallback=sha(reused), cap=CAP,
                  code=sha(Path(__file__).read_bytes()), protocol=sha((HERE / "PROTOCOL.md").read_bytes()))
    return freeze, cases, jobs, reused, grade


def execute(pin, cases, jobs, reused, grade):
    engine.RUN = probe.RUN = RUN
    engine.OUT = probe.OUT = PRIVATE
    engine.CAP = CAP
    stage = old["links"]["unique_stage"]
    stage.__globals__.update(RUN=RUN, PRIVATE=PRIVATE, CAPS=CAP)
    ledger, caches = [], {}
    identity = dict(experiment_sha256=sha(pin), service_reference_sha256=pin["service"])
    with probe.runner_lock(RUN / "runner.lock"):
        if (PRIVATE / "SETTLED.json").exists():
            return
        actor = stage(ACTOR, jobs, identity, ledger, caches)
        answers = {u: reused[u] for u in reused}
        for (u, _), receipt in actor.items():
            if receipt["status"] == "OK" and (text := receipt.get("answer")) and text.strip():
                answers[u] = text
        probe.freeze(PRIVATE / "ANSWERS.json", answers)
        grades = {}
        for track in (DETAIL, FIGURE):
            wires = {(u, "task_free"): grade(u, a, track) for u, a in answers.items() if u not in reused}
            results = stage(track, wires, identity, ledger, caches)
            grades[track] = {u: old["links"]["score"](r, cases[u]["positions"], track)
                             for (u, _), r in results.items()}
        rows = []
        for u, row in cases.items():
            prior = row["methods"]
            got = actor.get((u, "task_free"), {})
            fallback = u in reused
            out = got.get("status", row["pool_status"])
            if out == "OK" and u not in answers:
                out = "INVALID_ANSWER"
            new = dict(status=out, answer_sha256=sha(answers[u]) if u in answers else None,
                       detail=prior["baseline"]["detail"] if fallback else grades[DETAIL].get(u),
                       figure=prior["baseline"]["figure"] if fallback else grades[FIGURE].get(u))
            rows.append(dict(uid=u, group=row["group"], stratum=row["stratum"], positions=row["positions"],
                             baseline=prior["baseline"], history=prior["memory_free"], task_only=new))
        probe.freeze(PRIVATE / "SETTLED.json", dict(rows=rows, ledger=ledger, cache=caches))


def report():
    result = read(PRIVATE / "SETTLED.json")
    ledger = result.pop("ledger")
    key = lambda r: (r["unit"]["stage"], r["request_sha256"], r["status"])
    assert Counter(map(key, ledger)) == Counter(key(read(p)) for p in RUN.glob("*/visible/*/record.json"))
    result.update(calls=len(ledger), stages=Counter(r["unit"]["stage"] for r in ledger),
                  status=Counter(r["status"] for r in ledger), tokens=sum((r.get("usage") or {}).get("total_tokens") or 0 for r in ledger),
                  unknown_usage=sum((r.get("usage") or {}).get("total_tokens") is None for r in ledger),
                  retries=sum(r["automatic_retries"] for r in ledger))
    return result


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("operation", choices=("freeze", "run", "report"))
    p.add_argument("asset", type=Path, nargs="?")
    a = p.parse_args()
    if a.operation == "report":
        print(json.dumps(report(), indent=2))
    else:
        PRIVATE.mkdir(mode=0o700, parents=True, exist_ok=True)
        prepared = prepare(a.asset.read_bytes())
        frozen = PRIVATE / "FROZEN.json"
        if a.operation == "freeze":
            probe.freeze(frozen, prepared[0])
            print("26 allocated; 24 matched free-rewrite cells; 15 unique task-only Actor wires")
        elif prepared[0] == read(frozen):
            execute(*prepared)
        else:
            raise ValueError("Pinned inputs changed")
