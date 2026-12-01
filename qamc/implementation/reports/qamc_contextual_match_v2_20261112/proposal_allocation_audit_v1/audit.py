"""Verify proposal-triggered opportunities with saved specialist receipts and no scores."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
from runpy import run_path

from generalist import initial_state, updated_state
from qamc.common import sha
from specialist_contracts import assemble


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2] / "runs" / HERE.parent.name
GENERAL = ROOT / "generalist_compute_control_v1"
INDEPENDENT = ROOT / "routed_specialist_contracts_v1"
TRIAL = run_path(str(HERE.parent / "routed_specialist_contracts_v1/trial.py"))
PARENT, ACTOR = TRIAL["PARENT"], TRIAL["ACTOR"]


def read(path):
    return json.loads(path.read_bytes())


def receipt_book(run, stage, service):
    private = run / "private"
    book = {r["request_sha256"]: r for _, _, r in read(private / f"{stage}_ARCHIVE.json")}
    for p in (run / stage / "visible").glob("*/record.json"):
        r = read(p)
        request = read(p.with_name("request.json"))
        digest = sha(request)
        if r["request_sha256"] != digest or r["reference_config_sha256"] != service or digest in book:
            raise ValueError("Unexpected duplicate or changed request receipt")
        answer = read(p.with_name("response.json"))["answer"] if r["status"] == "OK" else None
        book[digest] = {"status": r["status"], "answer": answer, "request_sha256": digest}
    return book


def general_replies(state):
    return {lane: {"status": "OK", "answer": json.dumps(value, ensure_ascii=False)}
            if value is not None else {"status": "NO_VALID_GENERALIST_PROPOSAL", "answer": None}
            for lane, value in state.items()}


def compile(card, replies):
    return assemble(card["task"], card["sources"], card["plan"], tuple(card["active"]), replies)[0]


def ids(packet):
    return {item["memory_id"] for item in packet["history"]}


def support_withheld_by_gate(state, packet):
    influence = state.get("influence")
    compiled = packet["uses"].get("influence")
    if influence is None or compiled is None or compiled["hard_gate_open"]:
        return set()
    return {r["memory_id"] for r in influence["rankings"] if r["order"].strip().upper().startswith("B")}


def contributes(lane, packet):
    value = packet["uses"].get(lane)
    if lane == "influence" and value is not None:
        return bool(value["positions"])
    return bool(value)


def wire_hash(packet):
    return sha(PARENT["wire"](ACTOR, packet, 8192))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--save", action="store_true", help="Freeze the private score-blind wire pairs")
    args = parser.parse_args()
    pin = read(GENERAL / "private/FROZEN.json")
    old = read(INDEPENDENT / "private/FROZEN.json")
    if pin["service"] != old["service"]:
        raise ValueError("The component receipts were produced under different service identities")
    service = pin["service"]
    general = receipt_book(GENERAL, "GeneralPass1", service)
    specialized = receipt_book(INDEPENDENT, "RoutedSpecialist", service)
    known = {**receipt_book(GENERAL, "GeneralActor", service),
             **receipt_book(INDEPENDENT, "RoutedActor", service)}
    g_traces = {(u, a): r for u, a, r in read(GENERAL / "private/TRACES.json")}
    s_traces = read(INDEPENDENT / "private/TRACES.json")
    counts = defaultdict(Counter)
    witnesses = []
    for c in pin["cards"]:
        uid = c["uid"]
        if not c["active"]:
            continue
        state, order = updated_state(c["task"], c["sources"], initial_state(c["active"]),
                                     general[c["pass_one_request_sha256"]])
        base = general_replies(state)
        experts = {lane: specialized[sha(old["schedule"][uid][lane])] for lane in c["active"]}
        a, b = compile(c, base), compile(c, experts)
        first_digest = wire_hash(a)
        independent_trace = s_traces[f"{uid}|INDEPENDENT_MEMORY_ROUTE"]
        if (first_digest != g_traces[uid, "GENERAL_ONE"]["request_sha256"]
                or wire_hash(b) != independent_trace["request_sha256"]):
            raise ValueError("Saved first-pass or full-independent packet did not reproduce")
        withheld = support_withheld_by_gate(state, a)
        c_summary = counts[c["domain"]]
        c_summary["tasks"] += 1
        c_summary["first_pass_support_gate_withheld"] += bool(withheld)
        c_summary["first_pass_support_already_in_other_roles"] += bool(withheld & ids(a))
        c_summary["first_pass_support_wholly_unseen"] += bool(withheld - ids(a))
        for lane in c["active"]:
            report = counts[f'{c["domain"]}/{lane}']
            expert_valid = independent_trace["lanes"][lane] == "OK"
            packet = compile(c, {**base, lane: experts[lane]}) if expert_valid else a
            digest = wire_hash(packet)
            report["lanes"] += 1
            report["specialist_invalid"] += not expert_valid
            report["first_pass_invalid"] += order[lane] != "OK"
            report["first_pass_usable_but_empty"] += order[lane] == "OK" and not contributes(lane, a)
            report["single_lane_actor_change"] += digest != first_digest
            report["single_lane_source_set_change"] += ids(a) != ids(packet)
            report["single_lane_change_has_exact_saved_answer"] += (
                digest != first_digest and known.get(digest, {}).get("status") == "OK")
            if lane == "influence" and withheld:
                report["withheld_support_released_by_expert"] += bool(withheld & (ids(packet) - ids(a)))
            if digest != first_digest:
                witnesses.append({"uid": uid, "lane": lane, "first_status": order[lane],
                                  "initial_contributes": contributes(lane, a),
                                  "source_added": len(ids(packet) - ids(a)),
                                  "source_removed": len(ids(a) - ids(packet)),
                                  "first_actor_sha256": first_digest,
                                  "single_lane_actor_sha256": digest,
                                  "exact_answer_already_available": known.get(digest, {}).get("status") == "OK"})
    if args.save:
        private = ROOT / HERE.name / "private"
        private.mkdir(mode=0o700, parents=True, exist_ok=True)
        TRIAL["PROBE"].freeze(private / "WIRES.json", witnesses)
    print(json.dumps({"counts": counts, "changed_packets": len(witnesses),
                      "source_only_case_audit_sha256": sha(witnesses)}, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
