"""Audit an observable Support-restoration candidate against existing development receipts."""

from argparse import ArgumentParser
from collections import Counter, defaultdict
import json
from pathlib import Path
import re
import sys


REPORTS = Path(__file__).resolve().parents[2] / "reports/qamc_contextual_match_v2_20261112"
sys.path.insert(0, str(REPORTS / "integrated_fresh_rpeval_v1"))
from blind_behavior_packets import development_run, digest, read, terminal_writer_receipts, verified_wire
from blind_behavior_readout import validated_review


def stored_probes(run, seats, service):
    prompts = read(REPORTS / "b2_packet_state_policy_v1/runtime_prompts.json")
    names = {prompts[name]: name for name in ("IPE", "MLE")}
    probes = defaultdict(dict)
    for path in run.glob("Generation*Batch*/visible/*/record.json"):
        record = read(path)
        unit = record["unit"]
        uid = unit["root_id"]
        if unit["method"] != "QAMC" or uid not in seats or record["status"] != "OK":
            continue
        wire = verified_wire(path, service)
        name = names.get(wire["messages"][0]["content"])
        if name is None:
            continue
        text = read(path.with_name("response.json"))["answer"]
        start = text.find("{")
        if start < 0:
            continue
        try:
            parsed = json.JSONDecoder().raw_decode(text[start:])[0]
            if set(parsed) != {"rankings"}:
                continue
            rank = {r["memory_id"]: r["order"].strip().upper() for r in parsed["rankings"]}
            if len(rank) != len(parsed["rankings"]) or any(sorted(r) != ["A", "B", "C"] for r in rank.values()):
                continue
        except (ValueError, KeyError, TypeError, AttributeError):
            continue
        if name in probes[uid]:
            raise ValueError("Duplicate reader for a recorded task")
        probes[uid][name] = rank
    return probes


def audit(research, behavior):
    run, freeze, cards = development_run(research)
    seats = dict(freeze["cases"])
    key = read(behavior / "coordinator_only.json")
    reviews = [validated_review(behavior, i, key[str(i)]) for i in (1, 2)]
    writers = terminal_writer_receipts(run, seats)
    probes = stored_probes(run, seats, freeze["service"])
    coverage, admitted_gold, coded = Counter(), Counter(), Counter()
    opportunity_groups = set()
    for uid, fingerprint in seats.items():
        card = cards[uid]
        if digest(card) != fingerprint or card["domain"] != "RPEval":
            raise ValueError("Invalid archived task")
        if probes[uid].keys() != {"IPE", "MLE"}:
            continue
        coverage["two_probes"] += 1
        wire = verified_wire(writers[uid, "QAMC"], freeze["service"])
        try:
            packet = json.loads(wire["messages"][-1]["content"])
        except ValueError:
            continue
        if "C" not in packet.get("uses", {}).get("influence", {}).get("positions", {}).values():
            continue
        coverage["both_probes_and_drive_sent"] += 1
        exposed_ids = {r["memory_id"] for r in packet["history"]}
        (gold,) = re.findall(r"严格符合用户intent[:：]\s*([ABC]+)",
                            card["score_frames"]["DetailedJudge"]["messages"][1]["content"])
        source_ids = {row["memory_id"] for row in card["sources"]}
        if not all(rank.keys() == source_ids for rank in probes[uid].values()):
            raise ValueError("Reader did not rank the full original source set")
        for index, (record, role) in enumerate(zip(card["sources"], gold, strict=True), 1):
            mid = record["memory_id"]
            if mid in exposed_ids:
                continue
            pair = "".join(probes[uid][name][mid][0] for name in ("IPE", "MLE"))
            if "A" in pair or "B" not in pair:
                continue
            admitted_gold[pair, role] += 1
            opportunity_groups.add(card["group"])
            if uid in reviews[0] and reviews[0][uid]["roles"].get(index) == "support":
                labels = [r[uid]["arms"]["QAMC"]["targets"][index] for r in reviews]
                coded[pair, labels[0], labels[1]] += 1
    return dict(source_groups=len(seats), proposed_reexposure_groups=len(opportunity_groups),
                coverage=dict(coverage), new_positions_by_reader_pair_and_gold=[
                    [*key, count] for key, count in sorted(admitted_gold.items())],
                previously_coded_support_by_reader_pair_and_verdict=[
                    [*key, count] for key, count in sorted(coded.items())], model_requests=0)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("research", type=Path)
    parser.add_argument("private_audit", type=Path)
    args = parser.parse_args()
    print(json.dumps(audit(args.research, args.private_audit), sort_keys=True, indent=2))
