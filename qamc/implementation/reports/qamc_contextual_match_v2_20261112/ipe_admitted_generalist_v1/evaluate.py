"""Compare the registered admission paths on settled development waves, never on phase-check."""
import json
from collections import Counter, defaultdict
from guard import branch
from replay import ARMS, FOLLOW, HERE, PRIVATE, READ, RUN, WIDE, freeze, metrics, rpe_cells, sha
from wide_summary import paired_source_robustness


def main():
    pin = READ(RUN / "private/FROZEN.json")
    if freeze() != pin:
        raise ValueError("Frozen admission changed")
    guard_pin = {"base": sha(pin), "code": sha((HERE / "guard.py").read_bytes()),
                 "protocol": sha((HERE / "EMPTY_PACKET_PROTOCOL.md").read_bytes())}
    if READ(RUN / "private/GUARD.json") != guard_pin:
        raise ValueError("Frozen empty-packet policy changed")
    plan = READ(PRIVATE / "FROZEN.json")
    rows, waves, routes, pending = {}, {}, {}, []
    follow_strata = Counter()
    for wave, uids in plan["waves"].items():
        if not wave.startswith("development"):
            continue
        eligible = set(uids) & pin["selected"].keys()
        if wave in FOLLOW:
            follow_strata.update(plan["cards"][u]["stratum"] for u in eligible)
        file = WIDE / wave / "private/SETTLED.json"
        if not file.is_file():
            pending.extend(eligible)
            continue
        settled = READ(file)
        if settled["wave"] != wave:
            raise ValueError("Wave mismatch")
        for row in settled["rows"]:
            uid = row["uid"]
            if uid not in eligible:
                continue
            key = uid, row["method"]
            if key in rows or (row["actor_status"] == "OK" and sha(row["answer"]) != row["answer_sha256"]):
                raise ValueError("Duplicate row or changed response")
            rows[key] = row
        for uid in sorted(eligible):
            if uid in waves or any((uid, a) not in rows for a in ARMS):
                raise ValueError("Incorrect logical row count")
            visible = rows[uid, ARMS[0]]["visible_ids"]
            if not isinstance(visible, list):
                raise ValueError("Missing actual history visibility")
            basic = pin["selected"][uid]
            routes[uid] = basic, branch(basic, visible)
            waves[uid] = wave
    if set(waves) | set(pending) != pin["selected"].keys():
        raise ValueError("Development coverage mismatch")
    cards = [plan["cards"][uid] for uid in waves]
    scopes = defaultdict(list)
    for c in cards:
        period = "later" if waves[c["uid"]] in FOLLOW else "discovery"
        scopes["all"].append(c)
        scopes[period].append(c)
        scopes["all/" + c["stratum"]].append(c)
        scopes[period + "/" + c["stratum"]].append(c)
    caps = {c["uid"]: c["positions"] for c in cards}
    results = {}
    for track in metrics.RPE_METRICS["TRACKS"]:
        cells = rpe_cells(cards, rows, track)
        for uid, (basic, guarded) in routes.items():
            cells[uid, "BASIC"] = cells[uid, basic]
            cells[uid, "GUARD"] = cells[uid, guarded]
        for name, members in scopes.items():
            pairs = {}
            for ref in ("G_SHORT", *metrics.RPE_BASES, "BASIC"):
                pair = metrics.compare(members, cells, caps, "GUARD", ref)
                if name in ("all", "discovery", "later"):
                    pair["source"] = paired_source_robustness(members, cells, "GUARD", ref)
                pairs[ref] = pair
            results[track + "/" + name] = {"common": metrics.common(members, cells, ("G_SHORT", "NATIVE", "BASIC", "GUARD")),
                                           "guard_pairs": pairs}
    route_counts = {}
    for period in ("discovery", "later"):
        counts = Counter()
        for card in scopes[period]:
            basic, guarded = routes[card["uid"]]
            if basic == "NATIVE":
                counts["native_closed"] += 1
            elif guarded == "NATIVE":
                counts["native_open_recovery"] += 1
            else:
                counts["generalist_open"] += 1
        route_counts[period] = counts
    overlap = {period: {c["group"] for c in scopes[period]} for period in ("discovery", "later")}
    print(json.dumps({
        "registered": len(pin["selected"]), "settled": len(cards), "pending": len(pending),
        "registered_later_strata": follow_strata,
        "later_groups_also_in_discovery": len(overlap["discovery"] & overlap["later"]),
        "later_groups": len(overlap["later"]), "routes": route_counts,
        "results": results}, indent=2))


if __name__ == "__main__":
    main()
