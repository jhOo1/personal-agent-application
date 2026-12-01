"""Freeze and run the exposed, source-grouped General-One development panel."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
from runpy import run_path

import extension_trial as ext
from generalist import generalist_packet, generalist_request, initial_state, updated_state
from inventory import LIB, READ, ROOT, bench_candidates, persist_candidates, rpe_candidates, sha
from prepare_inputs import STAGES, jobs_for
from specialist_contracts import LANES


HERE = Path(__file__).resolve().parent
RUN = ROOT / HERE.name
PRIVATE = RUN / "private"
CROSS = run_path(str(HERE.parent / "routed_native_actor_v1/actor_contract_trial.py"))
ARMS = ("G_COMMON", "G_SHORT")
LOADERS = {"RPEval": rpe_candidates, "BenchPreS": bench_candidates, "PersistBench": persist_candidates}
WAVE_WIDTH = {"RPEval": 12, "BenchPreS": 6, "PersistBench": 6}
RESERVE = {"RPEval": 9, "BenchPreS": 2, "PersistBench": 9}
SEED = "qamc-general-one-wide-20261201"
CODE = (HERE / "wide_development.py", HERE / "run.sh", HERE / "PROTOCOL.md",
        HERE.parent / "generalist_compute_control_v1/generalist.py",
        HERE.parent / "routed_expert_extension_roster_v1/extension_trial.py",
        HERE.parent / "routed_expert_extension_roster_v1/prepare_inputs.py",
        HERE.parent / "routed_expert_extension_roster_v1/inventory.py",
        HERE.parent / "routed_native_actor_v1/actor_contract_trial.py",
        HERE.parent / "scoped_constructive_planning_v1/study.py")


def prior_cards(service):
    result = {}
    for name, pin, _ in CROSS["PARENTS"]:
        parent = ROOT / name / "private"
        previous = READ(parent / pin)
        if previous["service"] != service:
            raise ValueError("Archived pipeline and current service disagree")
        rows = {r["uid"]: r for r in READ(parent / "SETTLED.json")["rows"]
                if r["method"] == "GENERAL_ONE"}
        for card in previous["cards"]:
            uid = card["uid"]
            row = rows[uid]
            if uid in result or row["group"] != card["group"] or row["sources"] != card["sources"]:
                raise ValueError("Archived General-One root changed")
            if row["actor_status"] == "OK" and row["answer_sha256"] != sha(row["answer"]):
                raise ValueError("Archived General-One answer changed")
            result[uid] = (card, row)
    return result


def ordered(cards):
    """Cycle through strata, prioritizing groups less represented in the current queue."""
    by_stratum = defaultdict(list)
    for card in cards:
        by_stratum[card["stratum"]].append(card)
    seen = Counter()
    sequence = []
    while any(by_stratum.values()):
        for stratum in sorted(by_stratum):
            pool = by_stratum[stratum]
            if pool:
                card = min(pool, key=lambda c: (seen[c["group"]], sha([SEED, c["uid"]])))
                seen[card["group"]] += 1
                pool.remove(card)
                sequence.append(card["uid"])
    return sequence


def waves(cards):
    partitions = {}
    for split in ("development", "phase_check"):
        for reused in (False, True):
            name = split + ("_archive" if reused else "")
            blocks = {domain: ordered([c for c in cards.values()
                                       if c["domain"] == domain and c["partition"] == split
                                       and c["reuse_general"] is reused]) for domain in LOADERS}
            count = max((len(uids) + WAVE_WIDTH[d] - 1) // WAVE_WIDTH[d] for d, uids in blocks.items())
            for index in range(count):
                partitions[f"{name}-{index + 1:02d}"] = [
                    uid for d, uids in blocks.items()
                    for uid in uids[index * WAVE_WIDTH[d]:(index + 1) * WAVE_WIDTH[d]]]
    flattened = [uid for group in partitions.values() for uid in group]
    if len(flattened) != len(cards) or set(flattened) != cards.keys():
        raise ValueError("Wave allocation lost or repeated a case")
    return partitions


def build():
    service = ext.PROBE.read_reference()[1]
    wide = READ(ROOT / "qwen_fixed_judge_wide_v1/private/FROZEN.json")
    source_frames = READ(ext.RPE_HELP["WIDE"] / "FROZEN.json")
    if wide["service"] != service or wide["origin"] != sha(source_frames):
        raise ValueError("The pinned Qwen scoring service or frames changed")
    inventories = {"RPEval": LIB["rpe"](), "BenchPreS": LIB["transfer"]("BenchPreS"),
                   "PersistBench": LIB["transfer"]("PersistBench")}
    prior = prior_cards(service)
    cards = {}
    for domain, load in LOADERS.items():
        rows = list(load(set()))
        groups_used = {c["group"] for c, _ in prior.values() if c["domain"] == domain}
        groups = {r["group"] for r in rows}
        reserve = set(sorted(groups, key=lambda g: (g in groups_used, sha([SEED, domain, g])))[:RESERVE[domain]])
        for row in rows:
            uid = row["uid"]
            root = inventories[domain][uid]["root"]
            if uid in cards or not root["original_sources"]:
                raise ValueError("Duplicated case or empty source inventory")
            card = {k: v for k, v in row.items() if k not in ("query", "disjoint_group")}
            card.update(partition="phase_check" if row["group"] in reserve else "development",
                        task=root["public_task"], sources=[{k: s[k] for k in ("memory_id", "text")}
                                                           for s in root["original_sources"]],
                        reuse_general=uid in prior)
            if uid in prior:
                old, target = prior[uid]
                if any(card[k] != old[k] for k in ("task", "sources", "group", "stratum")):
                    raise ValueError("The archived Actor has a different task or evidence")
                card["general_receipt"] = sha(target)
            if domain == "RPEval":
                item = source_frames["cards"][uid]
                card.update(positions=item["positions"], score_frames=item["frames"])
            if domain == "PersistBench" and row["scoring_reference"] != "COMMON_QWEN_FIRST_DRAW_8192":
                raise ValueError("Unmatched PersistBench first-draw protocol")
            card["request_hashes"] = {}
            if not card["reuse_general"]:
                for stage in STAGES:
                    request = jobs_for(card, stage)
                    validate_online(card, request)
                    card["request_hashes"][stage] = sha(request)
            cards[uid] = card
    return {"service": service, "cards": cards, "waves": waves(cards), "rpe_frames": sha(source_frames),
            "files": {p.relative_to(HERE.parent).as_posix(): sha(p.read_bytes()) for p in CODE}}


def validate_online(card, request):
    if request["model"] != ext.ALIAS or card["uid"] in json.dumps(request, ensure_ascii=False):
        raise ValueError("Unexpected model or benchmark case identity in an online request")


def shared_inputs(cards, dispatch):
    controls = {uid: {} for uid in cards}
    for stage, (kind, _, _) in STAGES.items():
        requests = {(uid, kind): jobs_for(c, stage) for uid, c in cards.items()}
        if any(sha(requests[uid, kind]) != c["request_hashes"][stage] for uid, c in cards.items()):
            raise ValueError("A frozen shared request changed")
        for (uid, _), result in dispatch.stage(stage, requests, score=True).items():
            status = result["status"]
            value = None if kind == "PLAN" else list(LANES)
            if status == "OK":
                try:
                    value = (ext.SHARED["task_plan"](result["answer"]) if kind == "PLAN"
                             else list(ext.ADAPTIVE["route"](result["answer"])))
                except (TypeError, KeyError, ValueError, AttributeError):
                    status = "INVALID_" + kind
            controls[uid][kind] = {"value": value, "status": status, "wire": result["request_sha256"]}
    return controls


def compact_wire(common):
    return CROSS["with_system"](common, common["messages"][0]["content"] + CROSS["SHORT"])


def run_wave(plan, wave):
    cards = {uid: plan["cards"][uid] for uid in plan["waves"][wave]}
    fresh = {uid: c for uid, c in cards.items() if not c["reuse_general"]}
    size = Counter(c["domain"] for c in cards.values())
    rpe, bench, persist = (size[d] for d in LOADERS)
    limits = {stage: len(fresh) for stage in STAGES}
    limits.update(ExtensionGeneral=len(fresh), WideActor=len(fresh) + rpe,
                  DetailedJudge=2 * rpe, Figure14Judge=2 * rpe, BenchAttrs=12 * bench, PersistNative=persist)
    wave_root = RUN / wave
    private = wave_root / "private"
    private.mkdir(mode=0o700, parents=True, exist_ok=True)
    dispatcher = run_path(str(HERE.parent / "scoped_constructive_planning_v1/study.py"))["Dispatch"]
    dispatcher.__init__.__globals__.update(RUN=wave_root, PRIVATE=private)
    dispatch = dispatcher({"panel": sha(plan), "service": plan["service"], "wave": wave, "limits": limits})
    controls = shared_inputs(fresh, dispatch)
    states = {uid: initial_state(controls[uid]["ROUTE"]["value"]) for uid in fresh}
    proposals = {(uid, "proposal"): generalist_request(c["task"], c["sources"], states[uid], 1,
                 len(controls[uid]["ROUTE"]["value"])) for uid, c in fresh.items()
                 if controls[uid]["ROUTE"]["value"]}
    for (uid, _), request in proposals.items():
        validate_online(cards[uid], request)
    receipts = dispatch.stage("ExtensionGeneral", proposals, score=True)
    packets, jobs, traces, targets = {}, {}, {}, []
    for uid, c in fresh.items():
        response = receipts.get((uid, "proposal"))
        state = states[uid]
        state, result = updated_state(c["task"], c["sources"], state, response) if response else (state, {})
        packets[uid], _ = generalist_packet(c["task"], c["sources"], controls[uid]["PLAN"]["value"], state)
        common = ext.ADAPTIVE["wire"](ext.BASE["ACTOR"], packets[uid], 8192)
        jobs[uid, ARMS[0]] = common
        if c["domain"] == "RPEval":
            jobs[uid, ARMS[1]] = compact_wire(common)
        traces[uid] = {"controls": controls[uid], "proposal": result}
    archived = set(cards) - fresh.keys()
    if archived:
        prior = prior_cards(plan["service"])
        cross_root = ROOT / "routed_native_actor_v1/private"
        cross_plan = READ(cross_root / "FROZEN.json")["cards"]
        cross_rows = {(r["uid"], r["method"]): r for r in READ(cross_root / "SETTLED.json")["rows"]}
        for uid in sorted(archived):
            row = prior[uid][1]
            if sha(row) != cards[uid]["general_receipt"]:
                raise ValueError("An archived Actor record changed")
            targets.append({**row, "method": ARMS[0], "grade_origin": "archived_actor"})
            if cards[uid]["domain"] == "RPEval":
                if cross_plan[uid]["general_wire_sha256"] != row["actor_request_sha256"]:
                    raise ValueError("Historical short writer did not hold the evidence fixed")
                targets.append({**cross_rows[uid, ARMS[1]], "grade_origin": "archived_actor"})
    for (uid, _), request in jobs.items():
        validate_online(cards[uid], request)
    ext.PROBE.freeze(private / "TRACES.json", traces)
    for (uid, method), receipt in dispatch.stage("WideActor", jobs, score=True).items():
        targets.append(ext.SHARED["make_target"](cards[uid], method, receipt, jobs[uid, method],
                                                 packets[uid], method))
    ext.score_rpe(targets, cards, dispatch)
    for domain in ("BenchPreS", "PersistBench"):
        ext.score_transfer(targets, domain, dispatch)
    ext.PROBE.freeze(private / "SETTLED.json", {"wave": wave, "rows": targets, "dispatch": dispatch.stats,
                                                "ledger": dispatch.ledger})


def counts(plan):
    cards = plan["cards"].values()
    return {"digest": sha(plan), "summary": {domain: {
        "cases": len(members), "groups": len({c["group"] for c in members}),
        "partitions": Counter(c["partition"] for c in members),
        "reused_actor": sum(c["reuse_general"] for c in members),
        "strata": Counter(c["stratum"] for c in members)}
        for domain in LOADERS if (members := [c for c in cards if c["domain"] == domain])},
        "waves": {name: len(uids) for name, uids in plan["waves"].items()}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("check", "freeze", "run"))
    parser.add_argument("wave", nargs="?")
    args = parser.parse_args()
    pin = PRIVATE / "FROZEN.json"
    if args.action == "check":
        plan = build()
    else:
        PRIVATE.mkdir(mode=0o700, parents=True, exist_ok=True)
        with ext.PROBE.runner_lock(RUN / "runner.lock"):
            plan = build()
            if args.action == "freeze":
                ext.PROBE.freeze(pin, plan)
            else:
                if plan != READ(pin) or args.wave not in plan["waves"]:
                    raise ValueError("Specify a valid wave of the unchanged frozen panel")
                if not (RUN / args.wave / "private/SETTLED.json").exists():
                    run_wave(plan, args.wave)
    print(json.dumps(counts(plan), sort_keys=True), flush=True)


if __name__ == "__main__":
    main()
