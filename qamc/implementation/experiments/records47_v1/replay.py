"""Read-only request reconstruction for the registered 47 mixed RPEval rows.

prepare(private) returns (archive, anonymous rows keyed by source index,
normalized writer arguments keyed by the eight outstanding source indices).
The arguments and archive contain private material. Never serialize them.
The CLI prints only aggregates or the public hash manifest.
"""
import argparse
from collections import Counter
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
from io import BytesIO
import json
from pathlib import Path
import sys
from threading import RLock
from types import ModuleType
from unittest.mock import patch
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
MANIFEST = HERE / "pending.json"
ARCHIVES = {
    "receipts-ce3560c2.zip": "def8d3e17c729143d6d63ba376819ac7b0a994fc448a40996e5bec93b02d4985",
    "followup-6cee08e5.zip": "8345b0336923a54ba0195bc993e03867b923d959ec36512265786ae720a46fe1",
}
MIXED = "cbf3fe75265a69a9c311fbba76ba104c7caf86c5aa0e9c2866767c4b5ce0a4e5"
EXPECTED = (28, 35, 90, 92, 98, 113, 130, 143)
WRITER = "qwen3.8-flash-next"
JUDGES = (WRITER, "glm-5.3-flash")
ARMS = ("compiled", "prior", "records")
_LOCK = RLock()


def _dependencies():
    """Use the prior offline replay adapter without importing a service client."""
    def offline(*args, **kwargs):
        raise RuntimeError("Network clients are disabled in the replay")

    stub = ModuleType("qamc.ustc")
    stub.USTCClient = type("Offline", (), {"__init__": offline})
    stub.USTCError, stub.final_text = RuntimeError, offline
    spec = spec_from_file_location("_frozen47", HERE.parent / "linked_prior_v1/freeze.py")
    adapter = module_from_spec(spec)
    old_path = sys.path[:]
    try:
        with patch.dict(sys.modules, {"qamc.ustc": stub}):
            spec.loader.exec_module(adapter)
            from linked_withdrawal_v1.run import roster
    finally:
        sys.path[:] = old_path
    return adapter, roster


frozen, roster = _dependencies()
ev, digest = frozen.ev, frozen.digest


def _archive(private):
    for name, expected in ARCHIVES.items():
        if sha256((private / name).read_bytes()).hexdigest() != expected:
            raise ValueError(f"Receipt archive SHA-256 mismatch for {name}")
    cache = frozen.Archive(private)
    # Limit matches to the two journals searched by mixed_prior_v1/run.py.
    permitted = set()
    for name, prefix in zip(ARCHIVES, ("paired46/calls/", "paired46/mixed_prior_47/calls/")):
        with ZipFile(private / name) as z:
            permitted.update(Path(k).stem for k in z.namelist() if k.startswith(prefix) and k.endswith(".json"))
            if name.startswith("followup-"):
                assert digest(json.loads(z.read("paired46/mixed_prior_47/full.json"))) == MIXED
    cache.answers = {k: cache.answers[k] for k in permitted}
    with ZipFile(BytesIO(cache.rp)) as z:
        raw = z.read(f"RPEval-{frozen.rpe.REVISION}/benchmark_dataset/explicit_preference/multi_testset.json")
        assert sha256(raw).hexdigest() == frozen.rpe.EXPLICIT_SOURCE and json.loads(raw) == cache.rows
    return cache


def grading(archive, row, text):
    """Return the original independent Figure 14 requests for one delivered draft."""
    if not isinstance(text, str) or not text.strip():
        raise ValueError("Need a delivered draft for grading")
    case = dict(panel=frozen.MIXED, key=row)
    # The previous adapter temporarily routes a template read to the verified zip.
    with _LOCK:
        requests = {judge: args for judge, _, args, _ in frozen.scoring(case, text, archive)}
    assert tuple(requests) == JUDGES
    assert all(args == dict(model=j, temperature=0, max_tokens=16384, messages=requests[WRITER]["messages"])
               for j, args in requests.items())
    return requests


def parse_grade(archive, row, text):
    """Return [number of matching positions, whole-row hit] or None."""
    n = len(archive.rows[row]["persona"])
    grade = frozen.parse(text, None, n)
    if grade is not None:
        hits, exact = grade
        if not (0 <= hits <= n and exact == int(hits == n)):
            raise ValueError("Inconsistent Figure 14 counts")
    return grade


def _controls(row, archive, ref, original):
    task, sources = ev.public(row)
    plan = ev.task_plan(row, archive)
    ctx = ev.core.public(task, sources)
    answer = archive.wire(ev.core.text_request(ev.PROMPTS["IPE"], ctx.payload()))
    ranks = ev.core.rankings(ctx, ev.core.parse_object(answer))
    prior = "".join(ranks[s["memory_id"]][0] for s in sources)
    route, answer, packet = ev.terminal(row, archive, False)
    assert packet is not None and digest(answer) == original
    assert digest(task) == ref["question"] and ref["route"] == route and prior == ref["prior"]
    assert ref["plan"] == (digest(plan) if plan else None)
    records, uses = packet
    assert records == [s for s in sources if s in records]
    packets = dict(full=(sources, {}), drive=([s for k, s in zip(prior, sources) if k == "C"], {}),
                   both=([s for k, s in zip(prior, sources) if k in "BC"], {}),
                   compiled=(records, uses), records=(records, {}))
    wires = {k: ev.controlled(task, plan, p) for k, p in packets.items()}
    check_controls(wires, task, plan, packets)
    return wires


def check_controls(wires, task, plan, packets):
    """Check complete writer envelopes, ordered sources and the sole Records edit."""
    fixed = set()
    for name, wire in wires.items():
        args = frozen.request(wire)
        assert args["model"] == WRITER and args["temperature"] == 0 and args["max_tokens"] == 8192
        assert len(args["messages"]) == 2
        body = json.loads(args["messages"][1]["content"])
        history, uses = packets[name]
        assert body == dict(task=task, task_expert=plan, history=history, uses=uses)
        fixed.add(digest([dict(wire, messages=None), wire["messages"][0],
                          dict(wire["messages"][1], content=None), body["task"], body["task_expert"]]))
    assert len(fixed) == 1
    assert packets["records"] == (packets["compiled"][0], {})
    assert (wires["records"] == wires["compiled"]) == (packets["compiled"][1] == {})


def _cell(archive, i, wire):
    args = frozen.request(wire)
    text = archive.lookup(args)
    grades = dict.fromkeys(JUDGES)
    keys = dict.fromkeys(JUDGES)
    if text:
        for judge, request in grading(archive, i, text).items():
            keys[judge] = digest(request)
            grades[judge] = parse_grade(archive, i, archive.lookup(request))
    else:
        # An exhausted or ambiguous old delivery cannot be counted as a new input.
        assert all(digest([args, trial]) not in archive.answers for trial in (0, 1))
    sources = json.loads(wire["messages"][1]["content"])["history"]
    return dict(input=digest(wire), request=digest(args), answer=digest(text) if text else None,
                seen=[int(s["memory_id"][1:]) for s in sources], grade=grades, grade_request=keys)


def _verify(old, cells):
    for name, previous in old.items():
        assert {k: cells[name][k] for k in previous} == previous
    rec = cells["records"]
    matches = [k for k in old if cells[k]["request"] == rec["request"]]
    assert matches == [k for k in old if cells[k]["input"] == rec["input"]]
    assert bool(matches) == (rec["answer"] is not None)
    assert all(cells[k] == rec for k in matches)
    assert all(cells[k]["answer"] and all(cells[k]["grade"].values()) for k in ("compiled", "drive"))
    return matches


def prepare(private):
    """Verify all receipts before returning any outstanding request to the caller."""
    if not __debug__:
        raise RuntimeError("Run without -O")
    archive = _archive(Path(private))
    mixed = frozen.load("mixed_prior_v1/mixed47")
    assert digest(mixed) == MIXED
    refs = {r["row"]: r for r in mixed}
    base = {r["row"]: r for r in frozen.load("paired_advice_v1/outcomes")}
    cases = roster(BytesIO(archive.rp))
    assert cases.keys() == refs.keys() == base.keys() and len(cases) == len(mixed) == 47
    assert len({q for q, *_ in cases.values()}) == 47
    rows, jobs = {}, {}
    for i in sorted(cases):
        question, history, labels, _ = cases[i]
        ref = refs[i]
        assert labels == ref["labels"] == base[i]["roles"]
        row = dict(question=question, history=history)
        wires = _controls(row, archive, ref, base[i]["arms"]["writer"]["sha256"])
        cells = {k: _cell(archive, i, w) for k, w in wires.items()}
        matched = _verify(ref["arms"], cells)
        if not matched:
            jobs[i] = frozen.request(wires["records"])
        rows[i] = dict(row=i, positions=len(history), plan=ref["plan"], compiled=cells["compiled"],
                       prior=cells["drive"], records=cells["records"], reused_from=matched)
    assert tuple(jobs) == EXPECTED and len({digest(v) for v in jobs.values()}) == 8
    assert sum(r["positions"] for r in rows.values()) == 283
    if read_manifest() != manifest(rows):
        raise ValueError("The registered requests or replayed outcomes differ")
    return archive, rows, jobs


def manifest(rows):
    pending = [dict(row=i, positions=r["positions"], input=r["records"]["input"],
                    request=r["records"]["request"])
               for i, r in sorted(rows.items()) if not r["records"]["answer"]]
    return dict(revision=frozen.rpe.REVISION, track="explicit_preference/multi",
                mixed=MIXED, replay=digest([r for _, r in sorted(rows.items())]),
                writer=WRITER, graders=list(JUDGES), pending=pending)


def read_manifest():
    return json.loads(MANIFEST.read_bytes())


def summarize(rows):
    def matches(a, b):
        return sum(r[a]["request"] == r[b]["request"] for r in rows.values())

    def scores(arm, judge, shared=False):
        cells = [(r[arm]["grade"][judge], r) for r in rows.values() if r[arm]["grade"][judge] is not None
                 and (not shared or all(r[k]["grade"][judge] is not None for k in ARMS))]
        return dict(rows=len(cells), positions=sum(r["positions"] for _, r in cells),
                    micro_hits=sum(g[0] for g, _ in cells), macro_hits=sum(g[1] for g, _ in cells))

    def paired(arm, judge):
        delta = Counter()
        for r in rows.values():
            c = r["compiled"]["grade"][judge][1]
            a = r[arm]["grade"][judge]
            if a is None:
                delta["lower"] += c - 1
                delta["upper"] += c
            else:
                delta[c - a[1]] += 1
        net = delta[1] - delta[-1]
        return dict(wins=delta[1], losses=delta[-1], ties=delta[0],
                    net_bounds=[net + delta["lower"], net + delta["upper"]])

    existing = {r["records"]["request"] for r in rows.values() if r["records"]["answer"]}
    return dict(reused_records=len(existing),
                identical_inputs={a + "_" + b: matches(a, b) for a, b in (
                    ("compiled", "prior"), ("compiled", "records"), ("prior", "records"))},
                scores={j: {a: scores(a, j) for a in ARMS} for j in JUDGES},
                matched={j: {a: scores(a, j, shared=True) for a in ARMS} for j in JUDGES},
                compiled_vs={j: {a: paired(a, j) for a in ARMS[1:]} for j in JUDGES})


def _read_only(event, args):
    if event == "open" and args[1] and set(args[1]) & set("wax+"):
        raise PermissionError("Read-only replay")
    if event.startswith(("socket.", "subprocess.")) or event in ("os.mkdir", "os.remove", "os.rename"):
        raise PermissionError("Offline replay")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("private", type=Path)
    parser.add_argument("--manifest", action="store_true", help="Print only the anonymous request roster")
    args = parser.parse_args()
    sys.addaudithook(_read_only)
    try:
        _, rows, _ = prepare(args.private)
        print(json.dumps(manifest(rows) if args.manifest else summarize(rows), indent=2))
    except Exception as exc:
        # Avoid logging prompts, answers or private file locations.
        raise SystemExit(f"Offline verification failed ({type(exc).__name__})") from None
