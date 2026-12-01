"""How much of the original shared B2 deficit could a perfect nine-task edit remove?"""
from collections import Counter, defaultdict
import json
from b2_diet_trial import writer_inventory
from wide_development import ARMS, PRIVATE, READ, ROOT, RUN
from wide_summary import rpe_cells
import summarize_extension as metrics


def breakdown():
    plan = READ(PRIVATE / "FROZEN.json")
    touched = set(READ(ROOT / "b2_internal_diet_influence_v1/private/FROZEN.json")["jobs"])
    live = {}
    for f in sorted(RUN.glob("development*/private/SETTLED.json")):
        for row in READ(f)["rows"]:
            if row["benchmark"] == "RPEval":
                key = (row["uid"], row["method"])
                if key in live:
                    raise ValueError("Duplicate assigned task and writer slot")
                live[key] = row
    cards = [plan["cards"][u] for u, a in live if a == ARMS[0]]
    originals = {u: row for (u, a), row in live.items() if a == ARMS[0]}
    wires = writer_inventory(originals, plan["service"])
    if len(cards) != 151 or len(touched) != 9 or any(c["partition"] != "development" for c in cards):
        raise ValueError("Changed development roster")
    report = {}
    for track in ("DetailedJudge", "Figure14Judge"):
        cells = rpe_cells(cards, live, track)
        totals = defaultdict(Counter)
        groups = defaultdict(set)
        for c in cards:
            uid = c["uid"]
            values = [cells.get((uid, arm)) for arm in (*ARMS, *metrics.RPE_BASES)]
            if not all(values):
                continue
            original, concise, native, *_ = values
            cap = c["positions"]
            if any(v["positions"] != cap for v in values):
                raise ValueError("Position count differs across the matched endpoints")
            active = uid in touched
            original_row = originals[uid]
            writer_input = json.loads(wires[original_row["actor_request_sha256"]]["messages"][1]["content"])
            ids = [s["memory_id"] for s in writer_input["history"]]
            if set(ids) != set(original_row["visible_ids"]):
                raise ValueError("Actual writer history differs from the recorded visibility")
            exposure = "visible_history" if ids else "empty_history"
            scopes = ["all", c["stratum"], c["stratum"] + "/" + exposure,
                      "dietary" if active else "outside_dietary"]
            if ids:
                positions = writer_input["uses"].get("influence", {}).get("positions", {})
                ranks = {positions.get(mid) for mid in ids}
                if "C" in ranks:
                    support = "emitted_C"
                elif "B" in ranks:
                    support = "emitted_B_no_C"
                else:
                    support = "no_emitted_B_or_C"
                    if "influence" not in writer_input["uses"]:
                        label_state = "influence_absent"
                    elif ranks == {"A"}:
                        label_state = "every_visible_source_explicit_A"
                    else:
                        label_state = "some_visible_sources_without_label"
                    scopes.append(c["stratum"] + "/" + label_state)
                    uses = writer_input["uses"]
                    if uses.get("expression") and not uses.get("grounding"):
                        scopes.append(c["stratum"] + "/expression_only_without_BC")
                scopes.append(c["stratum"] + "/" + support)
            for name in scopes:
                totals[name].update(tasks=1, positions=cap, original=original["primary"],
                                    concise=concise["primary"], native=native["primary"],
                                    gap=native["primary"]-original["primary"],
                                    perfect_diet_gain=(cap-original["primary"]) if active else 0)
                groups[name].add(c["group"])
        for k, row in totals.items():
            row["groups"] = len(groups[k])
            row["gap_after_perfect_diet"] = row["gap"] - row["perfect_diet_gain"]
        report[track] = totals
    return report


if __name__ == "__main__":
    print(json.dumps(breakdown(), indent=2, sort_keys=True))
