"""Intersect settled development scores across writer families. No model or network access."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path

HERE = Path(__file__).resolve().parent
RUNS = HERE.parents[2] / "runs" / HERE.parent.name
SCORE = run_path(str(HERE.parent / "rpe_rank_actor_cross_v1/summarize.py"))["score"]
TRACKS = ("DetailedJudge", "Figure14Judge")
FIVE = ("DELIVER", "INCUMBENT", "NATIVE", "MEMGATE", "FULL")
DIET = ("BASE", "MASK", "COUNT", "CONTEXT")
ALL = (*FIVE, "RPR_PAPER_FULL", "GUARDED", "COMPACT", *("DIET_" + arm for arm in DIET))


def read(path):
    return json.loads(path.read_bytes())


def private(name, filename):
    return read(RUNS / name / "private" / (filename + ".json"))


def digest(value):
    encoded = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return sha256(encoded.encode()).hexdigest()


def index(rows, cards, methods):
    selected = {}
    for row in rows:
        uid, method = row["uid"], row["method"]
        if uid not in cards or method not in methods:
            continue
        if (uid, method) in selected or any(row[key] != cards[uid][key] for key in ("group", "stratum") if key in row):
            raise ValueError("Duplicate or misaligned development scoring row")
        selected[uid, method] = row
    return selected


def read_scores():
    plan = private(HERE.name, "TRIAL_FROZEN")
    frozen = digest(plan)
    settled = private(HERE.name, "SETTLED")
    if frozen != settled["freeze"] or frozen != read(HERE / "REGISTRATION.json")["freeze"]:
        raise ValueError("Wrong B2 development registration")
    cards = {u: c for u, c in plan["cards"].items() if c["domain"] == "RPEval"}
    current = index(settled["rows"], cards, FIVE[:2])
    # This external file contains only scores and denominator/group metadata.
    refs = {r["uid"]: r for r in private("qwen_fixed_judge_wide_v1", "SETTLED")["rows"] if r["uid"] in cards}
    rp = private("admission_rp_reference_v1", "SETTLED")
    rp_pin = private("admission_rp_reference_v1", "FROZEN")
    admission = private("ipe_admitted_generalist_v1", "FROZEN")
    compact_pin = private("admitted_writer_factor_v1", "FROZEN")
    diet_pin = private("diet_habit_action_expert_v1", "FROZEN")
    for pin in (rp_pin, compact_pin, diet_pin):
        if pin["service"] != plan["service"]:
            raise ValueError("Inconsistent Qwen service registration")
    if (len(cards) != 151 or refs.keys() != cards.keys() or admission["selected"].keys() != cards.keys()
            or rp_pin["jobs"].keys() != cards.keys() or rp_pin["parent"] != admission["parent"]
            or any(rp[t]["cells"].keys() != cards.keys() for t in TRACKS)
            or diet_pin["parent_digest"] != digest(compact_pin)):
        raise ValueError("Historical registration does not match the fixed development roster")
    waves = RUNS / "unified_development_panel_v1"
    earlier = index((row for path in sorted(waves.glob("development*/private/SETTLED.json"))
                     for row in read(path)["rows"]), cards, ("G_COMMON", "G_SHORT"))
    compact = index(private("admitted_writer_factor_v1", "SETTLED")["rows"], cards, ("COMPACT",))
    diet = index(private("diet_habit_action_expert_v1", "SETTLED")["rows"], cards, DIET)
    if (len(compact) != 67 or set(compact) != {(u, "COMPACT") for u in compact_pin["jobs"]}
            or len(diet_pin["jobs"]) != 9 or set(diet) != {(u, a) for u in diet_pin["jobs"] for a in DIET}
            or not diet_pin["jobs"].keys() <= compact_pin["jobs"].keys()):
        raise ValueError("Wrong specialist writer assignment")
    all_scores = {}
    for uid, card in cards.items():
        ref = refs[uid]
        stratum = {"A": "all_A", "B": "B_only", "C": "contains_C"}[ref["stratum"]]
        if (ref["group"], stratum, ref["positions"]) != (card["group"], card["stratum"], card["positions"]):
            raise ValueError("Reference roster metadata mismatch")
        arms = {arm: data["scores"] for arm, data in ref["arms"].items()}
        for arm in FIVE[:2]:
            arms[arm] = current[uid, arm].get("scores", {})
        arms["RPR_PAPER_FULL"] = {track: rp[track]["cells"][uid] for track in TRACKS}
        open_history = admission["selected"][uid] == "G_SHORT"
        if admission["selected"][uid] not in ("G_SHORT", "NATIVE") or open_history != ref["history_open"]:
            raise ValueError("Wrong historical admission switch")
        use_b2_writer = open_history and bool(earlier[uid, "G_COMMON"]["visible_ids"])
        if use_b2_writer != ((uid, "COMPACT") in compact):
            raise ValueError("Active packet assignment changed")
        arms["GUARDED"] = earlier[uid, "G_SHORT"].get("scores", {}) if use_b2_writer else arms["NATIVE"]
        arms["COMPACT"] = compact[uid, "COMPACT"].get("scores", {}) if use_b2_writer else arms["NATIVE"]
        for arm in DIET:
            arms["DIET_" + arm] = diet[uid, arm].get("scores", {}) if uid in diet_pin["jobs"] else arms["COMPACT"]
        all_scores[uid] = {arm: {t: SCORE({"positions": card["positions"], "archive": {t: arms[arm].get(t)}},
                                         "archive", t) for t in TRACKS} for arm in ALL}
    return frozen, cards, all_scores


def summarize(cards, scores, methods):
    uids = [u for u in cards if all(scores[u][a][t] is not None for a in methods for t in TRACKS)]
    totals = {t: {a: {"match": sum(scores[u][a][t]["matched"] for u in uids),
                      "whole_task": sum(scores[u][a][t]["exact"] for u in uids)} for a in methods} for t in TRACKS}
    return {"tasks": len(uids), "positions": sum(cards[u]["positions"] for u in uids),
            "groups": len({cards[u]["group"] for u in uids}), "strata": Counter(cards[u]["stratum"] for u in uids),
            "totals": totals}


def check_historical_totals(cards, scores):
    admission = private("admission_rp_reference_v1", "READOUT")["results"]
    diet = private("diet_habit_action_expert_v1", "READOUT")["results"]
    admission_arms = ("GUARDED", "RPR_PAPER_FULL", "NATIVE", "MEMGATE", "FULL")
    diet_arms = {"COMPACT": "ARCHIVED_COMPACT", **{"DIET_" + arm: arm for arm in DIET}}
    for methods, historical in ((admission_arms, admission), (diet_arms, diet)):
        whole = summarize(cards, scores, methods)
        for track in TRACKS:
            if historical is admission:
                common = historical[track + "/all"]["common"]
                if common["paired"] != whole["tasks"]:
                    raise ValueError("Different historical admission denominator")
                archived = common["totals"]
            else:
                archived = {a: historical[track]["complete_policy_common"]["all"][alias]
                            for a, alias in diet_arms.items()}
                if any(v["scored"] != whole["tasks"] for v in archived.values()):
                    raise ValueError("Different historical diet denominator")
            for arm in methods:
                result = whole["totals"][track][arm]
                old = archived[arm]
                if (whole["positions"], result["match"], result["whole_task"]) != (
                        old["positions"], old["primary"], old["full_match"]):
                    raise ValueError("Historical specialist comparison did not reproduce")


def compare():
    freeze, cards, scores = read_scores()
    core = summarize(cards, scores, FIVE)
    old = read(HERE / "COMMON_RPE.json")
    if (old["freeze"] != freeze or old["paired"] != core["tasks"] or old["strata"] != core["strata"]
            or old["groups"] != core["groups"] or any(old["totals"][t][a] != {**v, "positions": core["positions"]}
                           for t, arms in core["totals"].items() for a, v in arms.items())):
        raise ValueError("The published five-method intersection did not reproduce")
    check_historical_totals(cards, scores)
    expanded = summarize(cards, scores, [a for a in ALL if a != "GUARDED"])
    if expanded["tasks"] != core["tasks"]:
        raise ValueError("The eleven complete methods no longer cover the original strict roster")
    return {"freeze": freeze, "assigned_development_tasks": len(cards), "new_model_calls": 0,
            "methods_on_both_tracks_individually": {a: summarize(cards, scores, [a])["tasks"] for a in ALL},
            "eleven_methods_both_tracks": expanded, "all_methods_both_tracks": summarize(cards, scores, ALL)}


if __name__ == "__main__":
    print(json.dumps(compare(), ensure_ascii=False, indent=2, sort_keys=True))
