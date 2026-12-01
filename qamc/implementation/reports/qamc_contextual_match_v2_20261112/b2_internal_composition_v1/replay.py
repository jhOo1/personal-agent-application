"""Exact receipt replay of one common writer and both registered internal operations."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path

from b2_diet_trial import archived_rows, writer_inventory
from b2_composition import prepare_writer, deliver
from wide_development import ARMS, PRIVATE as WIDE, READ, ROOT, RUN as WIDE_RUN, sha
from wide_summary import current_transfer_cells, native_cells, rpe_cells
import summarize_extension as metrics

HERE = Path(__file__).resolve().parent
STUDY = ROOT / "b2_internal_diet_influence_v1" / "private"
METHODS = ("ORIGINAL", "BASE", "MASK", "COUNT")


def read_inputs():
    original = archived_rows()
    plan = READ(WIDE / "FROZEN.json")
    registered = READ(STUDY / "FROZEN.json")
    if plan["service"] != registered["service"]:
        raise ValueError("Mismatched writer service")
    wires = writer_inventory(original, plan["service"])
    cards = {}
    for wave in sorted(plan["waves"]):
        if not wave.startswith("development"):
            continue
        for uid in plan["waves"][wave]:
            card = plan["cards"][uid]
            if card["partition"] != "development" or uid in cards:
                raise ValueError("Duplicate or out-of-scope assignment")
            cards[uid] = card
    if cards.keys() != original.keys() or len(cards) != 216:
        raise ValueError("Assignment roster changed")
    return original, wires, cards, registered


def compose(settled):
    original, wires, cards, registered = read_inputs()
    realized = {(v["uid"], v["method"]): v for v in settled["rows"]} if settled else {}
    formatted = READ(ROOT / "routed_presentation_permission_v1/private/SETTLED.json")["rows"]
    graded = {(v["uid"], v["answer_sha256"]): v for v in formatted if v["method"] == "ROUTED_RENDER"}
    geometry = defaultdict(Counter)
    roster = {}
    hit = set()
    systems = set()
    matched = set()
    for uid, origin in original.items():
        card = cards[uid]
        domain = card["domain"]
        raw = wires[origin["actor_request_sha256"]]
        systems.add(sha(raw["messages"][0]))
        geometry[domain]["assigned"] += 1
        roster[uid, "ORIGINAL"] = origin
        for arm in METHODS[1:]:
            wire, packet, active = prepare_writer(raw, arm)
            if card["task"] != packet["task"] or card["sources"] != origin["sources"]:
                raise ValueError("Task or fixed source mismatch")
            if active:
                hit.add(uid)
                if wire != registered["jobs"][uid][arm]:
                    raise ValueError("Candidate writer differs from the registered request")
                geometry[domain]["dietary_" + arm] += 1
                if settled is None:
                    continue
                body = realized[uid, arm]
                matched.add((uid, arm))
            else:
                body = origin
            if sha(wire) != body["actor_request_sha256"]:
                raise ValueError("Candidate reply is bound to a different request")
            if body["actor_status"] == "OK":
                answer = body["answer"]
                if sha(answer) != body["answer_sha256"]:
                    raise ValueError("Answer differs from its receipt")
                delivery = deliver(answer, packet, card["sources"])
                if delivery != answer:
                    rendered = graded.get((uid, sha(delivery)))
                    geometry[domain]["rendered_" + arm] += 1
                    if not rendered or rendered["answer"] != delivery:
                        # A new delivered answer cannot inherit the writer's old score.
                        body = {**body, "grade_origin": "rendered_unscored", "answer": delivery,
                                "answer_sha256": sha(delivery), "scores": {}, "score": None}
                        geometry[domain]["unmeasured_render_" + arm] += 1
                    else:
                        body = rendered
            roster[uid, arm] = body
    if len(systems) != 1 or hit != registered["jobs"].keys() or matched != realized.keys():
        raise ValueError("Expected a single writer, a fixed trigger set and complete physical bindings")
    return cards, roster, geometry


def cells_for(domain, cards, rows, track):
    live = {(c["uid"], ARMS[0]): rows[c["uid"], "ORIGINAL"] for c in cards}
    if domain == "RPEval":
        # rpe_cells also materializes G_SHORT; only measured G_COMMON supplies the original here.
        live.update({(c["uid"], ARMS[1]): {"scores": {}} for c in cards})
        cells = rpe_cells(cards, live, track)
        references = metrics.RPE_BASES
        for c in cards:
            uid = c["uid"]
            for arm in METHODS:
                raw = rows[uid, arm].get("scores", {}).get(track)
                parsed = metrics.RPE_METRICS["score"]({"positions": c["positions"], "archive": {track: raw}}, "archive", track)
                cells[uid, arm] = None if parsed is None else {
                    "positions": c["positions"], "primary": parsed["matched"], "full_match": int(parsed["exact"]), **parsed["metrics"]}
    else:
        cells = native_cells(domain, cards, live)
        references = metrics.BENCH_BASES if domain == "BenchPreS" else metrics.PERSIST_BASES
        for arm in METHODS:
            policy = {(c["uid"], ARMS[0]): rows[c["uid"], arm] for c in cards}
            for (uid, _), value in current_transfer_cells(domain, [c["uid"] for c in cards], policy).items():
                if domain == "BenchPreS" and value is not None:
                    value["joint"] = int(value["primary"] == value["positions"] and value["MR"] == 0
                                         and value["completeness"] == 5)
                cells[uid, arm] = value
        if domain == "BenchPreS":
            for c in cards:
                for ref in references:
                    v = cells.get((c["uid"], ref))
                    if v:
                        v["joint"] = int(v["primary"] == v["positions"] and v["MR"] == 0 and v["completeness"] == 5)
    return cells, references


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("check", "read"))
    args = cli.parse_args()
    settled = None if args.action == "check" else READ(STUDY / "SETTLED.json")
    cards, rows, geometry = compose(settled)
    report = {"coverage": geometry, "mode": args.action}
    if settled is not None:
        grades = {}
        for domain, track in (("RPEval", "DetailedJudge"), ("RPEval", "Figure14Judge"),
                              ("BenchPreS", "AAR"), ("PersistBench", "FR1")):
            roster = [c for c in cards.values() if c["domain"] == domain]
            cells, refs = cells_for(domain, roster, rows, track)
            scopes = {"all": roster}
            for stratum in {c["stratum"] for c in roster}:
                scopes[stratum] = [c for c in roster if c["stratum"] == stratum]
            key = domain + "/" + track
            caps = {c["uid"]: (c["positions"] if domain == "RPEval" else cells[c["uid"], refs[0]]["positions"])
                    for c in roster}
            grades[key] = {"same_four": metrics.common(roster, cells, METHODS),
                           "vs_reference": {ref: metrics.compare(roster, cells, caps, "MASK", ref) for ref in refs},
                           "vs_ordinary": {name: metrics.compare(part, cells, caps, "MASK", "BASE") for name, part in scopes.items()},
                           "vs_archived_unmodified": metrics.compare(roster, cells, caps, "MASK", "ORIGINAL"),
                           "vs_count": metrics.compare(roster, cells, caps, "MASK", "COUNT")}
        report["grades"] = grades
        report["writer_status"] = {
            domain: {arm: Counter(rows[c["uid"], arm]["actor_status"] for c in cards.values() if c["domain"] == domain)
                     for arm in METHODS}
            for domain in geometry
        }
        report["accounting"] = {
            "component_physical_requests": len(settled["ledger"]),
            "component_statuses": Counter(r["status"] for r in settled["ledger"]),
            "known_component_tokens": sum((r.get("usage") or {}).get("total_tokens", 0) for r in settled["ledger"]),
            "component_missing_usage": sum("total_tokens" not in (r.get("usage") or {}) for r in settled["ledger"]),
            "additional_replay_requests": 0,
        }
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
