"""One prospective block. No dispatch without --live. Content stays outside Git."""
from concurrent.futures import ThreadPoolExecutor
from collections import Counter
from contextlib import nullcontext
from pathlib import Path
import json
import sys
import time

from sample import HERE, ORIGINAL, sample
from collect import ev, JUDGES, MeasuredClient, single_owner, packets, RUBRIC
from repeat import arguments
from leading_line import recover

ARMS = ("compiled", "records", "prior", "full")
WRITER_T = 0.7
SAMPLE = "c953e087ab75cc649264578cbdd23ac4e078defcec0ab29f916635e17bf6d94e"
RUBRIC_ID = "661ed89e242e285e763b37e48022bcaef5255609b8c30932ab0be1a0942df03b"


def checked(archive):
    rows, meta = sample(archive)
    assert json.loads((HERE / "sample.json").read_bytes()) == meta
    assert meta["digest"] == SAMPLE and len(rows) == 48
    assert ev.WRITER == "qwen3.8-flash-next" and JUDGES == ["glm-5.3-flash", "deepseek-flash"]
    assert ev.digest(RUBRIC) == RUBRIC_ID
    for r in rows:
        task, src = ev.public(r)
        assert set(task) == {"query", "facts", "current_context"} and len(src) == 4
        assert all(set(x) == {"memory_id", "text"} for x in src)
        assert ev.controlled(task, None, (src, {}))["temperature"] == 0
    return rows


def batch(api, stage, jobs, call):
    ordered = sorted(jobs, key=lambda v: ev.digest([SAMPLE, stage, v]))
    if not ordered:
        return {}
    workers = min(len(ordered), api.client.max_workers if api.client else 45)
    if api.client:
        workers = api.client.load_stage(stage, workers)
    print(stage, len(ordered), "jobs", workers, "workers", flush=True)
    with ThreadPoolExecutor(max_workers=workers) as pool:
        return dict(zip(ordered, pool.map(call, ordered)))


def writer_inputs(rows, plans, packets_by_id):
    wires = {}
    aliases = {}
    for i, r in enumerate(rows):
        q, side = divmod(i, 2)
        supply = packets_by_id[i][1]
        for arm in ("empty", "repeat", *ARMS):
            if arm == "empty" and side:
                continue
            data = supply["empty" if arm == "repeat" else arm]
            if data is None:
                aliases[q, arm, side] = None
                continue
            wire = ev.controlled(ev.public(r)[0], plans[q], data)
            wire["temperature"] = WRITER_T
            # A fresh initial Empty. Left and right are independent draws.
            # Within one side all policies with identical terminal inputs
            # receive the exact same draw, even if no history survives.
            key = q, ("base" if arm == "empty" else str(side)), ev.digest(wire)
            assert wires.setdefault(key, wire) == wire
            aliases[q, arm, side] = key
    return wires, aliases


def collect(rows, folder, api):
    qs = range(24)
    plans = batch(api, "plan", qs, lambda q: ev.task_plan(rows[2*q], api))
    inputs = batch(api, "admission", range(48), lambda i: packets(rows[i], api))
    wires, aliases = writer_inputs(rows, plans, inputs)
    print("Plans", sum(p is not None for p in plans.values()), "available slots",
          dict(Counter(a for (q, a, s), k in aliases.items() if k is not None)), flush=True)
    assert 120 <= len(wires) <= 264
    # A cache per logical draw prevents pooling across sides and the baseline.
    def write(key):
        target = folder / ("draw-" + ev.digest(key))
        if not api.client:
            assert (target / "calls").is_dir()
        local = ev.Transport(target, True)
        local.client = api.client
        return local.wire(wires[key])

    texts = batch(api, "write", wires, write)
    print("Written", sum(bool(t) for t in texts.values()), "of", len(texts), flush=True)
    pools = [sorted({t for k, t in texts.items() if k[0] == q and t}, key=ev.digest) for q in qs]
    tasks = [(q, d, i, g) for q in qs for d in range(len(pools[q])) for i in range(2) for g in range(2)]
    def judge(key):
        q, d, i, g = key
        return recover(api.call(arguments(rows[2*q+i], pools[q][d], JUDGES[g])))
    grades = batch(api, "grade", tasks, judge)
    public = []
    for q in qs:
        ids = {t: d for d, t in enumerate(pools[q])}
        slots = {a: [ids.get(texts.get(aliases[q, a, i])) for i in range(1 if a == "empty" else 2)]
                 for a in ("empty", "repeat", *ARMS)}
        scores = [[[grades[q,d,i,g] for i in range(2)] for g in range(2)] for d in range(len(ids))]
        public.append(dict(slots=slots, scores=scores))
    print("Questions", len(public), "texts", sum(map(len,pools)), "parsed",
          sum(v is not None for v in grades.values()), "/", len(grades), flush=True)
    return public


def run(archive, folder, live=False):
    rows = checked(archive)
    print("Verified 24 new questions. Writer temperature", WRITER_T, flush=True)
    if not folder:
        assert not live
        return
    folder = folder.resolve()
    assert not folder.is_relative_to(HERE.parents[3]) and folder.name == "paired_confirm_v1"
    if live:
        b = folder.parent / "benchpres-full-qwen"
        assert (b / "PAUSE").read_text(encoding="utf-8-sig").startswith("paired_confirm_v1 ")
        assert json.loads((b / "receipts/status.json").read_bytes())["state"] in ("paused","stopped","incomplete")
        assert time.time() - max((b / "receipts" / n).stat().st_mtime
                                 for n in ("timings.jsonl","status.json")) >= 65
        folder.mkdir(exist_ok=True)
    else:
        assert (folder / "calls").is_dir() and (folder / "scores.json").is_file()
    with single_owner(folder) if live else nullcontext():
        ev.save(folder / "registration.json",
                dict(source=SAMPLE, writer=ev.WRITER, temperature=WRITER_T, rubric=RUBRIC_ID,
                     graders=JUDGES, arms=["empty","repeat",*ARMS]))
        api = ev.Transport(folder, True)
        if live:
            api.client = MeasuredClient(folder)
            assert len(api.client.request_counts) in (3, 4)
        public = collect(rows, folder, api)
        ev.save(folder / "scores.json", public)
        if not live and (HERE / "grades.json").is_file():
            assert public == json.loads((HERE / "grades.json").read_bytes())


if __name__ == "__main__":
    from argparse import ArgumentParser
    if not __debug__:
        raise SystemExit("Assertions required")
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path)
    cli.add_argument("folder", type=Path, nargs="?")
    cli.add_argument("--live", action="store_true")
    run(**vars(cli.parse_args()))
