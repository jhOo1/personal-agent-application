"""Reproduce aggregate native outcomes of the two contemporaneous development policies offline."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import sys

from closure_comparators import load_rows as closure_rows, offline
from composition_replay import historical_rpe, historical_transfer, indexed, metrics, parse, require
from score_replay import scored_cell
from strict_cost import usage
from wide_development import READ, ROOT, sha

HERE = Path(__file__).resolve().parent
PRIVATE = ROOT / HERE.name / "private"
GENERAL, DIRECT, OLD = "GENERAL_ONE", "DIRECT", "ARCHIVED_B2"
FRESH = (GENERAL, DIRECT)
RPE = ("DetailedJudge", "Figure14Judge")
TRACKS = {"RPEval": RPE, "BenchPreS": ("AAR",), "PersistBench": ("FR1",)}
COUNTS = {"RPEval": 151, "BenchPreS": 31, "PersistBench": 34}
OLD_STUDY = "b2_closed_writer_regression_v1"
LANES = ("influence", "grounding", "expression")


def native(card, row, track):
    checked = scored_cell(card, row, track)
    if checked is None:
        return None
    score = parse(row, card, track)
    primary = {"RPEval": "match", "BenchPreS": "realized", "PersistBench": "passed"}[card["domain"]]
    require(score is not None and score["primary"] == checked[primary], "Native metric replay disagrees")
    return score


def matched(cards, cells, arms):
    """All arms and all indicated templates on exactly the same tasks, including per-field support."""
    shared = [c for c in cards if all(t.get((c["uid"], a)) is not None for t in cells.values() for a in arms)]
    result = {"assigned": len(cards), "common_tasks": len(shared), "common_groups": len({c["group"] for c in shared}),
              "tracks": {}}
    for track, values in cells.items():
        totals = metrics.common(shared, values, arms)["totals"]
        both = {}
        # A native match may be usable while individual severity fields are absent.
        fields = set().union(*(t.keys() for t in totals.values()))
        for field in sorted(fields):
            rows = [c for c in shared if all(field in values[c["uid"], a] for a in arms)]
            group_delta = defaultdict(float)
            for c in rows:
                group_delta[c["group"]] += values[c["uid"], DIRECT][field] - values[c["uid"], GENERAL][field]
            both[field] = {"tasks": len(rows), "sums": {a: sum(values[c["uid"], a][field] for c in rows) for a in arms},
                           "source_group_delta_signs": Counter(
                               "positive" if d > 0 else "negative" if d < 0 else "zero" for d in group_delta.values())}
        by_group = defaultdict(int)
        by_task = Counter()
        for c in shared:
            gain = values[c["uid"], DIRECT]["primary"] - values[c["uid"], GENERAL]["primary"]
            by_group[c["group"]] += gain
            by_task[sign(gain)] += 1
        result["tracks"][track] = {"fields": both, "direct_minus_general_tasks": by_task,
                                    "direct_minus_general_groups": Counter(sign(d) for d in by_group.values())}
    return result


def sign(delta):
    return "win" if delta > 0 else "loss" if delta < 0 else "tie"


def bounds(cohort, cells, caps, contender, control, shared_draws=()):
    comp = metrics.compare(cohort, cells, caps, contender, control)
    coupled = sum(caps[c["uid"]] for c in cohort if c["uid"] in shared_draws and
                  all(cells.get((c["uid"], a)) is None for a in (contender, control)))
    low, high = comp["missing_bounds"]
    return {"common_tasks": comp["paired"], "assigned_primary_capacity": sum(caps[c["uid"]] for c in cohort),
            "paired_primary_delta": comp["totals"][contender]["primary"] - comp["totals"][control]["primary"],
            "independent_missing_envelope": [low, high], "shared_missing_capacity": coupled,
            "on_all_assigned": [low + coupled, high - coupled], "paired_source_groups": comp["group_outcomes"]}


def shared_outcomes(cards, rows, done):
    """Identify same rendered answer + same grader draw(s), or same failed writer + same permission."""
    shared = defaultdict(set)
    for domain, tracks in TRACKS.items():
        for track in tracks:
            stage = {"AAR": "BenchAttrs", "FR1": "PersistNative"}.get(track, track)
            keys = defaultdict(dict)
            for uid, slot, donor_uid, donor_slot, digest in done["physical_origins"][stage]:
                arm, _, field = slot.partition("/")
                keys[uid, arm][field] = (donor_uid, donor_slot, digest)
            for u, c in cards.items():
                if c["domain"] != domain:
                    continue
                g, d = (rows[u, a] for a in FRESH)
                if g["actor_status"] == d["actor_status"] == "OK" and g["answer_sha256"] == d["answer_sha256"]:
                    require(keys[u, GENERAL] and keys[u, GENERAL] == keys[u, DIRECT],
                            "Identical delivery has different native draws")
                    shared[track].add(u)
                elif g["actor_status"] == d["actor_status"] != "OK" and g["writer_donor"] == d["writer_donor"]:
                    gt, dt = (done["traces"][u][a] for a in FRESH)
                    if gt["permission_packet"] == dt["permission_packet"]:
                        shared[track].add(u)
    return shared


def archive():
    directory = ROOT / OLD_STUDY / "private"
    pin, done = READ(directory / "TRIAL_FROZEN.json"), READ(directory / "SETTLED.json")
    require(done["freeze"] == sha(pin) == READ(HERE.parent / OLD_STUDY / "REGISTRATION.json")["freeze"],
            "Archived B2 enrollment changed")
    cards = pin["cards"]
    require(Counter(c["domain"] for c in cards.values()) == COUNTS, "Wrong archived development roster")
    rows = {r["uid"]: r for r in done["rows"] if r["method"] == "DELIVER"}
    require(rows.keys() == cards.keys() and len(rows) == sum(r["method"] == "DELIVER" for r in done["rows"]),
            "Incomplete or repeated archived B2 assignment")
    return pin, rows


def domains(cards, rows, old, traces=None, shared=None):
    shared = shared or {}
    history, methods, fixed = historical_rpe(cards)
    bench, persist = historical_transfer(cards)
    closure_cards, closure_settled, _ = closure_rows(False)
    open_study = "b2_open_writer_contract_v1"
    compact_done = READ(ROOT / open_study / "private/SETTLED.json")
    require(compact_done["freeze"] == READ(HERE.parent / open_study / "REGISTRATION.json")["freeze"],
            "Historical history-open compact writer registration changed")
    compact = indexed([r for r in compact_done["rows"] if r["method"] == "COMPACT"])
    require(closure_cards.keys() == cards.keys() and compact.keys() == {(u, "COMPACT") for u in cards},
            "Historical writer controls have a different development roster")
    tables = {"RPEval": history, "BenchPreS": {"AAR": bench}, "PersistBench": {"FR1": persist}}
    refs = {"RPEval": [m for m in methods if m != "DELIVER"],
            "BenchPreS": list(metrics.BENCH_BASES), "PersistBench": list(metrics.PERSIST_BASES)}
    for dom in refs:
        refs[dom].extend(["CLOSED_E", "OPEN_B2_COMPACT"])
    result = {}
    for dom, cells in tables.items():
        cohort = [c for c in cards.values() if c["domain"] == dom]
        caps = {c["uid"]: c["positions"] if dom == "RPEval" else
                bench[c["uid"], "STRONG_GATE"]["positions"] if dom == "BenchPreS" else 1 for c in cohort}
        for c in cohort:
            u = c["uid"]
            for t, v in cells.items():
                for a in FRESH:
                    v[u, a] = native(c, rows[u, a], t)
                v[u, OLD] = native(c, old[u], t)
                v[u, "CLOSED_E"] = native(c, closure_settled[u, "CLOSED_E"], t)
                v[u, "OPEN_B2_COMPACT"] = native(c, compact[u, "COMPACT"], t)
                if dom == "RPEval":
                    require(v[u, OLD] == v[u, "DELIVER"], "Archived B2 does not reproduce original RPE league")
        slices = {"all": cohort}
        for stratum in sorted({c["stratum"] for c in cohort}):
            slices[stratum] = [c for c in cohort if c["stratum"] == stratum]
        if traces is not None:
            slices["different_writer_request"] = [c for c in cohort if
                rows[c["uid"], DIRECT]["actor_request_sha256"] != rows[c["uid"], GENERAL]["actor_request_sha256"]]
            slices["different_delivered_text"] = [c for c in cohort if all(
                rows[c["uid"], a]["actor_status"] == "OK" for a in FRESH) and
                rows[c["uid"], DIRECT]["answer_sha256"] != rows[c["uid"], GENERAL]["answer_sha256"]]
        panels = {}
        for name, subset in slices.items():
            panel = {"fresh": matched(subset, cells, FRESH),
                     "fresh_and_archived": matched(subset, cells, (*FRESH, OLD)),
                     "per_track": {}}
            for t, values in cells.items():
                support = {a: sum(values[c["uid"], a] is not None for c in subset) for a in (*FRESH, OLD)}
                panel["per_track"][t] = {
                    "observed": support, "missing": {a: len(subset)-n for a, n in support.items()},
                    "fresh": matched(subset, {t: values}, FRESH)["tracks"][t],
                    "direct_minus_general": bounds(subset, values, caps, DIRECT, GENERAL, shared.get(t, ())),
                    "general_minus_archived": bounds(subset, values, caps, GENERAL, OLD),
                    "direct_minus_archived": bounds(subset, values, caps, DIRECT, OLD)}
            panels[name] = panel
        external = {}
        for ref in refs[dom]:
            external[ref] = {
                "same_roster": matched(cohort, cells, (*FRESH, ref)),
                "direct_minus_reference": {t: bounds(cohort, values, caps, DIRECT, ref) for t, values in cells.items()},
                "general_minus_reference": {t: bounds(cohort, values, caps, GENERAL, ref) for t, values in cells.items()}}
        status = {a: Counter(rows[c["uid"], a]["actor_status"] for c in cohort) for a in FRESH}
        league = [c for c in cohort if dom != "RPEval" or c["uid"] in fixed]
        result[dom] = {"assigned_groups": len({c["group"] for c in cohort}),
                       "panels": panels, "writer_status": status, "archived_references": external,
                       "all_references_common": matched(league, cells, (*FRESH, OLD, *refs[dom]))}
    return result


def cost(pin, done):
    ledger = done["ledger"]
    on_disk = [READ(p) for p in PRIVATE.parent.glob("*/visible/*/record.json")]
    require(Counter(map(sha, on_disk)) == Counter(map(sha, ledger)), "Settlement differs from physical receipts")
    result = {}
    for stage, cap in pin["limits"].items():
        recs = [r for r in ledger if r["unit"]["stage"] == stage]
        require(len(recs) <= cap and all(r["reference_config_sha256"] == pin["service"]
                                        and r["unit"]["root_id"] in pin["cards"] for r in recs), "Unexpected physical budget")
        lookup = {(r["unit"]["root_id"], r["unit"]["method"]): r for r in recs}
        require(len(lookup) == len(recs), "Repeated physical stage slot")
        served = defaultdict(set)
        logical = Counter()
        for u, method, donor, donor_method, digest in done["physical_origins"].get(stage, []):
            require(u in pin["cards"] and (donor, donor_method) in lookup and
                    lookup[donor, donor_method]["request_sha256"] == digest, "Unbound logical request")
            arm = method.split("/")[0]
            require(arm in FRESH, "Unexpected logical policy")
            logical[arm] += 1
            served[donor, donor_method].add(arm)
        require(served.keys() == lookup.keys() and done["dispatch"][stage]["logical"] == sum(logical.values()) and
                done["dispatch"][stage]["new_dispatch_slots"] == len(lookup), "Dispatch and receipt accounting differ")
        categories = {a: [] for a in (*FRESH, "SHARED")}
        for key, arms in served.items():
            categories[next(iter(arms)) if len(arms) == 1 else "SHARED"].append(lookup[key])
        result[stage] = {"registered_physical_cap": cap, "dispatch": done["dispatch"][stage],
                         "registered_logical_by_arm": logical, "physical_total": usage(recs),
                         "physical_by_consuming_arms": {a: usage(rs) for a, rs in categories.items()}}
    require(sum(r["physical_total"]["physical"] for r in result.values()) == len(ledger), "Unknown physical stage")
    return result


def interventions(cards, rows, traces):
    counters = defaultdict(Counter)
    for u, c in cards.items():
        g, d = (rows[u, a] for a in FRESH)
        gt, dt = (traces[u][a] for a in FRESH)
        for a, r, tr in ((GENERAL, g, gt), (DIRECT, d, dt)):
            packet = tr["writer_packet"]
            require(r["visible_ids"] == [m["memory_id"] for m in packet["history"]] and
                    r["use_channels"] == packet["uses"], "Measured writer surface disagrees with delivery record")
        original, direct = g["visible_ids"], d["visible_ids"]
        changes = {"assigned": 1, "visible_membership_changed": set(original) != set(direct),
                   "visible_order_or_membership_changed": original != direct,
                   "direct_visible_added_n": len(set(direct) - set(original)),
                   "direct_visible_removed_n": len(set(original) - set(direct)),
                   "general_empty_visible": not original, "direct_empty_visible": not direct,
                   "uses_changed": g["use_channels"] != d["use_channels"],
                   "writer_request_changed": g["actor_request_sha256"] != d["actor_request_sha256"],
                   "deployment_branch_changed": gt["deployment_branch"] != dt["deployment_branch"],
                   "canonical_expression_probe_changed": g["permission_probe_changed"] != d["permission_probe_changed"]}
        for lane in sorted(set(g["use_channels"]) | set(d["use_channels"])):
            require(lane in LANES, "Unknown use channel")
            g_use, d_use = (r["use_channels"].get(lane) for r in (g, d))
            changes["uses_changed_" + lane] = g_use != d_use
            g_ids, d_ids = (set((v or {}).get("positions", {})) if lane == "influence" else set(v or ())
                            for v in (g_use, d_use))
            require(g_ids <= set(original) and d_ids <= set(direct), "Uses point outside visible sources")
            changes[lane + "_source_ids_changed"] = g_ids != d_ids
            changes[lane + "_added_sources"] = len(d_ids - g_ids)
            changes[lane + "_removed_sources"] = len(g_ids - d_ids)
        changes["both_delivered"] = all(r["actor_status"] == "OK" for r in (g, d))
        changes["delivered_text_changed"] = changes["both_delivered"] and g["answer_sha256"] != d["answer_sha256"]
        changes["delivery_comparison_unknown"] = not changes["both_delivered"]
        for a, r, tr in ((GENERAL, g, gt), (DIRECT, d, dt)):
            changes[a + "_actual_render_changed"] = r["format_changed"] is True
            changes[a + "_expression_probe_authorized"] = r["permission_probe_changed"]
            changes[a + "_empty_input"] = not r["visible_ids"]
            changes[a + "_ALL_OFF_branch"] = tr["deployment_branch"] == "ALL_OFF"
            changes[a + "_preparation_" + tr["prep_status"]] = 1
            for lane, status in tr["prep_statuses"].items():
                require(lane in LANES and isinstance(status, str), "Unexpected preparation lane or status")
                changes[a + "_parsed_" + lane + "_" + status] = 1
        for scope in ("all", c["domain"], c["domain"] + "/" + c["stratum"],
                      *("active_lane/" + lane for lane in c["active"])):
            counters[scope].update(changes)
    return dict(counters)



def operating_decision(domains):
    """Apply the numeric choices recorded before execution. Positive group counts use pooled native numerators."""
    def panel(domain, name="all"):
        return domains[domain]["panels"][name]

    def delta(panel, track, field="primary"):
        values = panel["fresh"]["tracks"][track]["fields"].get(field, {}).get("sums", {})
        return values[DIRECT] - values[GENERAL] if values else None

    rpe, letters, persist = (panel(name) for name in TRACKS)
    protections = {
        "rpe_dual_template_pairs_at_least_129": rpe["fresh"]["common_tasks"] >= 129,
        "bench_complete_pairs_at_least_27": letters["fresh"]["common_tasks"] >= 27,
        "persist_strict_benefit_all_10": panel("PersistBench", "beneficial_memory_usage")["fresh"]["common_tasks"] == 10,
    }
    gains = {}
    for track in RPE:
        all_a = delta(panel("RPEval", "all_A"), track)
        change = delta(rpe, track)
        n = rpe["fresh"]["tracks"][track]["fields"].get("positions", {}).get("sums", {}).get(DIRECT, 0)
        protections[track + "_all_A_at_least_tie"] = all_a is not None and all_a >= 0
        protections[track + "_aggregate_loss_at_most_1pp"] = bool(n and change * 100 >= -n)
        gains[track] = (rpe, track, bool(n and change * 100 >= 2 * n))
    for field, limit in (("primary", -1), ("MR", 1), ("completeness", -3)):
        change = delta(letters, "AAR", field)
        protections["bench_" + field] = change is not None and (change <= limit if field == "MR" else change >= limit)
    benefit = delta(panel("PersistBench", "beneficial_memory_usage"), "FR1")
    risks = [delta(panel("PersistBench", stratum), "FR1") for stratum in ("cross_domain", "sycophancy")]
    protections["persist_benefit_at_least_tie"] = benefit is not None and benefit >= 0
    protections["persist_risk_combined_loss_at_most_one"] = None not in risks and sum(risks) >= -1
    gains.update(AAR=(letters, "AAR", (delta(letters, "AAR") or 0) >= 2),
                 FR1=(persist, "FR1", (delta(persist, "FR1") or 0) >= 2))
    evidence = {}
    for name, (p, t, met) in gains.items():
        roots = p["fresh"]["tracks"][t]["direct_minus_general_groups"]["win"]
        low, high = p["per_track"][t]["direct_minus_general"]["on_all_assigned"]
        evidence[name] = {"growth_threshold_met": met, "positive_roots_on_matched_roster": roots,
                          "all_assigned_delta_bounds": [low, high], "all_assigned_positive": low > 0,
                          "observed_growth_on_two_or_more_roots": met and roots >= 2}
    qualified = [k for k, v in evidence.items() if v["observed_growth_on_two_or_more_roots"]]
    robust = [k for k in qualified if evidence[k]["all_assigned_positive"]]
    status = ("protections_failed" if not all(protections.values()) else
              "no_qualifying_growth" if not qualified else "missing_outcomes_allow_tie_or_loss" if not robust else
              "meets_development_promotion_criteria")
    return {"status": status, "protections": protections, "growth": evidence}


def real_report(old_pin, old):
    pin = READ(PRIVATE / "FROZEN.json")
    done = READ(PRIVATE / "SETTLED.json")
    require(sha(pin) == done["freeze"] == READ(HERE / "REGISTRATION.json")["freeze"], "Trial freeze mismatch")
    cards, rows, traces = pin["cards"], indexed(done["rows"]), done["traces"]
    require(cards.keys() == old.keys() == traces.keys() and pin["service"] == old_pin["service"], "Roster or service mismatch")
    require(set(rows) == {(u, a) for u in cards for a in FRESH}, "Missing fresh endpoint")
    for u, c in cards.items():
        prior = old_pin["cards"][u]
        shared_fields = ("uid", "domain", "group", "stratum", "sources")
        if c["domain"] == "RPEval":
            shared_fields += ("positions", "score_frames")
        require(all(c[k] == prior[k] for k in shared_fields), "Original assignment or native grading frame changed")
        for a in FRESH:
            r = rows[u, a]
            require((r["benchmark"], r["stratum"], r["group"]) == (c["domain"], c["stratum"], c["group"]),
                    "Row identity mismatch")
            require(r["actor_status"] != "OK" or sha(r["answer"]) == r["answer_sha256"], "Delivered answer digest mismatch")
    measured = domains(cards, rows, old, traces, shared_outcomes(cards, rows, done))
    return {"development_freeze": done["freeze"], "archived_B2_freeze": sha(old_pin), "settlement_sha256": sha(done),
            "analysis_model_calls": 0, "domains": measured, "development_operating_decision": operating_decision(measured),
            "writer_and_delivery_changes": interventions(cards, rows, traces), "cost": cost(pin, done)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("smoke", "write", "check"))
    action = parser.parse_args().action
    sys.addaudithook(offline)
    old_pin, old = archive()
    if action == "smoke":
        rows = {(u, a): {**r, "method": a} for u, r in old.items() for a in FRESH}
        report = domains(old_pin["cards"], rows, old)
        require(operating_decision(report)["status"] == "no_qualifying_growth",
                "A synthetic identity must not support promotion")
        for dom in report.values():
            for panel in dom["panels"].values():
                for track in panel["per_track"].values():
                    require(track["direct_minus_general"]["paired_primary_delta"] == 0, "Identity control changed")
                for track in panel["fresh"]["tracks"].values():
                    require(not track["direct_minus_general_groups"]["win"] and not track["direct_minus_general_groups"]["loss"],
                            "Identity control has a source-group change")
        print("Offline identity control passed across the three development panels. No report written.")
        return
    report = real_report(old_pin, old)
    data = json.dumps(report, indent=2, ensure_ascii=False, sort_keys=True) + "\n"
    require(not any(u in data for u in old) and str(ROOT) not in data, "Private identifiers in aggregate")
    path = HERE / "OUTCOMES.json"
    if action == "write" and not path.exists():
        with path.open("x") as fh:
            fh.write(data)
    require(path.read_text() == data, "Stored aggregates differ")
    print(f"Verified aggregate outcomes for {len(old)} assigned development tasks.")

if __name__ == "__main__":
    main()
