"""Independently reconcile the shared proposal, adaptive masks, and physical Actor jobs."""

from collections import Counter, defaultdict
import json

from capability_trial import ACTOR, ARMS, PRIVATE, packet, wire
from qamc.common import sha


def read(name):
    return json.loads((PRIVATE / name).read_text())


def audit(plan, decisions, manifest):
    stats, expected = defaultdict(Counter), {}
    used = defaultdict(Counter)
    for row in plan["rows"]:
        uid, domain = row["uid"], row["domain"]
        stats[domain]["assigned"] += 1
        decisions_for_row = decisions[uid]
        active = decisions_for_row["active"]
        proposed = decisions_for_row["proposals"]
        if decisions_for_row["route_status"] != "OK":
            stats[domain]["route_fallback"] += 1
        else:
            tag = "+".join(active) if active else "empty"
            used[domain][tag] += 1
        if proposed is None:
            stats[domain]["proposal_fallback"] += 1
        by_arm = {}
        for arm in ARMS:
            if proposed is None:
                effective = "FULL_HISTORY"
            elif arm == "ADAPTIVE" and decisions_for_row["route_status"] != "OK":
                effective = "STATIC"
            else:
                effective = arm
            body = packet(row["task"], row["sources"], proposed, active, effective)
            by_arm[arm] = body
            expected[uid, arm] = wire(ACTOR, body, 8192)
        adapt, static = by_arm["ADAPTIVE"], by_arm["STATIC"]
        stats[domain]["changed_actor_input"] += adapt != static
        stats[domain]["changed_evidence_list"] += adapt["history"] != static["history"]
        stats[domain]["changed_assigned_uses"] += adapt["uses"] != static["uses"]
        stats[domain]["adaptive_empty"] += not adapt["history"]
        stats[domain]["adaptive_nonempty_multi_use"] += len(adapt["uses"]) > 1
        stats[domain]["static_empty"] += not static["history"]
        for arm in ARMS:
            stats[domain][arm + "_records"] += len(by_arm[arm]["history"])
    physical = {}
    for item in manifest["units"]:
        key = item["unit"]["root_id"], item["unit"]["method"]
        request = item["request"]
        if request != expected[key]:
            raise ValueError("physical Actor input diverged from the frozen task and scope")
        digest = sha(request)
        if digest in physical:
            raise ValueError("Actor request hash appears twice")
        physical[digest] = key
    if {sha(request) for request in expected.values()} != physical.keys():
        raise ValueError("Physical request set does not cover every logical policy arm")
    return {"logical": len(expected), "physical": len(physical), "groups": stats, "successful_routes": used,
            "new_model_requests": 0}


if __name__ == "__main__":
    print(json.dumps(audit(read("FROZEN.json"), read("DECISIONS.json"), read("Actor_MANIFEST.json")),
                     sort_keys=True, indent=2))
