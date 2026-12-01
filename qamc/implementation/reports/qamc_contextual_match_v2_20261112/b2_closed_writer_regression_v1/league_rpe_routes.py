"""Localize the same-cohort scores using registered triggers and actual writer requests."""
from collections import defaultdict
import json
import sqlite3

from league_rpe_compare import ALL, HERE, RUNS, TRACKS, digest, index, private, read, read_scores


def inherited_packets(cards, rows, service):
    # Only open a request after matching its receipt to a development UID and desired digest.
    expected = {u: rows[u, "DELIVER"]["actor_request_sha256"] for u, c in cards.items() if "off" not in c}
    stages = [RUNS / stage for stage in (
        "generalist_compute_control_v1/GeneralActor", "routed_expert_extension_roster_v1/ExtensionActor",
        "routed_specialist_contracts_v1/RoutedActor", "b2_internal_diet_influence_v1/B2DietActor",
        "b2_role_arbitration_v1/OverlapWriter")]
    stages.extend(sorted((RUNS / "unified_development_panel_v1").glob("development*/WideActor")))
    found = {}
    exact_wires = {}
    query = """SELECT unit_key, request_sha, json_extract(unit_json,'$.root_id') FROM samples
               WHERE request_sha IN (SELECT value FROM json_each(?))
               AND json_extract(unit_json,'$.root_id') IN (SELECT value FROM json_each(?))"""
    for stage in stages:
        db = stage / "samples.sqlite"
        if not db.is_file():
            continue
        with sqlite3.connect(db.as_uri() + "?mode=ro", uri=True) as connection:
            hits = connection.execute(query, (json.dumps(list(expected.values())), json.dumps(list(cards))))
            for key, request_hash, uid in hits:
                path = stage / "visible" / key
                receipt = read(path / "record.json")
                if (receipt["unit"]["root_id"], receipt["reference_config_sha256"], receipt["request_sha256"]) != (
                        uid, service, request_hash):
                    raise ValueError("Historical writer receipt identity changed")
                wire = read(path / "request.json")
                if digest(wire) != request_hash:
                    raise ValueError("Writer request changed")
                packet = json.loads(wire["messages"][1]["content"])
                exact_wires[request_hash] = packet
                if expected.get(uid) == request_hash:
                    found[uid] = packet
    cross_task = set(expected) - set(found)
    for uid in cross_task:
        if expected[uid] in exact_wires:
            found[uid] = exact_wires[expected[uid]]
    if found.keys() != expected.keys():
        raise ValueError(f"Missing {len(expected.keys() - found.keys())} inherited writer requests")
    return found, len(cross_task)


def route_class(card, packet, deployed, incumbent):
    history = packet["history"]
    gate = packet["uses"].get("influence")
    gate_state = "absent" if gate is None else ("open" if gate["hard_gate_open"] else "closed")
    if "off" in card:
        if gate_state != "closed" or history or packet["uses"] != {
                "grounding": [], "expression": {}, "influence": {"hard_gate_open": False, "positions": {}}}:
            raise ValueError("Registered ALL_OFF request did not close history and uses")
        return "executed_closure"
    if (deployed["actor_request_sha256"], deployed["answer_sha256"], deployed.get("scores")) != (
            incumbent["actor_request_sha256"], incumbent["answer_sha256"], incumbent.get("scores")):
        raise ValueError("Inherited policy changed the writer, answer or grade")
    return "inherited_gate_" + gate_state + ("_visible" if history else "_empty")


def measure(uids, cards, scores):
    result = {"tasks": len(uids), "positions": sum(cards[u]["positions"] for u in uids),
              "groups": len({cards[u]["group"] for u in uids})}
    for track in TRACKS:
        values = {arm: sum(scores[u][arm][track]["matched"] for u in uids)
                  for arm in ("DELIVER", "GUARDED", "COMPACT", "DIET_BASE", "DIET_COUNT")}
        result[track] = {**values, "count_minus_shared": values["DIET_COUNT"] - values["DELIVER"]}
    return result


def compare_routes():
    freeze, cards, scores = read_scores()
    uids = [u for u in cards if all(scores[u][a][t] is not None for a in ALL for t in TRACKS)]
    plan = private(HERE.name, "TRIAL_FROZEN")
    rows = index(private(HERE.name, "SETTLED")["rows"], cards, ("DELIVER", "INCUMBENT"))
    diet = private("diet_habit_action_expert_v1", "FROZEN")["jobs"]
    other, cross_digests = inherited_packets({u: cards[u] for u in uids}, rows, plan["service"])
    compact_uids = private("admitted_writer_factor_v1", "FROZEN")["jobs"]
    compact_rows = index(private("admitted_writer_factor_v1", "SETTLED")["rows"], cards, ("COMPACT",))
    same_packet = []
    admission = private("ipe_admitted_generalist_v1", "FROZEN")["selected"]
    strata, diet_strata, crossed, shared_vs_specialist = (defaultdict(list) for _ in range(4))
    for u in uids:
        card, actual, original = cards[u], rows[u, "DELIVER"], rows[u, "INCUMBENT"]
        if "off" in card:
            if digest(card["off"]) != actual["actor_request_sha256"]:
                raise ValueError("Actual writer differs from the registered closed request")
            packet = json.loads(card["off"]["messages"][1]["content"])
        else:
            packet = other[u]
        route = route_class(card, packet, actual, original)
        flag = "diet_trigger" if u in diet else "no_diet_trigger"
        strata[route].append(u)
        diet_strata[flag].append(u)
        crossed[route + "/" + flag].append(u)
        if u in compact_uids:
            specialist = "specialist_compact_nonempty"
            compact_wire = compact_uids[u]["COMPACT"]
            if digest(compact_wire) != compact_rows[u, "COMPACT"]["actor_request_sha256"]:
                raise ValueError("Settled specialist writer differs from the frozen request")
            compact_packet = json.loads(compact_wire["messages"][1]["content"])
            if route == "inherited_gate_open_visible" and flag == "no_diet_trigger" and compact_packet == packet:
                same_packet.append(u)
        elif admission[u] == "NATIVE":
            specialist = "specialist_native_closed"
        else:
            specialist = "specialist_native_open_empty_recovery"
        shared_vs_specialist[route + "/" + specialist + "/" + flag].append(u)
    total = measure(uids, cards, scores)
    baseline = read(HERE / "LEAGUE_RPE.json")["all_methods_both_tracks"]
    if (len(diet) != 9 or total["tasks"] != baseline["tasks"] or total["positions"] != baseline["positions"]
            or any(total[t][a] != baseline["totals"][t][a]["match"]
                   for t in TRACKS for a in ("DELIVER", "DIET_COUNT"))):
        raise ValueError("Comparison cohort differs from the expanded table")
    return {"same_nonempty_packet_outside_diet": measure(same_packet, cards, scores),
            "freeze": freeze, "new_model_calls": 0, "cross_task_identical_wire_recoveries": cross_digests, "assigned_development_closures": sum("off" in c for c in cards.values()),
            "assigned_development_diet_triggers": len(diet), "all": total,
            **{name: {k: measure(v, cards, scores) for k, v in sorted(mapping.items())}
               for name, mapping in (("shared_writer", strata), ("diet_trigger", diet_strata), ("cross", crossed),
                                        ("shared_vs_specialist", shared_vs_specialist))}}


if __name__ == "__main__":
    print(json.dumps(compare_routes(), indent=2, sort_keys=True))
