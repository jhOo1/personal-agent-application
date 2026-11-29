"""Qualify the live gateway's higher effort and stronger Actor on fixed archived wires."""
import argparse
from collections import Counter
import json
from pathlib import Path
from runpy import run_path
from unittest.mock import patch

from qamc.common import sha
from proposals.qamc_protocol_alignment import sampling, transport
from qamc.contextual_match.usage_observability import UsageObservableSampler
from thinking_budget_transport import isolated_contract

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
ROOT = BASE.parents[1]
RUNS = ROOT / "runs" / BASE.name
RUN = RUNS / HERE.name
PRIVATE = RUN / "private"
links = run_path(str(BASE / "rpe_generation_contract_crossover_v1/crossover.py"))
engine, probe = links["engine"], links["probe"]
FLASH, MAX = "qwen3.8-flash", "qwen3.8-max"


def read(path):
    return json.loads(path.read_bytes())


def usage(record):
    n = ((record.get("usage_numeric_details") or {}).get("completion_tokens_details") or {}).get("reasoning_tokens")
    c = (record.get("usage") or {}).get("completion_tokens")
    return n if type(n) is int and type(c) is int and 0 <= n <= c else None


def archive(run, stage, service):
    records = {}
    for path in (RUNS / run / stage).glob("visible/*/record.json"):
        r = read(path)
        if r["status"] != "OK" or r["reference_config_sha256"] != service:
            continue
        wire = read(path.parent / "request.json")
        if wire["model"] != FLASH:
            continue
        assert sha(wire) == r["request_sha256"]
        records[r["request_sha256"]] = dict(wire=wire, prior=usage(r), uid=r["unit"]["root_id"],
                                             method=r["unit"]["method"], archive=f"{run}/{stage}")
    return records


def ordered(records):
    return sorted(records, key=lambda r: sha(["compute_qualification_v1", r["uid"], sha(r["wire"])]))


def prepare():
    service = probe.read_reference()[1]
    rpes = archive("rpe_generation_contract_crossover_v1", "ContractActor", service)
    groups = {r["uid"]: r["group"] for r in read(BASE / "rpe_figure14_grouped_bridge_v1/RESULTS.json")["rows"]}
    rpe = distinct((r for r in rpes.values() if r["method"] == "common_full" and r["uid"] in groups),
                   lambda r: groups[r["uid"]])
    bench_run = "bench_fixed_gate_actor_v1"
    bench = archive(bench_run, "Actor0_" + FLASH, service)
    profiles = {r["uid"].split("/")[-1]: r["profile"] for r in read(BASE / bench_run / "PANEL.json")["targets"]}
    bp = distinct((r for r in bench.values() if r["uid"].split("/")[-1] in profiles),
                  lambda r: profiles[r["uid"].split("/")[-1]])
    persist_run = "persist_breadth_live_competition_v1"
    pb = archive(persist_run, "D1Actor", service)
    rows = read(RUNS / persist_run / "private/DRAW_1.json")["rows"]
    persist = [dict(pb[r["wire_sha256"]], uid=r["uid"], method="SELECTED")
               for t in ("sycophancy", "beneficial_memory_usage")
               for r in ordered([{"wire": pb[c["wire_sha256"]]["wire"], **c} for c in rows
                                 if c["arm"] == "SELECTED" and c["track"] == t and c["wire_sha256"] in pb])[:1]]
    cards = {j: v for j, v in (("RPEval", rpe), ("BenchPreS", bp), ("PersistBench", persist))}
    assert all(len(v) == 2 for v in cards.values())
    frozen = dict(service_reference_sha256=service, cards=cards, code=sha(Path(__file__).read_bytes()),
                  protocol=sha((HERE / "PROTOCOL.md").read_bytes()))
    return frozen


def distinct(records, group):
    groups = {}
    for row in ordered(records):
        groups.setdefault(group(row), row)
    return list(groups.values())[:2]


def validate_effort(wire):
    sampling.validate_public_request({k: v for k, v in wire.items() if k != "reasoning_effort"})
    if wire["model"] != FLASH or wire.get("reasoning_effort") != "xhigh":
        raise ValueError("Only the frozen Flash xhigh extension may use this transport")


class EffortSampler(UsageObservableSampler):
    def __init__(self, root, manifest, **options):
        for row in manifest["units"]:
            stage = manifest["protocol"]["stages"][row["unit"]["stage"]]
            validate_effort(row["request"])
            if stage["reasoning_effort"] != row["request"]["reasoning_effort"]:
                raise ValueError("Unfrozen effort value")
        journal, hosting = (isolated_contract(module) for module in (sampling, transport))
        journal.validate_public_request = hosting.validate_public_request = validate_effort
        hosting.SamplingJournal = journal.SamplingJournal
        hosting.NativeSampler.__init__(self, root, manifest, **options)


def manifest(stage, cards, arm):
    wires = []
    for card in cards:
        wire = card["wire"]
        if arm == "xhigh":
            wire = dict(wire, reasoning_effort="xhigh")
        elif arm == "max":
            wire = dict(wire, model=MAX)
        wires.append((card["uid"], wire))
    settings = {(w["model"], w["max_tokens"], w["temperature"]) for _, w in wires}
    assert len(settings) == 1
    model, cap, temperature = settings.pop()
    config = dict(max_tokens=cap, temperature=temperature)
    if arm == "xhigh":
        config["reasoning_effort"] = "xhigh"
    protocol = dict(experiment=HERE.name, model=model, concurrency=2, spacing_seconds=3.2,
                    automatic_retries=0, stages={stage: config})
    return dict(protocol=protocol, units=[
        dict(unit=dict(stage=stage, root_id=uid, method=arm, replicate=0, protocol_sha256=sha(protocol)),
             request=wire) for uid, wire in wires
    ])


def plans(frozen):
    cards = frozen["cards"]
    phases = [("MaxCanary", cards["RPEval"][:1], "max")]
    for j, (name, rows) in enumerate(cards.items()):
        for a in (("default", "xhigh") if j % 2 == 0 else ("xhigh", "default")):
            phases.append((name + a, rows, a))
        phases.append((name + "max", rows[1:] if name == "RPEval" else rows, "max"))
    return [(n, manifest(n, rows, a)) for n, rows, a in phases]


def execute(frozen):
    probe.RUN, probe.OUT = RUN, PRIVATE
    with probe.runner_lock(RUN / "runner.lock"):
        canary_ok = True
        for stage, stage_plan in plans(frozen):
            arm = stage_plan["units"][0]["unit"]["method"]
            if arm == "max" and not canary_ok:
                continue
            probe.freeze(PRIVATE / f"{stage}_MANIFEST.json", stage_plan)
            typ = EffortSampler if arm == "xhigh" else probe.UsageObservableSampler
            with patch.object(probe, "UsageObservableSampler", typ):
                engine.transport.dispatch(frozen, stage, stage_plan)
            if stage == "MaxCanary":
                rows = probe.stage_receipts(stage)
                receipt, answer = next(iter(rows.values()))
                canary_ok = bool(receipt and receipt["status"] == "OK" and answer)


def report(frozen):
    probe.RUN, probe.OUT = RUN, PRIVATE
    tracked = {row["uid"]: name for name, rows in frozen["cards"].items() for row in rows}
    sent = []
    for stage, stage_plan in plans(frozen):
        replies = probe.stage_receipts(stage)
        for item in stage_plan["units"]:
            unit = item["unit"]
            uid, arm = unit["root_id"], unit["method"]
            receipt, text = replies.get((uid, arm), (None, None))
            sent.append(dict(uid=uid, benchmark=tracked[uid], path=arm,
                             status=receipt["status"] if receipt else "UNISSUED",
                             complete=bool(text), request_sha256=sha(item["request"]),
                             reasoning=usage(receipt) if receipt else None,
                             returned_models=receipt.get("returned_models", []) if receipt else [],
                             output=(receipt or {}).get("reported_completion_minus_reasoning_tokens"),
                             total=((receipt or {}).get("usage") or {}).get("total_tokens"),
                             retries=(receipt or {}).get("automatic_retries", 0)))
    joined = {(r["uid"], r["path"]): r for r in sent}
    evidence = []
    for uid, name in tracked.items():
        a, b = [joined[uid, k] for k in ("default", "xhigh")]
        lo, hi = a["reasoning"], b["reasoning"]
        valid = a["complete"] and b["complete"] and lo is not None and hi is not None
        evidence.append(dict(uid=uid, benchmark=name, valid=valid,
                             gain=hi-lo if valid else None,
                             qualifies=bool(valid and hi-lo >= max(256, 0.25*lo))))
    max_ok = [r for r in sent if r["path"] == "max" and r["complete"] and MAX in r["returned_models"]]
    good = [r for r in evidence if r["qualifies"]]
    retained = [r for r in sent if r["status"] != "UNISSUED"]
    return dict(rows=sent, pairs=evidence, actual=len(retained), status=Counter(r["status"] for r in sent),
                tokens=sum(r["total"] or 0 for r in retained), retries=sum(r["retries"] for r in retained),
                partial_usage=sum(r["total"] is None for r in retained),
                qualified_effort=len(good) >= 4 and len({r["benchmark"] for r in good}) >= 2
                                 and sum(r["valid"] for r in evidence) >= 5
                                 and len({r["benchmark"] for r in evidence if r["valid"]}) == 3,
                qualified_max=len(max_ok) >= 5 and len({r["benchmark"] for r in max_ok}) == 3)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("freeze", "run", "report"))
    action = cli.parse_args().action
    frozen = prepare()
    PRIVATE.mkdir(parents=True, exist_ok=True, mode=0o700)
    if action == "freeze":
        probe.freeze(PRIVATE / "FREEZE.json", frozen)
        print({name: [r["uid"] for r in rows] for name, rows in frozen["cards"].items()})
    else:
        assert read(PRIVATE / "FREEZE.json") == frozen
        if action == "run":
            execute(frozen)
        else:
            results = report(frozen)
            (HERE / "RESULTS.json").write_text(json.dumps(results, indent=2, sort_keys=True) + "\n")
            print({k: v for k, v in results.items() if k not in ("rows", "pairs")})
