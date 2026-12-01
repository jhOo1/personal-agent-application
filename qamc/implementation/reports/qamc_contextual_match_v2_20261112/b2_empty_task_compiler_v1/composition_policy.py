"""Freeze a single composition route from ordinary B2's runtime inputs. No model requests."""
from collections import Counter, defaultdict
import json
from pathlib import Path
import sys

from b2_composition import prepare_writer
from compiler import candidates, compile_writer
from diet_trial import change_wire
from empty_compiler import is_empty
from offline import development_inputs
from open_contract import contracts, revise
from wide_development import ROOT, READ, sha

HERE = Path(__file__).resolve().parent
PRIVATE = ROOT / HERE.name / "private"
OPEN = ROOT / "b2_open_writer_contract_v1" / "private"
BRANCHES = ("DIRECT", "COMPACT", "INCUMBENT")


def compile_policy(original_writer, packet, sources, ranks, service):
    """Runtime-only inputs. No case ID, benchmark, native target, answer, grade or study manifest."""
    w, p, diet = prepare_writer(original_writer, "MASK")
    edited = revise(p)
    if edited is not p:
        w = change_wire(w, edited)
    eligibility = candidates(packet["task"], sources, packet, ranks)
    if eligibility:
        w, status = compile_writer(original_writer, packet, eligibility, "ALL_OFF", service=service)
        if status != "ALL_OFF":
            raise ValueError("Upstream closed gate failed")
    ordinary_packet = json.loads(w["messages"][1]["content"])
    empty = is_empty(ordinary_packet)
    opened = bool(ordinary_packet["history"]) and not diet and (
        ordinary_packet["uses"].get("influence", {}).get("hard_gate_open") is True)
    if empty and opened:
        raise ValueError("Conflicting writer eligibility")
    if empty:
        selected = change_wire(w, {"task": ordinary_packet["task"]})
        return "DIRECT", w, selected, diet
    if opened:
        return "COMPACT", w, contracts(w)["COMPACT"], diet
    return "INCUMBENT", w, w, diet


def registration():
    open_pin = READ(OPEN / "TRIAL_FROZEN.json")
    empty_pin = READ(PRIVATE / "TRIAL_FROZEN.json")
    previous_limit = READ(HERE.parent/"b2_open_writer_contract_v1/REGISTRATION.json")
    new_limit = READ(HERE/"REGISTRATION.json")
    if sha(open_pin) != previous_limit["freeze"] or sha(empty_pin) != new_limit["freeze"]:
        raise ValueError("Source registrations changed")
    original_set = set(open_pin["cards"])
    if len(original_set) != 216 or original_set != empty_pin["cards"].keys():
        raise ValueError("Distinct development assignments required")
    packets = {}
    counts = defaultdict(Counter)
    for uid, row, wire, packet, sources, ranks, service in development_inputs():
        old, new = open_pin["cards"][uid], empty_pin["cards"][uid]
        if uid in packets or service != open_pin["service"] or service != empty_pin["service"]:
            raise ValueError("Duplicate root or mismatched service")
        action, ordinary, out, diet = compile_policy(wire, packet, sources, ranks, service)
        if (sha(ordinary) != old["ordinary_sha"] or diet != old["diet"] or
                (action == "COMPACT") != old["active"] or (action == "DIRECT") != new["active"]):
            raise ValueError("Input-only eligibility no longer reproduces the source registrations")
        if action == "DIRECT" and (out != new["wires"]["DIRECT"] or ordinary != new["wires"]["INCUMBENT"]):
            raise ValueError("Exact DIRECT payload differs")
        if action == "COMPACT" and (out != old["wires"]["COMPACT"] or ordinary != old["wires"]["INCUMBENT"]):
            raise ValueError("Exact COMPACT payload differs")
        if (old["domain"], old["group"], old["stratum"]) != (new["domain"], new["group"], new["stratum"]):
            raise ValueError("Development source identities differ")
        if row["benchmark"] != old["domain"] or row["group"] != old["group"]:
            raise ValueError("Original B2 source does not match registered roster")
        packets[uid] = {"ordinary": sha(ordinary), "branch": action, "deployed": sha(out)}
        counts[old["domain"]][action] += 1
    if packets.keys() != original_set:
        raise ValueError("Lost an original runtime input")
    partition = {a: {u for u, c in packets.items() if c["branch"] == a} for a in BRANCHES}
    pre_open = {u for u,c in open_pin["cards"].items() if c["active"]}
    pre_empty = {u for u,c in empty_pin["cards"].items() if c["active"]}
    if partition["COMPACT"] != pre_open or partition["DIRECT"] != pre_empty or pre_open & pre_empty:
        raise ValueError("Expected a disjoint exact join of prior branches")
    if [len(partition[a]) for a in BRANCHES] != [88, 85, 43]:
        raise ValueError("Expected fixed development counts changed")
    public = {"assigned": len(packets), "new_model_requests": 0, "branch_counts": {a:len(partition[a]) for a in BRANCHES},
              "domains": counts, "intersection": len(pre_open & pre_empty), "covered_union": len(pre_open | pre_empty),
              "full_assignment_digest": sha(packets), "old_open_registration": sha(open_pin),
              "empty_registration": sha(empty_pin), "same_service_sha256": open_pin["service"],
              "rule_sha256": sha((HERE/"composition_policy.py").read_bytes()),
              "protocol_sha256": sha((HERE/"COMPOSITION_PROTOCOL.md").read_bytes())}
    return public, packets


if __name__ == "__main__":
    if sys.argv[1:] != ["freeze"]:
        raise SystemExit("Use composition.sh freeze or composition.sh read.")
    public, _ = registration()
    print(json.dumps(public, indent=2, sort_keys=True))
