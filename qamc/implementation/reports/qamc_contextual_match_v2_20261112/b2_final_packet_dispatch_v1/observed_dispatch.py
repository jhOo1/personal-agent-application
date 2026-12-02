"""Bind the second admission decision and count the actual final requests with no generation."""
from collections import Counter, defaultdict
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
if __name__ == "__main__" and not os.environ.get("QAMC_ACTUAL_DISPATCH"):
    prior = HERE.parent / "b2_rpe_released_memadapter_v1/trial.sh"
    marker = 'script="$1/released_comparison.py"'
    source = prior.read_text()
    if source.count(marker) != 1:
        raise ValueError("Changed dependency launcher")
    os.environ["QAMC_ACTUAL_DISPATCH"] = str(Path(__file__).resolve())
    os.execvp("bash", ["bash", "-c", source.replace(marker, 'script="$QAMC_ACTUAL_DISPATCH"'), str(prior), *sys.argv[1:]])

sys.path[:0] = [str(HERE.parent / n) for n in ("b2_independent_admission_v1", "b2_empty_native_delivery_v1")]
from compose import compose_writer
from empty_delivery import ARMS, writer_options
from receipts import receipt
import trial as admission


def actual_inventory():
    bundle = admission.collect()
    pin, cards, base_rows, inputs, ranks, _, _ = bundle
    done = admission.read(admission.SETTLED)
    admission.require(done["freeze"] == admission.sha(pin) == admission.read(admission.REG)["freeze"],
                      "Wrong admission trial")
    choices = {(u, a): v for u, a, v in done["choices"]}
    binds = {(u, a): (h, p) for u, a, h, p in done["bindings"][admission.RANK]}
    original = defaultdict(set)
    touched = defaultdict(set)
    paths = defaultdict(Counter)
    for uid, (task, wire, packet, permissions) in inputs.items():
        domain = cards[uid]["domain"]
        old = writer_options(wire, packet)
        for label, w in old.items():
            original[domain, label].add(admission.sha(w))
        for kind in admission.KINDS:
            decision = choices[uid, kind]
            action = decision["action"]
            raw = None
            if (uid, kind) in ranks:
                digest, path = binds[uid, kind]
                request = ranks[uid, kind]
                admission.require(digest == admission.sha(request), "Estimator request changed")
                reply = receipt(path, request, pin["service"])
                if action == "MISSING":
                    admission.require(reply["status"] != "OK" or
                                      decision["estimator_status"] == "INVALID_FULL_RANK",
                                      "Registered missing decision not supported")
                    paths[kind, domain]["estimate_missing"] += 1
                    continue
                admission.require(reply["status"] == "OK", "Decision lacks valid receipt")
                raw = reply["answer"]
            for label in ARMS:
                observed, terminal, request = compose_writer(task, wire, packet, raw,
                                                           check_admission=True, empty_writer=label)
                admission.require(observed == action, "Composed action differs from registered action")
                if terminal == label and not old:
                    touched[kind, domain, label].add(admission.sha(request))
                if label == ARMS[0]:
                    if terminal == "GENERAL_ONE":
                        route = "closed_with_current_information" if action == "CLOSE" else "original_writer"
                    else:
                        route = "newly_empty" if not old else "originally_empty"
                    paths[kind, domain][route] += 1
    output = {}
    for kind in admission.KINDS:
        output[kind] = {}
        for domain in admission.TRACKS:
            statuses = paths[kind, domain]
            expected = sum(c["domain"] == domain for c in cards.values())
            admission.require(sum(statuses.values()) == expected, "Incomplete allocation")
            output[kind][domain] = {
                "assigned": expected, "final_routes": statuses, "newly_empty_distinct_wires": {
                    label: {"total": len(touched[kind,domain,label]),
                            "shared_with_empty_trial": len(touched[kind,domain,label] & original[domain,label]),
                            "outside_empty_trial": len(touched[kind,domain,label] - original[domain,label])}
                    for label in ARMS},
            }
    return {"admission_freeze": done["freeze"], "arms": output}


if __name__ == "__main__":
    sys.addaudithook(admission.offline)
    print(json.dumps(actual_inventory(), sort_keys=True, indent=2))
