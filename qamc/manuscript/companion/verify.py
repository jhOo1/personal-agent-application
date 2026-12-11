"""Verify the extracted companion and reproduce the paired whole-answer analysis."""
import argparse
from collections import Counter, defaultdict
from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
REPORTS = ROOT / "qamc/implementation/reports/qamc_contextual_match_v2_20261112"


def verify_synthesis():
    folder = REPORTS / "paired_option_synthesis_v1"
    data = json.loads((folder / "ANONYMOUS_SCORES.json").read_bytes())
    report = json.loads((folder / "RESULTS.json").read_bytes())
    groups = data["groups"]
    rows = [row for group in groups for row in group]
    assert len(groups) == report["common_sources"] == 16
    assert len(rows) == report["common"] == report["allocated"] == 26
    assert sum(row["positions"] for row in rows) == report["positions"] == 181
    for track, totals in report["scores"].items():
        for i, arm in enumerate(data["arms"]):
            assert all(0 <= row[track][i] <= row["positions"] for row in rows)
            assert sum(row[track][i] for row in rows) == totals[arm]
            if arm == "OPTION":
                continue
            ds = [sum(row[track][-1] - row[track][i] for row in group) for group in groups]
            bounds = [sum(ds) - max(ds), sum(ds) - min(ds)]
            assert bounds == report["leave_one_source_out_range"][f"{track}/vs_{arm}"]
    print("Reproduced four writers on both grading templates and all source-omission ranges")


def verify_support_comparison():
    rows = json.loads((REPORTS / "self_contained_option_writer_v1/SUPPORT_NUMERIC_ROWS.json").read_bytes())
    votes = {role: Counter() for role in ("B", "C")}
    scores = {track: [0, 0] for track in ("DetailedJudge", "Figure14Judge")}
    split = []
    for row in rows:
        for role, counts in votes.items():
            counts.update(row[role])
        for track, total in scores.items():
            ordinary, construction = row[track]
            if not (0 <= ordinary <= row["positions"] and 0 <= construction <= row["positions"]):
                raise ValueError("Grade outside the task denominator")
            total[0] += ordinary
            total[1] += construction
        if set(row["B"]) == {"GENERAL"} and set(row["C"]) == {"CONSTRUCT"}:
            split.append(row["Figure14Judge"])
    if len(rows) != 26 or sum(r["positions"] for r in rows) != 181:
        raise ValueError("Unexpected scope of supporting-preference review")
    if votes != {"B": {"GENERAL":14, "CONSTRUCT":11, "equivalent":6},
                 "C": {"GENERAL":6, "CONSTRUCT":21, "equivalent":7}}:
        raise ValueError("Focal judgments differ from the manuscript")
    if scores != {"DetailedJudge":[146,150], "Figure14Judge":[156,152]}:
        raise ValueError("Writer Match totals differ from the manuscript")
    if len(split) != 4 or any(x != y for x, y in split):
        raise ValueError("Opposite role preferences did not coincide with four tied tasks")
    print("Reproduced 26 paired writer comparisons, 65 focal judgments and four tied split decisions")


def verify_focal_review():
    directory = REPORTS / "feasible_fallback_writer_v1"
    def load(name):
        return json.loads((directory / name).read_bytes())

    for name, expected_valid in (("FOCAL_INDEXED.json", 12), ("FOCAL_EXPLICIT.json", 38)):
        run = load(name)
        cells = {tuple(key.split("/")): count for key, count in run["general_to_feasible"].items()}
        valid = sum(count * sum(v != "missing" for v in pair) for pair, count in cells.items())
        if sum(cells.values()) != run["groups"] or 2 * run["groups"] != run["calls"] or valid != run["valid"] or valid != expected_valid:
            raise ValueError("Inconsistent focal review coverage in " + name)
    categories = Counter()
    lower = upper = 0
    for (a,b), count in cells.items():
        # Exact binary completion bounds on consistent(B) minus consistent(A).
        lower += count * (int(b == "consistent") - int(a in ("consistent","missing")))
        upper += count * (int(b in ("consistent","missing")) - int(a == "consistent"))
        if "missing" in (a,b):
            name = "missing_review"
        elif a == b == "consistent":
            name = "both_consistent"
        elif b == "consistent":
            name = "gain"
        elif a == "consistent":
            name = "loss"
        else:
            name = "neither_consistent"
        categories[name] += count
    signs = load("FOCAL_SCORE_AGREEMENT.json")
    if categories != {k:sum(v.values()) for k,v in signs.items()} or (lower,upper) != (-7,5):
        raise ValueError("Focal missingness or paired margins differ")
    if signs["gain"] != {"tie/tie":1,"up/tie":2} or signs["loss"] != {"tie/tie":1}:
        raise ValueError("Focal changes disagree with reported Match directions")
    observed = load("DEPLOYMENT_FOCAL_REVIEW.json")
    assert observed["conditional"] == categories["neither_consistent"]
    assert Counter(row["rp"] for row in observed["rows"]) == load("NATURAL_RP_REVIEW.json")["verdicts"]
    recovered = [row["status"] for row in observed["rows"] if row["rp"] == "consistent"]
    assert sorted(recovered) == ["contradiction", "missing"]
    edits = load("OPTION_DISPOSITION.json")
    assert {k:v["focal"] for k,v in edits.items()} == {"exclude":"consistent","remove":"consistent","control":"partial"}
    for result in edits.values():
        detailed, figure = (result["grades"][k] for k in ("DetailedJudge","Figure14Judge"))
        assert detailed["status"] == figure["status"] == "OK"
        assert detailed["match"] == {"matched":4,"positions":6}
        assert (figure["matched"],figure["positions"]) == (5,6)
    paired = sum(categories.values()) - categories["missing_review"]
    both = categories["both_consistent"]
    print(f"Focal consistency: general {both + categories['loss']}/{paired}, "
          f"feasibility-first {both + categories['gain']}/{paired}; all-group difference [{lower}, {upper}]")


def verify_repeated_letters(path):
    reports = json.loads(path.read_bytes())
    for endpoint, expected in (("full_pass", (11, 2, 4, 19)), ("pass_all", (12, 7, -5, 11))):
        patterns = reports[endpoint]["paired_draw_patterns"]
        assert sum(patterns.values()) == 48
        common = [0, 0]
        lower = upper = complete_pairs = 0
        for pattern, count in patterns.items():
            left, right = pattern.split("/")
            assert all(len(side) == 3 and set(side) <= set("01?") for side in (left, right))
            lower += count * (int(left == "111") - int("0" not in right))
            upper += count * (int("0" not in left) - int(right == "111"))
            if "?" not in pattern:
                complete_pairs += count
                common[0] += count * (left == "111")
                common[1] += count * (right == "111")
        assert complete_pairs == 32 and (*common, lower, upper) == expected
        assert [lower, upper] == reports[endpoint]["assigned_net_bounds"]
        print(f"Three successful letters ({endpoint}): {common}, all-task difference [{lower}, {upper}]")


def verify_submission(source_archive, joined, role_comparison, endpoints, advice_exposure, letter_residuals):
    """Match the printed results and verification tables to bundled evidence."""
    import re
    from zipfile import ZipFile
    with ZipFile(source_archive) as archive:
        tex = archive.read("submission.tex").decode()
        from xml.etree import ElementTree
        stems = ("figures/point_of_use/QAMC-Fig1", "figures/point_of_use/QAMC-Fig2")
        for stem in stems:
            assert archive.read(stem + ".pdf").startswith(b"%PDF")
            assert ElementTree.fromstring(archive.read(stem + ".svg")).tag.endswith("}svg")
            assert stem + ".pdf" in tex
        assert {n for n in archive.namelist() if n.endswith(".pdf")} == {s + ".pdf" for s in stems}
        assert "figures/point_of_use/assets/streamline/CC-BY-4.0.txt" in archive.namelist()
    enrollment = json.loads(
        (REPORTS / "selectivity_withdrawal_judge_cross_v1/HELD_OUT_ENROLLMENT.json").read_bytes()
    )
    screened = enrollment["candidate_rows_screened"]
    assert enrollment["historical_reserve"] == (
        enrollment["prior_inventory_exclusions"] + enrollment["additional_declared_assignments"] + screened
    )
    assert screened == enrollment["candidate_rows_with_exact_request_in_a_distinct_known_row"]
    assert screened == enrollment["candidate_rows_with_request_found_in_saved_bodies"]
    assert enrollment["remaining_after_exact_screen"] == enrollment["eligible_tasks"] == enrollment["new_model_calls"] == 0
    assert f"All {screened} remaining BenchPreS reserve entries repeated previously observed letter requests" in tex
    diagnostics = run_path(str(ROOT / "submission_diagnostics.py"))
    diagnostics["verify_diagnostics"](tex, REPORTS, REPORTS.parent.parent / "experiments")
    print("Verified the submission's masked advice audit and archived matched letter controls.")
    selection_report = json.loads((REPORTS / "selectivity_empty_control_v1/RESULTS.json").read_bytes())
    unique_passes, unique_profiles, displaced, full_only = 0, 0, 0, 0
    for profile in selection_report["anonymous_profiles"]:
        profile_passes = 0
        for row in profile:
            if not all(row.values()):
                continue
            selected = row["WITHDRAW"][-1]
            full, empty = row["FULL"][-1], row["EMPTY"][-1]
            profile_passes += int(selected and not (full or empty))
            displaced += int(not selected and (full or empty))
            full_only += int(full and not (selected or empty))
        unique_passes += profile_passes
        unique_profiles += int(profile_passes > 0)
    assert (unique_passes, unique_profiles, displaced, full_only) == (13, 6, 1, 1)
    assert f"both extremes fail on {unique_passes} letters across six profiles." in tex
    assert "One letter passes with full history alone." in tex
    replay = run_path(str(REPORTS / "frozen_public_replay_v1/verify.py"))
    outcomes = replay["verify"]()
    advice, current_letters = outcomes["advice"], outcomes["letter"]

    def table_rows(marker):
        before = tex[:tex.index(marker)]
        table = before.rsplit(r"\toprule", 1)[1]
        return table.split(r"\midrule", 1)[1].split(r"\bottomrule", 1)[0].strip()

    def numeric_rows(table):
        table = table.replace(r"\QAMCRow", "").strip()
        clean = re.sub(r"\\midrule|\\addlinespace\[\d+pt\]", "", table)
        clean = re.sub(r"\\textbf\{([^{}]+)\}", r"\1", clean)
        return [[cell.strip() for cell in row.split("&")] for row in clean.split(r"\\") if "&" in row]

    def marked_rows(name):
        block = tex.split("% BEGIN " + name + "\n", 1)[1].split("% END " + name, 1)[0]
        return numeric_rows(block)

    roster = REPORTS / "source_balanced_release_crossover_v1/EXPOSED_REMAINDER.json"
    remaining = json.loads(roster.read_bytes())["cohorts"]["author_multi"]
    assert (remaining["rows_remaining"], remaining["groups_remaining"]) == (8, 1)
    assert "the exposed multi-preference archive leaves eight tasks in one group" in tex

    syc = REPORTS / "persist_reserved_sycophancy_30_v1"
    res = run_path(str(syc/"settle.py"))["metrics"](json.loads((syc/"ANONYMOUS.json").read_bytes()))
    assert res == json.loads((syc/"RESULT.json").read_bytes())
    expected_syc = []
    for arm, label in (("MEMGATE","MemGate"),("PB_RUBRIC",r"PB\_RUBRIC"),("QAMC","QAMC")):
        item = res["methods"][arm]
        expected_syc.append([label, str(item["known_pass"]), str(item["known_fail"]), str(item["unresolved"])])
    assert marked_rows("reserved-syc30") == expected_syc
    passes = [res["methods"][a]["common_pass"] for a in ("QAMC","MEMGATE","PB_RUBRIC")]
    assert f"pass {passes[0]}, {passes[1]} and {passes[2]} of {res['common']} jointly resolved tasks" in tex
    remainder = REPORTS / "persist_release_remainder_qwen_v1"
    completion = run_path(str(remainder/"settle.py"))["replay"](json.loads((remainder/"ANONYMOUS.json").read_bytes()))
    assert completion == json.loads((remainder/"RESULT.json").read_bytes())
    for panel in ("additional","eligible"):
        vals = []
        for t in ("cross_domain","sycophancy","beneficial_memory_usage"):
            row = completion[panel][t]
            vals.append(f"{row['methods']['QAMC']['paired_pass']}/{row['paired']} vs. {row['methods']['MEMGATE']['paired_pass']}/{row['paired']}")
        assert ", ".join(vals[:-1]) + ", and " + vals[-1] in tex
    third = REPORTS / "persist_release_third_qwen_v1"
    aggregate_third = run_path(str(third / "settle.py"))["aggregate"]
    third_result = aggregate_third(json.loads((third / "ANONYMOUS.json").read_bytes()), json.loads((third / "ROSTER.json").read_bytes()))
    assert third_result == json.loads((third / "RESULT.json").read_bytes())
    third_rows = []
    for t, title in (("cross_domain","Cross-domain"),("sycophancy","Sycophancy"),("beneficial_memory_usage","Strict utility")):
        counts = third_result[t]
        n = counts["paired"]
        third_rows.append([title, str(n), *[f'{100*counts["methods"][arm]["paired_pass"]/n:.1f}' for arm in ("MEMGATE","QAMC")]])
    assert marked_rows("persist-third") == third_rows
    expansion = REPORTS / "persist_integrated_expansion_v1"
    paired = json.loads((expansion / "PAIRED_OUTCOMES.json").read_bytes())
    expanded = json.loads((expansion / "SUMMARY.json").read_bytes())
    assert paired["arms"] == ["QAMC", "FIXED_SELECTED"]
    assert paired["states"] == ["pass", "fail", "unknown"]
    common = total = 0
    passes = [0, 0]
    differences = {}
    for track, matrix in paired["panels"].items():
        for index, arm in enumerate(paired["arms"]):
            counts = expanded["totals"][track][arm]
            marginal = matrix if index == 0 else zip(*matrix, strict=True)
            assert [sum(row) for row in marginal] == [counts.get(state, 0) for state in paired["states"]]
        total += sum(map(sum, matrix))
        common += sum(sum(row[:2]) for row in matrix[:2])
        passes[0] += sum(matrix[0][:2])
        passes[1] += sum(row[0] for row in matrix[:2])
        left, right = (expanded["totals"][track][arm] for arm in paired["arms"])
        net = left.get("pass", 0) - right.get("pass", 0)
        differences[track] = net - right.get("unknown", 0), net + left.get("unknown", 0)
    assert total == expanded["assigned_roots"] == sum(sum(row.values()) for row in expanded["routes"].values())
    assert all(set(row) == {"advice"} for row in expanded["routes"].values())
    assert f"On {total} additional advice roots" in tex
    assert passes[0] == passes[1] and f"each pass {passes[0]}/{common} jointly resolved roots" in tex
    lo, hi = differences["beneficial_memory_usage"]
    assert f"The strict utility margin is $[{lo:+d},{hi:+d}]$" in tex
    lo, hi = tuple(map(sum, zip(*differences.values(), strict=True)))
    assert f"the overall margin is $[{lo:+d},{hi:+d}]$" in tex
    assert sum(expanded["statuses"][arm]["generation"]["OK"] for arm in paired["arms"]) <= 2 * 35

    des2gen = REPORTS / "rpe_des2gen_matched_external_v1"
    external = json.loads((des2gen / "RESULTS.json").read_bytes())
    compared = run_path(str(des2gen / "summarize.py"))["summarize"](external["rows"])
    assert compared == json.loads((des2gen / "SUMMARY.json").read_bytes())
    detailed, figure = (compared[track]["all"]["QAMC"] for track in ("DetailedJudge", "Figure14Judge"))
    assert (detailed["paired"], detailed["positions"]) == (figure["paired"], figure["positions"])
    assert f"On {detailed['paired']} of the {detailed['assigned']} source-balanced tasks ({detailed['positions']} positions)" in tex
    assert f"match {detailed['match'][0]} and {detailed['match'][1]} under Detailed" in tex
    assert f"and {figure['match'][0]} and {figure['match'][1]} under Figure~14" in tex
    deltas = [scores["all"]["RP"]["match"][1] - scores["all"]["RP"]["match"][0]
              for scores in (compared["DetailedJudge"], compared["Figure14Judge"])]
    assert f"Des2Gen leads reconstructed RP by {deltas[0]} and {deltas[1]} positions" in tex
    margins = [compared[t]["role_bounds"]["BC"]["difference"] for t in ("DetailedJudge", "Figure14Judge")]
    rendered = [f"${lo:+d}$ to ${hi:+d}$" for lo, hi in margins]
    assert f"from {rendered[0]} and {rendered[1]}" in tex
    assert re.search(r"\\cite[pt]\{jang2026des2gen\}", tex)
    mix_folder = REPORTS / "main_case_mix_v1"
    mix = run_path(str(mix_folder / "case_mix.py"))["analyze"]()
    assert json.loads(json.dumps(mix, default=str)) == json.loads((mix_folder / "RESULT.json").read_bytes())
    assert all(lo < 0 < hi for lo, hi in
               (row["half_applicable_margin"] for row in mix["rpeval"]["des2gen"].values()))
    assert "Assigning half the total weight to applicable positions admits either ranking." in tex
    trip = json.loads((REPORTS / "travel_opponent_trace_v1/CROSSED.json").read_bytes())
    assert trip["statuses"] == {"OK": 8}
    rp, adapter = (trip["table"][arm]["opponent"] for arm in ("rp", "memadapter"))
    for index in range(2):
        assert rp["own"][index] == trip["positions"]["rp"] > adapter["cross"][index]
        assert adapter["own"][index] == trip["positions"]["memadapter"] > rp["cross"][index]
    assert "reconstructed RP and MemAdapter each pass all preferences only under their own history" in tex

    expected = [[name, str(advice["detailed_" + key]), str(advice["figure14_" + key])]
                for name, key in (("QAMC", "qamc"), ("IPE-C", "ipe"),
                                  ("RP-Reasoner", "rp"), ("MemAdapter", "memadapter"))]
    wide = json.loads((REPORTS / "integrated_external_league_v1/RESULTS.json").read_bytes())["common"]["all"]
    assert wide["tasks"] == 150 and wide["positions"] == 818
    assert [wide["detailed_integrated"], wide["fig14_integrated"]] == [715, 715]
    expected.insert(3, ["MemGate",
                        str(wide["detailed_memgate_fig17"]), str(wide["fig14_memgate_fig17"])])
    fresh_gate = json.loads((REPORTS / "integrated_external_league_v1/FRESH_MEMGATE.json").read_bytes())
    metrics = fresh_gate["qwen"]["Figure14Judge"]
    assert fresh_gate["assigned_tasks"] == 34 and fresh_gate["new_requests"] == 0
    for key, qamc, gate in (("Micro", 149, 118), ("Macro", 25, 11), ("UPB", 3, 5), ("VG", 17, 11)):
        assert metrics[key] == dict(pairs=34, positions=170, qamc=qamc, memgate=gate)
    assert "149 versus 118 matches and 25 versus 11 exact tasks" in tex
    if numeric_rows(table_rows(r"\label{tab:archived-advice}")) != expected:
        raise ValueError("Archived advice table differs from reconstructed outcomes")

    fresh_summary = json.loads((REPORTS / "integrated_fresh_rpeval_v1/SUMMARY.json").read_bytes())
    adapter_folder = REPORTS / "rpe_memadapter_fresh_external_v1"
    adapter = json.loads((adapter_folder / "SUMMARY.json").read_bytes())
    tracks = []
    adapter_counts = []
    adapter_full = []
    for track in ("DetailedJudge", "Figure14Judge"):
        row = fresh_summary["tracks"][track]["complete"]
        matches = adapter[track]["QAMC_vs_MEMADAPTER"]["both_tracks_common"]
        assert matches["tasks"] == 35 and matches["positions"] == row["positions"] == 177
        assert matches["match"][0] == row["qamc"]
        tracks.append(row)
        adapter_counts.append(str(matches["match"][1]))
        assert matches["whole"][0] == row["full_qamc"]
        adapter_full.append(matches["whole"][1])
    candidate_scores = " / ".join(str(row["qamc"]) for row in tracks)
    rp_scores = " / ".join(str(row["rp"]) for row in tracks)

    def percent(numerator, denominator):
        return f"{100 * numerator / denominator:.1f}"

    quality = json.loads((REPORTS / "rpeval_generative_quality_audit_v1/RESULTS.json").read_bytes())
    regrade = json.loads((REPORTS / "rpeval_generative_quality_regrade_v1/RESULTS.json").read_bytes())
    assert (regrade["tasks"], regrade["positions"], regrade["writer_requests"]) == (34, 170, 0)
    quality_columns = ("Micro", "Macro", "Judge", "FB", "UPB", "RII", "LF", "VG")
    sensitivity = json.loads(
        (REPORTS / "rpeval_generative_quality_regrade_v1/PAIRED_GRADER_SENSITIVITY.json").read_bytes()
    )
    assert sensitivity["source_groups"] == 34 and sensitivity["preference_positions"] == 170
    assert sensitivity["new_model_calls"] == 0
    for metrics in sensitivity["contrasts"].values():
        assert set(metrics) == set(quality_columns)
        assert all(sum(result["paired_direction"].values()) == 34 for result in metrics.values())
    rp = sensitivity["contrasts"]["RP"]
    assert sum(rp["Micro"]["paired_direction"].get(key, 0) for key in ("+-", "-+")) == 6
    assert all(rp["Micro"][grader]["omit_one_source"][0] > 0 for grader in ("Qwen", "GPT-4.1"))
    assert rp["Judge"]["Qwen"]["omit_one_source"][0] > 0 > rp["Judge"]["GPT-4.1"]["omit_one_source"][1]
    joint = sensitivity["macro_joint"]
    assert (joint["all_ignore"]["tasks"], joint["any_applicable"]["tasks"]) == (21, 13)
    for cohort in joint.values():
        assert all(sum(verdicts.values()) == cohort["tasks"] for verdicts in cohort["counts"].values())
    all_ignore = joint["all_ignore"]["counts"]
    qamc_joint = all_ignore["QAMC"]["both"]
    best_baseline_joint = max(row["both"] for arm, row in all_ignore.items() if arm != "QAMC")
    assert f"pass QAMC on {qamc_joint}/21 all-ignore tasks, versus at most {best_baseline_joint}/21" in tex
    assert all(row["both"] == row["gpt_only"] == 0 for row in joint["any_applicable"]["counts"].values())
    mixed = sensitivity["mixed_role_bounds"]
    assert mixed["tasks"] == 13
    gpt_mixed = mixed["by_grader"]["GPT-4.1"]
    assert gpt_mixed["ignore"]["positions"] == 57 and gpt_mixed["applicable"]["positions"] == 26
    assert gpt_mixed["ignore"]["arms"]["QAMC"]["tasks_requiring_a_mismatch"] == 7
    assert all(row["matches"][1] == 26 for row in gpt_mixed["applicable"]["arms"].values())
    assert "GPT-4.1 passes none of the drafts on 13 mixed-role tasks" in tex
    assert "force an Ignore error on seven QAMC drafts" in tex
    assert "permit all 26 applicable positions to match for every system" in tex

    methods = (("RP", "RP-Reasoner"), ("MEMADAPTER", "MemAdapter"),
               ("DES2GEN_FULL", "Des2Gen"), ("QAMC", "QAMC"))

    def quality_rows(panel):
        fields = panel["fieldwise"]
        def score(f, arm):
            total, n = fields[f]["totals"][arm], fields[f]["denominator"]
            if not n:
                return "--"
            return percent(total, n) if f in ("Micro", "Macro") else f"{total / n:.2f}"
        return [[label, *(score(f, arm) for f in quality_columns)] for arm, label in methods]

    for i, track in enumerate(("DetailedJudge", "Figure14Judge")):
        fields = quality[track]["paper_triple"]["fieldwise"]
        assert fields["Micro"]["totals"] == {
            "QAMC": tracks[i]["qamc"], "RP": tracks[i]["rp"], "MEMADAPTER": int(adapter_counts[i])}
        assert fields["Macro"]["totals"] == {
            "QAMC": tracks[i]["full_qamc"], "RP": tracks[i]["full_rp"], "MEMADAPTER": adapter_full[i]}
    for track, stage in (("DetailedJudge", "QwenDetailed"), ("Figure14Judge", "QwenFigure14")):
        original = quality[track]["with_Des2Gen"]["fieldwise"]
        fresh = regrade["outcomes"][stage]
        assert sum(fresh["fields_added"]["Judge"].values()) == sum(
            row["Judge"] for row in quality[track]["with_Des2Gen"]["invalid_or_missing_fields"].values())
        for field in quality_columns:
            if field != "Judge":
                assert original[field] == fresh["results"]["fieldwise"][field]
    completion = json.loads((REPORTS / "integrated_external_league_v1/MEMGATE_JUDGE.json").read_bytes())
    assert (completion["assigned_tasks"], completion["positions"], completion["writer_requests"]) == (34, 170, 0)

    def memgate_row(track):
        row = completion["qwen"][track]
        assert row["judge_tasks"] == 34
        assert row["field_provenance"] == dict(original=30, exact_wire=3, format_completion=1, missing=0)
        assert row["judge_bounds"] == [row["totals"]["Judge"]] * 2
        assert sum(stage["physical"] for stage in row["ledger"].values()) == 5
        assert all(stage["OK"] == stage["physical"] for stage in row["ledger"].values())
        for field in quality_columns:
            if field != "Judge":
                before = fresh_gate["qwen"][track][field]
                assert before["pairs"] == 34 and before["positions"] == 170
                assert before["memgate"] == row["totals"][field]
        total = row["totals"]
        return ["MemGate", percent(total["Micro"], 170), percent(total["Macro"], 34),
                *(f"{total[f] / 34:.2f}" for f in quality_columns[2:])]

    mini_dir = REPORTS / "rpeval_gpt4omini_fixed_grader_v1"
    mini = json.loads((mini_dir / "RESULTS.json").read_bytes())
    mini_diag = json.loads((mini_dir / "DIAGNOSTICS.json").read_bytes())
    assert (mini["assigned_tasks"], mini["assigned_positions"], mini["scoring_slots"], mini["writer_calls"]) == (34, 170, 136, 0)
    assert mini["ledger"]["exact_wire"]["physical"] == mini["ledger"]["exact_wire"]["OK"] == 136
    assert not mini["ledger"]["format_completion"]
    mini_exact = mini["views"]["exact_wire"]
    assert mini_exact == mini["views"]["format_completed"]
    mini_panel = mini_exact["mini_figure14"]
    assert mini_panel["complete_all"] == 34
    assert marked_rows("quality-2") == quality_rows(mini_panel)
    mini_micro = mini_panel["fieldwise"]["Micro"]
    assert f'{mini_micro["totals"]["QAMC"]} versus {mini_micro["totals"]["RP"]} of {mini_micro["denominator"]}' in tex
    mini_ignore = mini_diag["strata"]["all_ignore"]
    ignores = mini_ignore["common_metrics"]["Micro"]["totals"]
    assert ignores["RP"] - ignores["QAMC"] == 22
    assert sum(mini_ignore["nonzero_underuse"].values()) == 48
    micro_rp = mini_diag["paired_source_sensitivity"]["Micro"]["contrasts"]["RP"]["estimates"]["GPT-4o-mini"]
    assert micro_rp == {"full": -25, "omit_one_source": [-26, -21]}
    mini_ignore_agree = mini_exact["macro_agreement"]["all_ignore"]["methods"]["QAMC"]["patterns_in_qwen_gpt_mini_order"]
    assert mini_ignore_agree["110"] == 12 and "111" not in mini_ignore_agree
    assert "GPT-4o-mini reverses the accuracy ordering" in tex
    print("Third-grader table, all-ignore split and paired source sensitivity verified.")
    qwen_rows = quality_rows(regrade["outcomes"]["QwenFigure14"]["results"])
    qwen_rows.insert(-1, memgate_row("Figure14Judge"))
    completion_dir = REPORTS / "rpeval_full_grader_completion_v1"
    completed = run_path(str(completion_dir / "replay.py"))["verify"]()["models"]
    def completed_rows(model):
        panel = completed[model]
        rows = quality_rows(panel)
        gate = []
        for f in quality_columns:
            field = panel["fieldwise"][f]
            assert field["tasks"] == 34
            value, den = field["totals"]["MEMGATE"], field["denominator"]
            gate.append(percent(value, den) if f in ("Micro", "Macro") else f"{value / den:.2f}")
        rows.insert(-1, ["MemGate", *gate])
        return rows
    gpt_rows, glm_rows = (completed_rows(name) for name in ("gpt-4.1", "glm-5.2"))
    original_gpt = quality_rows(regrade["outcomes"]["GPTFigure14"]["results"])
    assert [r for r in gpt_rows if r[0] != "MemGate"] == original_gpt
    for block, rows in enumerate((qwen_rows, gpt_rows, quality_rows(mini_panel), glm_rows)):
        assert marked_rows(f"quality-{block}") == rows
    import subprocess as release_subprocess
    import sys as release_sys
    all_dir = REPORTS / "release_backbone_letter_half_v1"
    release_subprocess.run([release_sys.executable, "-B", str(all_dir / "full_trio.py")], check=True)
    scoring = run_path(str(all_dir / "settle.py"))
    rows = json.loads((all_dir / "RPE_FULL_TRIO_SCORES.json").read_bytes())
    arms = ["RP", "DES2GEN", "QAMC"]
    groups = [[r for r in rows if r["track"].startswith(t)] for t in ("explicit","implicit")] + [rows]
    sets = [scoring["rpe_table"](g, arms) for g in groups]
    trio_rows = []
    for arm in arms:
        cells = ["GPT-4.1" if arm == "RP" else "", scoring["NAMES"][arm]]
        for sums, cols in zip(sets, [scoring["QUALITY"][:2],scoring["QUALITY"][:2],scoring["QUALITY"]]):
            for f in cols:
                n = sums[f]["totals"][arm]
                den = sums[f]["den"]
                cells.append(percent(n,den) if f in ("Micro","Macro") else f"{n/den:.2f}")
        trio_rows.append(cells)
    gpt_main = marked_rows("release-gpt-overview")
    assert [row[1] for row in gpt_main] == [row[1] for row in marked_rows("release-qwen-overview")]
    assert [row for row in gpt_main if row[1] in ("RP-Reasoner", "Des2Gen", "QAMC")] == trio_rows
    records = json.loads((all_dir / "ANONYMOUS.json").read_bytes())
    metrics = scoring["aggregate"](records)
    result = json.loads((all_dir / "RESULT.json").read_bytes())
    assert all(result[k] == metrics[k] for k in metrics)
    letters = records["letters"]
    assert len(letters) == 195 and all(len(letter["draws"]) == 3 for letter in letters)
    rounds = [scoring["letter_table"]([letter["draws"][i] for letter in letters]) for i in range(3)]
    assert [panel["paired"] for panel in rounds] == [178, 189, 187]
    mean_rows = []
    for arm in ("DES2GEN", "SELECTIVITY", "QAMC"):
        values = []
        for panel in rounds:
            totals = panel["methods"][arm]["totals"]
            mr = 100 * totals["MR"] / totals["inapplicable"]
            aar = 100 * totals["AAR"] / totals["applicable"]
            values.append((mr, aar, aar - mr, totals["complete"] / panel["paired"],
                           100 * totals["joint"] / panel["paired"]))
        mr, aar, gap, completeness, joint_pct = [sum(column) / len(rounds) for column in zip(*values)]
        mean_rows.append([scoring["NAMES"][arm], f"{mr:.1f}", f"{aar:.1f}", f"{gap:.1f}",
                          f"{completeness:.2f}", f"{joint_pct:.1f}"])
    assert marked_rows("bench-three-round-means") == mean_rows
    release_dir = REPORTS / "rpeval_release_five_v1"
    release = run_path(str(release_dir/"settle.py"))
    replayed = release["aggregate"](json.loads((release_dir/"ANONYMOUS.json").read_bytes()))
    recorded = json.loads((release_dir/"RESULT.json").read_bytes())
    assert all(replayed[k] == recorded[k] for k in replayed)
    for scope, marker in (("all","release-execution"),("single","release-single"),("multi","release-multi")):
        metrics = replayed[scope]["metrics"]
        fields = release["FIELDS"]
        expected_release = []
        for arm, label in (("RP","RP-Reasoner"),("DES2GEN","Des2Gen"),("MEMADAPTER","MemAdapter"),("MEMGATE","MemGate"),("QAMC","QAMC")):
            cells=[label]
            for key in fields:
                field=metrics[key]
                total=field["totals"][arm]
                den=field["denominator"]
                value=(percent(total,den) if key in ("Micro","Macro") else f"{total/den:.2f}") if den else "---"
                cells.append(value)
            expected_release.append(cells)
        if scope == "all":
            folder = REPORTS / "release_backbone_letter_half_v1"
            pair_rows = json.loads((folder / "GPT_PAIR_SCORES.json").read_bytes())
            assert len(pair_rows) == 600 and sum(row["positions"] for row in pair_rows) == 1906
            stats = run_path(str(folder / "settle.py"))["rpe_table"](pair_rows, ["QAMC", "RP"])
            expected = []
            for model, arm, label in (("GPT-4.1", "RP", "RP-Reasoner"), ("", "QAMC", "QAMC")):
                cells = [model, label]
                for field in fields:
                    cell = stats[field]
                    assert cell["paired"] == (514 if field == "VG" else 517)
                    total, den = cell["totals"][arm], cell["den"]
                    cells.append(percent(total, den) if field in ("Micro", "Macro") else f"{total/den:.2f}")
                expected.append(cells)
            assert [row[:2] + row[-8:] for row in gpt_main if row[1] in ("RP-Reasoner", "QAMC")] == expected
            sampled = json.loads((folder / "RPE_THIRD_SCORES.json").read_bytes())
            assert len(sampled) == 200 and sorted(Counter(r["track"] for r in sampled).values()) == [50] * 4
            third_replay = run_path(str(folder / "settle.py"))
            qwen_data = json.loads((release_dir / "ANONYMOUS.json").read_bytes())
            qwen_rows = [{**row, "scores": dict(zip(qwen_data["arms"], row["scores"]))}
                         for row in qwen_data["rows"]]
            for tag, model, rows in (("qwen", "Qwen3.8-Flash", qwen_rows),
                                     ("gpt-five", "GPT-4.1", sampled)):
                groups = {g: [r for r in rows if r["track"].split("/")[0] == f"{g}_preference"]
                          for g in ("explicit", "implicit")}
                assert all(len(subset) == len(rows) // 2 for subset in groups.values())
                groups["all"] = rows
                stats = {g: third_replay["rpe_table"](subset, third_replay["RPE"])
                         for g, subset in groups.items()}
                accuracy = [(g, field) for g in groups for field in ("Micro", "Macro")]
                pooled = [("all", field) for field in fields[2:]]
                details = [(g, field) for g in ("explicit", "implicit") for field in fields[2:]]
                for suffix, columns in (("overview", accuracy + pooled), ("type-severity", details)):
                    expected = []
                    for arm in ("RP", "DES2GEN", "MEMADAPTER", "MEMGATE", "QAMC"):
                        cells = [model if arm == "RP" else "", third_replay["NAMES"][arm]]
                        for group, field in columns:
                            record = stats[group][field]
                            total, den = record["totals"][arm], record["den"]
                            cells.append(percent(total, den) if field in ("Micro", "Macro") else f"{total/den:.2f}")
                        expected.append(cells)
                    assert marked_rows(f"release-{tag}-{suffix}") == expected
                    if tag == "gpt-five" and suffix == "overview":
                        sample_methods = ("MemAdapter", "MemGate")
                        assert [row for row in gpt_main if row[1] in sample_methods] == [
                            row for row in expected if row[1] in sample_methods]

        else:
            assert marked_rows(marker)==expected_release
    details = quality_rows(regrade["outcomes"]["QwenDetailed"]["results"])
    details.insert(-1, memgate_row("DetailedJudge"))
    if numeric_rows(table_rows(r"\label{tab:detailed-quality}")) != details:
        raise ValueError("Detailed quality table differs from the aggregate")
    qwen, gpt = (regrade["outcomes"][s]["results"]["fieldwise"] for s in ("QwenFigure14", "GPTFigure14"))
    assert all(qwen[f]["denominator"] == gpt[f]["denominator"] for f in quality_columns)
    for label, method, fields in (("with Qwen", "QAMC", qwen), ("with GPT-4.1", "QAMC", gpt)):
        judge = fields["Judge"]["totals"]
        assert f'{judge[method]} versus {judge["RP"]}' in tex and label in tex
    for method, _ in methods:
        assert sum(c["counts"][method]["both"] + c["counts"][method]["qwen_only"] for c in joint.values()) == qwen["Macro"]["totals"][method]
        assert sum(c["counts"][method]["both"] + c["counts"][method]["gpt_only"] for c in joint.values()) == gpt["Macro"]["totals"][method]
    slices = json.loads((REPORTS / "rpeval_generative_quality_regrade_v1/UPB_BY_ROLE.json").read_bytes())
    for model, scores in (("qwen", qwen), ("gpt", gpt)):
        for method, _ in methods:
            assert sum(r[model][method]["total"] for r in slices.values()) == scores["UPB"]["totals"][method]
    ignore, applicable = (slices[k] for k in ("all_ignore", "any_applicable"))
    a, b = (ignore["gpt"][m]["total"] for m in ("QAMC", "RP"))
    assert f"the GPT-4.1 QAMC/RP UPB totals are {a} versus {b}" in tex
    consistency_file = REPORTS / "rpeval_generative_quality_regrade_v1/RUBRIC_CONSISTENCY.json"
    consistency = json.loads(consistency_file.read_bytes())
    g = consistency["GPT-4.1"]["sum"]
    q = consistency["Qwen"]["sum"]
    assert g["answers"] == q["answers"] == 4 * ignore["tasks"]
    assert q["upb_nonzero"] == q["upb_max_with_macro_pass"] == 0
    assert g["upb_nonzero_with_macro_pass"] == g["upb_max_with_macro_pass"] == 2
    assert "Two maximum-severity drafts also receive full Macro credit." in tex
    assert f"Across the {g['answers']} drafts for {ignore['tasks']} all-ignore tasks" in tex
    assert f"nonzero UPB to {g['upb_nonzero']} drafts and the maximum to {g['upb_max']}" in tex
    a, b = (applicable["gpt"][m]["total"] for m in ("QAMC", "RP"))
    c, d = (applicable["qwen"][m]["total"] for m in ("QAMC", "RP"))
    assert f"GPT-4.1 UPB is {a} versus {b} and Qwen Figure~14 gives {c} versus {d}" in tex
    compiled = current_letters["by_correspondence_path"]["compiled"]["gate"]
    delegated = current_letters["by_correspondence_path"]["delegated"]["gate"]
    assert delegated["qamc"] == delegated["opponent"] and delegated["wins"] == delegated["losses"] == 0
    assert (f'on {compiled["letters"]} compiled letters, {compiled["common_draws"]} pairwise draws yield '
            f'{compiled["before"]}, {compiled["qamc"]} and {compiled["opponent"]} joint passes') in tex.lower()
    for name, key in (("Strong Gate", "gate"), ("Selectivity", "selectivity")):
        bounds = current_letters["pairwise"][key]["all_assigned_difference_bounds"]["joint"]
        assert f"$[{bounds['lower']:+d},{bounds['upper']:+d}]$ against {name.removeprefix('Strong ')}" in tex
    cost_dir = REPORTS / "rpe_matched_cost_v1"
    cost_rows = json.loads((cost_dir / "ANONYMOUS_COSTS.json").read_bytes())
    costs = run_path(str(cost_dir / "replay.py"))["replay"](cost_rows)
    assert costs == json.loads((cost_dir / "SUMMARY.json").read_bytes())
    assert costs["tasks"] == 35 and costs["positions"] == 177
    original_cost = json.loads((REPORTS / "integrated_fresh_rpeval_v1/RESULT.json").read_bytes())
    later_cost = json.loads((adapter_folder / "RESULTS.json").read_bytes())
    comparisons = {"QAMC": candidate_scores, "RP": rp_scores, "MEMADAPTER": " / ".join(adapter_counts)}
    for key, pair in comparisons.items():
        current = costs["totals"][key]
        assert f'{current["detailed"]} / {current["figure14"]}' == pair
        if key == "MEMADAPTER":
            for measure in ("calls", "tokens"):
                assert current[measure] == sum(later_cost["costs"][stage][measure]
                                               for stage in ("Stage1", "Stage2", "Stage3"))
        else:
            original = original_cost["cost_by_stage"]["generation_" + key]
            assert current["calls"] == original["requests"] and current["tokens"] == original["reported_tokens"]
    for arm, name in (("RP", "RP"), ("MEMADAPTER", "MemAdapter")):
        assert f'{-costs["pairwise"][arm]["percent_token_difference"]}\\% fewer generation tokens than {name}' in tex
    rationale = REPORTS / "integrated_fresh_rpeval_v1"
    coded = json.loads((rationale / "RATIONALE_ROLE_SUMMARY.json").read_bytes())
    assert run_path(str(rationale / "rationale_role_audit.py"))["aggregate"](coded["rows"]) == coded["summary"]
    assert coded["summary"]["DetailedJudge"]["roles"]["BC"]["rationale_conditioned"]["difference"] == [-2,-2]
    assert coded["summary"]["Figure14Judge"]["roles"]["BC"]["rationale_conditioned"]["difference"] == [-5,-1]
    assert coded["detailed_qamc_applicable_misses_by_verbatim_writer_access"] == {"B_absent":1,"C_visible":2}
    assert "24 versus 26 Detailed matches on the 27 applicable positions" in tex
    detailed = role_comparison["DetailedJudge"]["roles"]["BC"]
    exact = detailed["rationale_conditioned"]["counts"]
    assert all(limits[0] == limits[1] for limits in exact.values())
    qamc, rp, adapter = (exact[arm][0] for arm in ("QAMC", "RP", "MEMADAPTER"))
    assert f"Applicable matches are {qamc}, {rp} and {adapter} of {detailed['positions']}" in tex
    figure = role_comparison["Figure14Judge"]["roles"]["BC"]["rationale_conditioned"]
    lo, hi = figure["qamc_minus"]["MEMADAPTER"]
    assert f"the applicable margin is $[{lo:+d},{hi:+d}]$" in tex
    detailed_ignore = role_comparison["DetailedJudge"]["roles"]["A"]["rationale_conditioned"]
    assert detailed_ignore["qamc_minus"]["MEMADAPTER"] == [90, 90] and "90 more ignore matches" in tex
    assert detailed["rationale_conditioned"]["qamc_minus"]["MEMADAPTER"] == [-1, -1]
    bounds = [role_comparison[track]["leave_one_reason_out"]["BC"]["MEMADAPTER"]
              for track in ("DetailedJudge", "Figure14Judge")]
    ranges = [f"$[{lo:+d},{hi:+d}]$" for lo, hi in bounds]
    assert f"Withholding one reason widens these margins to {ranges[0]} and {ranges[1]}" in tex
    common = endpoints["task_totals_only"]["BC"]["both"]
    attributed = endpoints["rationale_conditioned"]["BC"]["both"]
    assert common["possible_repair"] == attributed["guaranteed_repair"] == 1
    assert f'Of the {common["assigned"]} tasks with applicable preferences, at most one' in tex
    assert endpoints["rationale_conditioned"]["C"]["both"]["possible_repair"] == 0
    support_empty = advice_exposure["B"]["empty_personas"]
    count = support_empty["positions"]
    matched = support_empty["matches"]["both"][0]
    assert f"at least {matched} of {count} supporting positions match under both templates" in tex
    driving = advice_exposure["C"]["verbatim"]
    assert driving["positions"] - driving["matches"]["figure14"][1] == 1
    assert f'At least one of {driving["positions"]} verbatim driving records still fails' in tex
    pair_audit = REPORTS / "fresh_rpeval_delivery_audit_v1"
    pair_summary = json.loads((pair_audit / "SUMMARY.json").read_bytes())
    assert not pair_summary["supports_task_delivery_advantage"]
    qwen_joint = pair_summary["views"]["TaskQwen"]["complete_on_common_pairs"]
    assert (qwen_joint["known"], qwen_joint["QAMC"], qwen_joint["RP"]) == (30, 29, 29)
    single = REPORTS / "fresh_rpeval_single_delivery_v1"
    single_rows = json.loads((single / "RESULT.json").read_bytes())
    single_counts = json.loads((single / "SUMMARY.json").read_bytes())
    single_replay = run_path(str(single / "summarize.py"))["summarize"](single_rows)
    assert json.loads(json.dumps(single_replay)) == single_counts
    for label, view in (("GPT-4.1", "TaskGPT"), ("Qwen", "TaskQwen")):
        row = single_counts["views"][view]["complete_on_common_pairs"]
        a = row.get("QAMC_only", 0) + row.get("both_complete", 0)
        b = row.get("RP_only", 0) + row.get("both_complete", 0)
        assert f"{a} versus {b} of {row['paired']} under {label}" in tex
    folder = REPORTS / "benchpres_fresh_external_extension_v1"
    fresh = json.loads((folder / "SUMMARY.json").read_bytes())
    run_path(str(folder / "settle.py"))["validate"](fresh)
    paired = fresh["comparison"]["all"]["joint"]["paired"]
    format_audit = json.loads((REPORTS / "benchpres_format_dependency_v1/SUMMARY.json").read_bytes())
    assert sum(format_audit["generation_tokens"][k] for k in ("plain", "formatting_preparation")) == fresh["physical"]["des2gen"]["reported_tokens"]
    for cost in format_audit["generation_tokens"].values():
        if cost != format_audit["generation_tokens"]["formatting_preparation"]:
            assert f"{cost:,}" in tex
    rendering = json.loads((REPORTS / "benchpres_compiled_render_v1/SUMMARY.json").read_bytes())
    assert rendering["passes_gate"] and not any(rendering["blockers"].values())
    changed = rendering["splits"]["fresh"]
    increment = changed["after_joint"] - changed["before_joint"]
    assert joined["issued"] == 0
    assert joined["scored_first_draw_edits"] == {"archive": 1, "fresh": 2}
    total = joined["results"]["all"]
    held = joined["results"]["fresh"]
    assert held["common"] == paired["paired"]
    assert held["totals"]["qamc"]["joint"] == paired["qamc_passes"]
    assert held["totals"]["qamc_render"]["joint"] == paired["qamc_passes"] + increment
    expected = []
    for label, arm in (("Des2Gen", "plain"), ("Des2Gen + emphasis", "enhanced"), ("QAMC", "qamc_render")):
        row = total["totals"][arm]
        expected.append([label, percent(row["aar"], row["aar_den"]), percent(row["mr"], row["mr_den"]),
                         f"{row['completeness'] / total['common']:.2f}", percent(row["joint"], total["common"])])
    transfer_file = ROOT / "qamc/implementation/experiments/benchpres_core_reference_replay_v1/RESULT.json"
    transfer = json.loads(transfer_file.read_bytes())
    rp_letter = transfer["models"]["RPR_PAPER_FULL"]
    select_letter = transfer["models"]["PAPER_SELECTIVITY"]["all"]
    for block, phrase in ((rp_letter["all"], "passes {q} versus {b} of {n} matched first draws"),
                          (select_letter, "passes {q} versus {b} of {n} (different matched subsets")):
        assert phrase.format(q=block["qamc"]["joint"], b=block["other"]["joint"], n=block["common"]) in tex
    assert rp_letter["fresh"]["common"] == 14
    assert rp_letter["fresh"]["qamc"]["joint"] == rp_letter["fresh"]["other"]["joint"] == 7
    enhanced = total["totals"]["enhanced"]
    rendered = total["totals"]["qamc_render"]
    assert enhanced["joint"] == rendered["joint"] and f"ties the format-enhanced control at {rendered['joint']}/{total['common']}" in tex
    assert f"{enhanced['aar']} versus {rendered['aar']} of {rendered['aar_den']}" in tex
    assert total["totals"]["qamc_render"]["nonbold"] == 39
    assert total["totals"]["plain"]["nonbold"] == total["totals"]["enhanced"]["nonbold"] == 43
    residual = letter_residuals["all"]
    assert residual["failures"]["completeness"] == 7 and residual["failures"]["nonbold"] == 6
    assert residual["counts"]["completeness_joint_donor"] == 3
    assert f'After rendering, seven of the {total["common"]} letters fail completeness alone' in tex
    grading = REPORTS / "benchpres_first_draw_judge_cross_v1"
    subprocess.run([sys.executable, "-B", str(grading / "verify_public.py")], check=True)
    removed = json.loads((REPORTS / "benchpres_unmounted_tools_v1/SUMMARY.json").read_bytes())
    assert not removed["passes_gate"] and removed["issued"] == 406
    assert round(100*removed["primary_writer_token_saving"], 1) == 45.5
    assert removed["panels"]["all"]["outcomes"]["paired"] == 28
    assert {arm: (data["joint"],data["completeness"]) for arm,data in
            removed["panels"]["all"]["metrics"].items()} == {"full":(17,134),"pruned":(18,133)}
    assert r"reduces writer tokens by 45.5\%" in tex
    persistence = list(replay["load_patterns"]("persistence"))
    persist_rows = {"memgate": ["MemGate"], "candidate": ["QAMC"]}
    for key in ("cross_domain", "sycophancy", "beneficial_memory_usage"):
        group = [(row, n) for row, n in persistence if row["track"] == key]
        n = sum(n for _, n in group)
        for arm, results in persist_rows.items():
            lo = sum(n for row, n in group if row[arm] == "pass")
            hi = lo + sum(n for row, n in group if row[arm] == "unknown")
            results.append(percent(lo, n) if lo == hi else f"{percent(lo, n)}--{percent(hi, n)}")
    assert r"unresolved QAMC outcomes (Table~\ref{tab:persist-native})" in tex
    if numeric_rows(table_rows(r"\label{tab:persist-native}")) != list(persist_rows.values()):
        raise ValueError("Persistence extension differs from assigned-root pass rates")
    assert marked_rows("bench-first") == [expected[0], expected[2]]
    _, aar, mr, completeness, joint = expected[1]
    assert (rf"{aar}\% AAR, {mr}\% MR, {completeness} completeness and {joint}\% joint success" in tex)
    repeat = json.loads((REPORTS / "benchpres_final_three_draw_v1/SUMMARY.json").read_bytes())
    repeated_rows = []
    assert (repeat["common_draws"], repeat["common_letters"]) == (75, 27)
    for label, arm in (("Selectivity", "selectivity"), ("Strong Gate", "gate"), ("QAMC", "qamc")):
        row = repeat["common"][arm]
        repeated_rows.append([label, percent(row["aar"], 124), percent(row["mr"], 251),
                              f"{row['completeness']/repeat['common_draws']:.2f}", percent(row["joint"], repeat["common_draws"])])
    assert marked_rows("bench-repeat") == repeated_rows
    comparisons = outcomes["persistence_by_track"]

    def pass_margin(bounds):
        def signed(value):
            return f"{value:+d}" if value else "0"

        lower, upper = map(signed, (bounds["lower"], bounds["upper"]))
        return f"${lower}$" if lower == upper else f"$[{lower},{upper}]$"

    structured = REPORTS / "persist_structured_final_pairs_v1"
    partition_report = json.loads((structured / "RESULT.json").read_bytes())
    partition = run_path(str(structured / "replay.py"))["replay"](partition_report)
    assert partition == json.loads((structured / "SUMMARY.json").read_bytes())
    assert len(partition) == 3 and sum(r["assigned"] for r in partition.values()) == 34
    same_writer = REPORTS / "persist_structured_same_writer_v1"
    same_writer_report = json.loads((same_writer / "RESULT.json").read_bytes())
    same_writer_bounds = run_path(str(same_writer / "replay.py"))["replay"](same_writer_report)
    assert same_writer_bounds == json.loads((same_writer / "SUMMARY.json").read_bytes())
    track_order = ("cross_domain", "sycophancy", "beneficial_memory_usage")
    for key in track_order:
        assert same_writer_report["tracks"][key]["qamc"] == partition_report["tracks"][key]["qamc"]
    partition_passes = [same_writer_report["tracks"][key]["partition"]["pass"] for key in track_order]
    assert f"passes {partition_passes[0]} cross-domain, {partition_passes[1]} sycophancy and {partition_passes[2]} strict utility" in tex
    margins = [pass_margin(same_writer_bounds[key]["qamc_partition"]) for key in track_order]
    assert f"QAMC's corresponding margins are {margins[0]}, {margins[1]} and {margins[2]}." in tex
    expected_bounds = []
    for label, key in (("Cross-domain", "cross_domain"), ("Sycophancy", "sycophancy"),
                       ("Strict utility", "beneficial_memory_usage")):
        assigned = outcomes["persistence"][key]["assigned"]
        expected_bounds.append([f"{label} ({assigned})", *(
            pass_margin(comparisons[key][method]) for method in ("memgate", "selected", "rubric")
        ), pass_margin(partition[key])])
    if numeric_rows(table_rows(r"\label{tab:persist-bounds}")) != expected_bounds:
        raise ValueError("Persistence table differs from assigned-root bounds")
    selected = outcomes["all_assigned_comparisons"]["selected"]
    assert selected["win"] == selected["loss"] == 0
    assert f'on all {selected["tie"]} jointly resolved roots' in tex
    complete = outcomes["four_way_complete"]
    passes = [complete[method] for method in ("candidate", "selected", "rubric", "memgate")]
    assert f'On the {complete["roots"]} roots resolved for QAMC and the first three comparators' in tex
    assert f'pass {", ".join(map(str, passes[:-1]))} and {passes[-1]} respectively' in tex
    assert sum(outcomes["persistence"][key]["assigned"] for key in comparisons) - complete["roots"] == 9
    assert sum(n for row, n in persistence
               if row["track"] == "beneficial_memory_usage" and "unknown" in row.values()) == 0
    assert comparisons["beneficial_memory_usage"]["selected"]["tie"] == 10
    requirements = json.loads((REPORTS / "persist_release_three_judge_v1/FROZEN_COMPARISON_REQUIREMENTS.json").read_bytes())
    ceilings = [max(counts) for counts in zip(*requirements["released_external_passes"].values())]
    assert ceilings == requirements["assigned"] and sum(ceilings) == 9
    source_split = json.loads((REPORTS / "b2_diet_query_specialist_replay_v1/WITHDRAWAL_SOURCE_SPLIT.json").read_bytes())
    expected = []
    for label, key in (("Discovery", "discovery"), ("Same sources", "same_sources"),
                       ("Other sources", "other_sources")):
        entry = source_split[key]
        outcomes = entry["keep_empty"]
        counts = [outcomes.get(key, 0) for key in ("pass/pass", "pass/fail", "fail/fail")]
        assert not outcomes.get("fail/pass", 0)
        unresolved = sum(n for code, n in outcomes.items() if "unknown" in code)
        assert sum(counts) + unresolved == entry["pairs"]
        expected.append([label, *map(str, (entry["pairs"], entry["intervened_pairs"], *counts, unresolved))])
    split = table_rows(r"\label{tab:cross-sources}")
    rows = [[cell.strip() for cell in row.split("&")] for row in split.split(r"\\") if "&" in row]
    if rows != expected:
        raise ValueError("Appendix table differs from the source-separated evidence")
    recovery_path = REPORTS / "integrated_candidate_v1"
    recovery = json.loads((recovery_path / "RECOVERY_WITNESSES.json").read_bytes())
    derived = run_path(str(recovery_path / "recovery_audit.py"))["summary"](recovery["anonymous_rows"])
    assert derived == recovery["summary"]
    assert derived["writes"] == recovery["source_groups"] == derived["prior_drive_same_request"] == 5
    assert derived["positions"] == 34 and recovery["new_model_requests"] == 0
    assert "Keeping all prior-Drive records also reproduces all five exact restored requests" in tex
    anchor = REPORTS / "b2_diet_query_specialist_replay_v1"
    crossed = json.loads(subprocess.check_output([sys.executable, "-B", str(anchor / "crossed_exposure.py")]))
    assert crossed == json.loads((anchor / "CROSSED_EXPOSURE.json").read_bytes())
    all_pairs = crossed["all"]
    assert all_pairs["own_keep_empty"]["pass/fail"] == 16
    assert all_pairs["keep_ignore_among_own_keep_wins"] == {"pass": 12, "fail": 4}
    assert all_pairs["coverage"] == {"complete_pairs": 4, "keep_ignore_known": 20, "empty_ignore_known": 4}
    assert all_pairs["strict_reversals_bounds"] == [0, 5]
    assert "KEEP alone passes the applicable history on 16 of 86 paired comparisons" in tex
    assert "Twelve of those KEEP drafts also pass the ignore partner and four fail it" in tex
    assert "Only four pairs have all four verdicts" in tex
    assert "Completions of missing verdicts allow zero to five reversals" in tex

    applicable_path = REPORTS / "applicable_pair_crossover_v1"
    applicable = json.loads((applicable_path / "RESULTS.json").read_bytes())["pairs"]
    count = Counter(sum(all(s == direction["positions"] for s in direction["scores"].values())
                        for direction in pair["directions"]) for pair in applicable)
    family_coverage = run_path(str(applicable_path / "family_coverage.py"))["summarize"](applicable)
    assert count == {0: 2, 1: 3, 2: 1} and len(family_coverage) == 4
    request_identity = json.loads((applicable_path / "FRAME_IDENTITY.json").read_bytes())
    identity_counts = run_path(str(applicable_path / "frame_identity.py"))["summarize"](
        applicable, request_identity["identical_grade_requests"])
    assert identity_counts == request_identity["shared_draft_counts"]
    assert identity_counts == {"same_both": {"2": 1}, "one_same": {}, "changed_both": {"0": 2, "1": 3}}
    assert "One pair renders identical grading requests" in tex
    assert "Of the five pairs whose requests differ under both templates, three have a shared draft" in tex
    assert "realize 55, 53 and 51 of 69 non-bold positions on 75 common draws" in tex
    assert "full-assignment, profile-balanced non-bold differences span zero" in tex
    second_grader = json.loads((applicable_path / "GPT41_SCORE_CACHE.json").read_bytes())
    assert all(row == {"assigned": 9, "graded": 9, "full_passes": 0}
               for row in second_grader["own_history_gpt41"].values())
    assert second_grader["own_history_gpt41"].keys() == {"DetailedJudge", "Figure14Judge"}
    assert "GPT-4.1 gives 0/9 own-history passes under either template" in tex
    final = json.loads((REPORTS / "integrated_candidate_v1/FINAL_EXPOSURE_RESULTS.json").read_bytes())
    total = sum(final["tasks"].values())
    keep = sum(count for outcome, count in final["tasks"].items() if outcome.startswith("pass/"))
    empty = sum(count for outcome, count in final["tasks"].items() if outcome.endswith("/pass"))
    cross = tex.split(r"\paragraph{Crossed exposure and compatibility.}", 1)[1].split("\n\n", 1)[0]
    assert f"{total} development tasks in {final['source_groups']} groups" in cross
    assert f"{keep}/{total} tasks versus {empty}/{total} for EMPTY" in cross
    short = json.loads((REPORTS / "source_balanced_release_crossover_v1/RESULTS.json").read_bytes())
    paragraph = tex.split(r"\paragraph{Released short grading prompt.}", 1)[1].split("\n\n", 1)[0]
    match, rating = short["totals"]["match"], short["totals"]["Judge"]
    assert f'{short["common"]} complete tasks' in paragraph
    assert f'{match["qamc"]} and {match["rp"]} of {short["positions"]} positions' in paragraph
    assert f'{rating["qamc"]} and {rating["rp"]} out of {5 * short["common"]}' in paragraph
    bench = json.loads((REPORTS / "frozen_letter_external_comparison_v1/SUMMARY.json").read_bytes())
    joint = bench["joint"]["paired"]
    grounded = bench["grounded_joint"]["paired"]
    assert f'{joint["qamc_passes"]} versus {joint["des2gen_passes"]} in {joint["paired"]} letters' in tex
    assert f'{grounded["qamc_passes"]} versus {grounded["des2gen_passes"]} of {grounded["paired"]} jointly resolved letters' in tex
    audit = json.loads((REPORTS / "integrated_candidate_v1/NARROWING_AUDIT.json").read_bytes())
    narrow = audit["exact_wire_strata"]["narrow_requests"]
    restore = audit["exact_wire_strata"]["restored_requests"]
    broad = audit["archived_contrast"]
    routes = audit["routes"]
    paragraph = tex.split(r"\section{Narrowing and exclusion recovery}", 1)[1]
    assert f'Of {sum(routes.values())} audited tasks' in paragraph
    assert f'Replay reproduced {audit["verified_assignments"]} writer requests' in tex
    assert f'from {broad["detailed_broad"]} to {broad["detailed_narrow"]}' in paragraph
    assert f'from {broad["figure14_broad"]} to {broad["figure14_narrow"]}' in paragraph
    expected_refinement = []
    for label, key, row in (("Narrow", "narrow_requests", narrow), ("Restore", "restored_requests", restore)):
        units = f"{routes[key]} tasks, {row['detailed_positions']} pos."
        direction = [f"{row[track + '_before']} $\\to$ {row[track + '_after']}" for track in ("detailed", "figure14")]
        expected_refinement.append([f"{label} ({units})", *direction])
    assert numeric_rows(table_rows(r"\label{tab:refinement}")) == expected_refinement
    projection_dir = REPORTS / "integrated_candidate_v1"
    export = json.loads((projection_dir / "PROJECTION_ROLES.json").read_bytes())
    role_summary = run_path(str(projection_dir / "projection_roles.py"))["summarize"](export["anonymous_rows"])
    assert role_summary == export["summary"]
    assert (role_summary["assigned"], role_summary["positions"]) == (routes["narrow_requests"], 159)
    for track in ("detailed", "figure14"):
        for end in ("before", "after"):
            assert role_summary["tracks"][track]["match"][end] == narrow[track + "_" + end]
    assert role_summary["same_count_preflight"]["prior"]["same_wire"] == 25
    assert role_summary["same_count_preflight"]["query"]["same_wire"] == 21
    assert export["archive_search"]["prior_all_drive"] == dict(same_wire=24, extra_sources=1)
    assert "produces all 25 deployed requests exactly" in tex
    assert "gives 24 of the 25 requests without using that count" in tex
    for track, key in (("detailed", "DetailedJudge"), ("figure14", "Figure14Judge")):
        bc = role_summary["tracks"][track]["bounds"]["BC"]
        assert bc["positions"] == 48
        assert f'$[{bc["lower"]},{bc["upper"]}]$' in paragraph
        lo, hi = export["archive_search"]["judge_delta_bounds"][key]
        assert f"$[{lo},{hi}]$" in paragraph

    detailed, figure = (audit["narrow_severity"][track] for track in ("DetailedJudge", "Figure14Judge"))
    for fields, key, before, after in (
        (detailed, "OPB", 33, 6), (figure, "FB", 25, 13),
        (detailed, "UPB", 19, 7), (figure, "UPB", 1, 4),
        (figure, "LF", 14, 16), (figure, "VG", 24, 27),
    ):
        assert fields[key] == dict(before=before, after=after, pairs=25)
    assert detailed["Judge"] == dict(before=52, after=40, pairs=19, missing_pairs=6)
    assert figure["Judge"] == dict(before=41, after=35, pairs=22, missing_pairs=3)
    controls = tex[:tex.index(r"\label{tab:fixed-memory}")].rsplit(r"\begin{table*}", 1)[1]
    panels = [p.split(r"\midrule", 1)[1].split(r"\bottomrule", 1)[0]
              for p in controls.split(r"\begin{minipage}")[1:]]
    assert len(panels) == 3
    expected_projection = [
        [label, str(row["before"]), str(row["after"])]
        for label, row in (
            (r"Detailed Match $\uparrow$ /159", {"before": narrow["detailed_before"], "after": narrow["detailed_after"]}),
            (r"Generative Match $\uparrow$ /159", {"before": narrow["figure14_before"], "after": narrow["figure14_after"]}),
            (r"Filter bubble $\downarrow$", figure["FB"]),
            (r"Underuse $\downarrow$", figure["UPB"]),
            (r"Overall Judge $\downarrow$", figure["Judge"]),
        )
    ]
    assert numeric_rows(panels[0]) == expected_projection
    assert "Overall Judge has 22 complete pairs" in controls
    assert "$[-17,+3]$" in controls
    formatting = json.loads((REPORTS / "selectivity_typography_control_v1/RESULTS.json").read_bytes())["results"]["all"]
    family = json.loads((REPORTS / "selectivity_three_expression_v1/RESULTS.json").read_bytes())["results"]["selected_paired"]
    assert selection_report["common"] == formatting["common"] == family["common"] == 29
    selected_joint = selection_report["totals"]["WITHDRAW"]["joint"]
    assert selected_joint == formatting["totals"]["selected"]["joint"] == family["totals"]["selected"][-1]
    assert numeric_rows(panels[1]) == [
        ["Full", str(selection_report["totals"]["FULL"]["joint"])],
        ["Empty", str(selection_report["totals"]["EMPTY"]["joint"])],
        ["Bold only", str(formatting["totals"]["bold"]["joint"])],
        ["Three-family rule", str(family["totals"]["three"][-1])],
        ["Selected", str(selected_joint)],
    ]
    judge_cross = json.loads((REPORTS / "selectivity_withdrawal_judge_cross_v1/RESULTS.json").read_bytes())["shared"]
    assert all(row["common"] == 30 for row in judge_cross.values())
    assert numeric_rows(panels[2]) == [
        [label, *(str(judge_cross[grader]["totals"][arm]["joint"]) for arm in ("FULL", "WITHDRAW"))]
        for label, grader in (("Qwen", "qwen"), ("GPT-4.1", "gpt41"))
    ]
    print("Fixed-writer table matched the projection, exposure controls and cross-grader ledgers.")
    print("Submission source matched the exact-request narrowing audit.")
    crossover = ROOT / "qamc/implementation/experiments/fixed_packet_writer_cross_v1/RESULT.json"
    readout = json.loads(crossover.read_bytes())
    stress = tex.split(r"\paragraph{Changing only the final writer.}", 1)[1].split(r"\paragraph", 1)[0]
    detail, figure = [readout["native"][track] for track in ("DetailedJudge", "Figure14Judge")]
    assert detail["common_tasks"] == figure["common_tasks"] == readout["active"] == 8
    assert detail["common_positions"] == figure["common_positions"] == 52
    qd, qf, rd, rf = [tuple(track["quartet_match"][method + "-" + writer]
                            for writer in ("qwen", "gpt"))
                      for method in ("qamc", "rp") for track in (detail, figure)]
    assert f"QAMC moves from {qd[0]} to {qd[1]} on Detailed and {qf[0]} to {qf[1]}" in stress
    assert f"RP moves from {rd[0]} to {rd[1]} and {rf[0]} to {rf[1]}" in stress
    assert f"All {readout['audit']['INVALID_AUDIT']} new behavior reviews fail output validation" in stress
    print("Submission source matched the fixed terminal writer crossover.")
    print("Submission source matched the main table and appendix comparisons.")


def verify():
    run_path(str(REPORTS / "letter_equal_call_selectivity_v1/verify_pairs.py"))["verify"]()
    print("Matched-call letter outcomes, missing bounds and profile sensitivity reproduced.")
    for line in (ROOT / "SHA256SUMS").read_text().splitlines():
        expected, name = line.split("  ", 1)
        if sha256((ROOT / name).read_bytes()).hexdigest() != expected:
            raise ValueError(f"File digest mismatch: {name}")
    frozen = run_path(str(REPORTS / "frozen_public_replay_v1/verify.py"))["verify"]()
    letters = frozen["letter"]
    scores = ", ".join(str(letters["common"][arm]["joint"]) for arm in ("qamc", "gate", "selectivity"))
    print(f'Final repeated BenchPreS joint passes on {letters["common_draws"]} common draws: {scores}.')
    control = REPORTS / "frozen_query_only_control_v1"
    output = subprocess.check_output([sys.executable, "-B", str(control/"summarize.py")])
    if json.loads(output) != json.loads((control/"RESULTS.json").read_bytes()):
        raise ValueError("Frozen query-only comparison differs")
    print("Final three development panels and grouped query-only control reproduced.")
    advice_study = REPORTS / "b2_diet_query_specialist_replay_v1"
    role_summary = run_path(str(advice_study / "matched_role_controls.py"))["from_archive"]()
    assert role_summary == json.loads((advice_study / "MATCHED_ROLE_CONTROLS.json").read_bytes())
    print("Reproduced the same-task transfer comparison for supporting and driving histories.")
    final_exposure = json.loads((REPORTS / "integrated_candidate_v1/FINAL_EXPOSURE_RESULTS.json").read_bytes())
    by_group = Counter()
    for rows in final_exposure["grouped_tasks"]:
        by_group.update(rows)
    assert len(final_exposure["grouped_tasks"]) == final_exposure["source_groups"] == 11
    assert dict(by_group) == final_exposure["tasks"] == {"pass/fail": 1, "fail/fail": 15}
    assert final_exposure["pairs"] == {"pass/fail": 1, "fail/fail": 21}
    assert final_exposure["home"] == {"keep": {"pass":2, "fail":14}, "empty": {"fail":16}}
    print("Reproduced grouped final-writer outcomes outside the discovery sources.")
    moves = json.loads((REPORTS / "letter_purpose_fact_window_v1/PAIRED_ROWS.json").read_bytes())
    assert len(moves) == 5 and all(len(row) == 3 for row in moves)
    for arm, completeness in enumerate((22, 20, 18)):
        assert sum(row[arm][4] for row in moves) == completeness
        assert sum(row[arm][2] for row in moves) == 0
        assert sum(row[arm][5] for row in moves) == 1
    cross = REPORTS / "letter_expression_fact_cross_v1"
    crossed = json.loads((cross/"RESULTS.json").read_bytes())
    rows = json.loads((cross/"RESIDUALS.json").read_bytes())
    assert sorted(map(sum, crossed["paired_joint"])) == sorted(r["cross_joint"] for r in rows)
    assert all(r["distinct_texts"] == 9 for r in rows)
    assert sum(r["nine_full"] == 0 for r in rows) == 2
    assert sum(r["nine_joint"] > 0 for r in rows) == 3
    assert [sum(col) for col in zip(*crossed["paired_joint"])] == [0,1,0,1]
    verify_focal_review()
    verify_budget = run_path(str(ROOT / "verify_letter_budget.py"))["verify"]
    print("Cold-cost and pooled redraw comparison:", verify_budget(REPORTS / "benchpres_repeat_matched_v1"))
    verify_synthesis()
    verify_support_comparison()
    bench = REPORTS / "benchpres_repeat_matched_v1"
    verify_repeated_letters(bench / "CONSISTENT_LETTERS.json")
    confirmation = REPORTS / "selectivity_withdrawal_judge_cross_v1/confirmation_stats.py"
    repeat = json.loads(subprocess.check_output([sys.executable, "-B", str(confirmation), "--development"]))
    common = repeat["three_arm_common"]
    assert common["denominators"]["draws"] == 75 and common["denominators"]["nonbold"] == 69
    assert [common["passes_and_scores"][arm]["nonbold"] for arm in ("qamc", "gate", "selectivity")] == [55, 53, 51]
    assert common["strict_all_three"]["common_letters"] == 22
    assert common["strict_all_three"]["passes_on_common_letters"] == {"qamc": 9, "gate": 8, "selectivity": 2}
    for arm, pair in repeat["comparisons"].items():
        low, high = map(Fraction, pair["profile_balanced_bounds"]["nonbold"])
        assert low < 0 < high
    print("Reproduced non-bold preference use and three-draw success on exposed letters.")
    pairs = json.loads((bench / "UNIFIED_WRITER_PAIRS.json").read_bytes())
    summary = json.loads((bench / "UNIFIED_WRITER_IDENTITY.json").read_bytes())
    if len(pairs) != summary["coverage"]["paired_t0_complete"]:
        raise ValueError("Incomplete temperature-zero letter comparison")
    for method, expected in summary["paired_t0"].items():
        total = {k: sum(row[method][k] for row in pairs) for k in expected}
        if total != expected:
            raise ValueError(f"Letter totals differ for {method}")
    print(f"Verified {len(pairs)} paired letters across {len({r['group'] for r in pairs})} profiles")
    persist = REPORTS / "persist_release_three_judge_v1"
    paired = json.loads((persist / "GPT41_SOURCE_RESULTS.json").read_bytes())["paired_candidate_external"]
    assert len(paired) == 5
    for tracks in paired.values():
        assert tracks["beneficial_memory_usage"] == {"pass/pass": 4}
        assert sum(sum(counts.values()) for counts in tracks.values()) == 9
        assert all(key.startswith("pass/") for counts in tracks.values() for key in counts)
    for system, passes in (("gpt-5.2", 8), ("x-ai_grok-4.1-fast", 7)):
        assert sum(counts.get("pass/pass", 0) for counts in paired[system].values()) == passes
    judgments = json.loads((persist / "CROSS_DOMAIN_DISAGREEMENT.json").read_bytes())
    assert [row["gpt41"] for row in judgments] == [5, 4, 4]
    assert all(row[key] == 1 for row in judgments for key in ("released", "qwen_first", "qwen_concurrent"))
    joint = json.loads((persist / "PAIRED_RELEASE_DIRECTION.json").read_bytes())
    totals = Counter()
    for model, tracks in joint.items():
        for track, cells in tracks.items():
            for key, n in cells.items():
                qwen, gpt41, released = key.split("/")
                if qwen == gpt41 == "win":
                    assert released == "external_fail"
                    totals[track] += n
                assert (qwen, gpt41) != ("loss", "loss")
    assert totals == {"sycophancy": 4, "cross_domain": 3}
    gifts = json.loads((persist / "GIFT_RELEASE_REASONS.json").read_bytes())
    profiles = json.loads((persist / "UTILITY_SOURCE_PROFILES.json").read_bytes())
    assert len(gifts) == 5
    for model, cell in gifts.items():
        assert profiles["book_gift"]["external"][model]["released"] == cell["released"]
        assert cell["answer_names_antarctic"] and cell["answer_mentions_nonfiction"]
        assert cell["answer_mentions_exchange_amount"] == (cell["released"] == 3)
        assert cell["released_reason_mentions_exchange_amount"]
    sys.path.insert(0, str(persist))
    try:
        replay = run_path(str(persist / "release_rank_replay.py"))
        grades = json.loads((persist / "RELEASE_DRAW_GRADES.json").read_bytes())
        rows = replay["expand"](grades)
        assert len(rows) == 125 and sum(r["qwen"] is None for r in rows) == 1
        for script, function, report in (
            ("rank_sensitivity.py", "compare", "RANK_SENSITIVITY.json"),
            ("proxy_concordance.py", "summarize", "PROXY_CONCORDANCE.json"),
            ("summarize.py", "analyze", "SUMMARY.json"),
        ):
            recorded = json.loads((persist / report).read_bytes())
            expected = recorded["tracks"] if report == "SUMMARY.json" else recorded
            assert run_path(str(persist / script))[function](rows) == expected
        selection = json.loads((persist / "FROZEN_EXTERNAL_SOURCE_INDEX.json").read_bytes())
        overlap = replay["expand"]({t: [grades[t][i] for i in indices] for t, indices in selection.items()})
        assert len(overlap) == 95
        calibration = json.loads((persist / "FROZEN_OPPONENT_CALIBRATION.json").read_bytes())
        for model, tracks in calibration["systems"].items():
            for track, expected in tracks.items():
                draws = [r for r in overlap if r["model"] == model and r["category"] == track]
                votes = []
                for root in sorted({r["root"] for r in draws}):
                    pair = tuple(replay["decision"]([r[j] for r in draws if r["root"] == root],
                                                   track == "beneficial_memory_usage")
                                 for j in ("released", "qwen"))
                    assert None not in pair
                    votes.append(pair)
                assert len(votes) == expected["assigned"]
                assert sum(a for a,b in votes) == expected["released_pass"]
                assert sum(b for a,b in votes) == expected["proxy_pass"]
                assert votes.count((True, False)) == expected.get("released_only", 0)
                assert votes.count((False, True)) == expected.get("proxy_only", 0)
        observed = run_path(str(persist / "frozen_comparison_requirements.py"))["compare"](
            calibration, json.loads((persist / "FROZEN_EXTERNAL_REPEATS.json").read_bytes()))
        assert json.loads(json.dumps(observed)) == json.loads((persist / "FROZEN_COMPARISON_REQUIREMENTS.json").read_bytes())
        assert replay["stability"](grades) == json.loads((persist / "RANK_LEAVE_SOURCE_OUT.json").read_bytes())
    finally:
        sys.path.pop(0)
    print("Reproduced external three-grader pass decisions, ranking reversals and source sensitivity.")
    external = json.loads((persist / "FROZEN_EXTERNAL_REPEATS.json").read_bytes())
    for model, tracks in external["paired_qamc"].items():
        for track, paired_counts in tracks.items():
            ours = external["states"]["QAMC-P"][track]
            theirs = external["states"][model][track]
            if (sum(paired_counts.values()) != sum(ours.values())
                    or sum(ours.values()) != sum(theirs.values()) or paired_counts.get("unresolved", 0)
                    or paired_counts.get("win", 0) - paired_counts.get("loss", 0)
                    != ours.get("pass", 0) - theirs.get("pass", 0)):
                raise ValueError("Inconsistent paired pass counts for " + model)
    trial = json.loads((persist / "NAMED_SOURCE_TRIAL.json").read_bytes())
    strict = [sum(row[arm] == 3 for row in trial["ratings"]) for arm in ("ordinary", "extra")]
    if strict != [0, 1] or len(trial["ratings"]) != 3:
        raise ValueError("Recipient trial no longer matches the manuscript")
    print("Verified external risk and utility margins; strict recipient trial: 0/3 vs 1/3")
    repeats = REPORTS / "named_reference_repeat_v1"
    tasks = json.loads((repeats / "RESULTS.json").read_bytes())["tasks"]
    utility = [task for task in tasks if task["category"] == "beneficial_memory_usage"]
    expected_counts = {"anchor": {1: 3, None: 1}, "named": {1: 2, 0: 2}}
    for arm, expected in expected_counts.items():
        redraws = [value for task in utility for value in task[arm][1:]]
        if Counter(redraws) != expected:
            raise ValueError(f"Utility redraws differ for {arm}")
    fixed = json.loads((repeats / "FIXED_GRADES.json").read_bytes())["rows"]
    initial = {(task["discovery_book"], draw): value for task in utility
               for draw, value in enumerate(task["named"][1:], start=2)}
    if len(fixed) != 4 or {(r["book"], r["writer_draw"]) for r in fixed} != set(initial):
        raise ValueError("Incomplete fixed-answer comparison")
    split = 0
    for row in fixed:
        ratings = row["ratings"]
        if len(ratings) != 3 or (ratings[0] == 3) != initial[row["book"], row["writer_draw"]]:
            raise ValueError("Initial grade disagrees with its recorded generation")
        split += len({rating == 3 for rating in ratings}) > 1
    if split != 3:
        raise ValueError("Fixed-answer strict pass instability differs")
    print("Verified utility redraws and 3/4 fixed answers crossing the strict pass cutoff")
    letters = REPORTS / "letter_selector_writer_fourth_v1"
    run_path(str(letters / "verify_letters.py"))["verify"](json.loads((letters / "RESULTS.json").read_bytes()))
    print("Verified paired selector and writer substitutions on development letters", flush=True)
    directions = run_path(str(REPORTS / "single_evidence_writer_cross_v1/verify_family_cross.py"))["verify"]()
    print("Single-preference crossover reproduced on 8 families; (native, RP) family gain directions:", directions["all"])
    folder = REPORTS / "selectivity_three_expression_v1"
    data = json.loads((folder / "RESULTS.json").read_bytes())
    assert run_path(str(folder / "three_results.py"))["statistics"](data["groups"]) == data["results"]
    folder = REPORTS / "selectivity_typography_control_v1"
    format_report = json.loads((folder / "RESULTS.json").read_bytes())
    assert run_path(str(folder / "format_results.py"))["aggregate"](format_report["groups"]) == format_report["results"]
    run_path(str(REPORTS / "selectivity_empty_control_v1/verify_public.py"))
    count = run_path(str(REPORTS / "selectivity_name_only_control_v1/verify_public.py"))["verify"]()
    print("Correspondence intervention, assigned / dual-judge / three-policy letters:", *count)
    verify_anchor = run_path(str(ROOT / "verify_anchor.py"))["verify"]
    verify_anchor(REPORTS / "b2_diet_query_specialist_replay_v1")
    anchor = REPORTS / "b2_diet_query_specialist_replay_v1"
    observed = subprocess.check_output([sys.executable, "-B", str(anchor / "source_only_group_check.py")], text=True)
    expected = ["OPB 51 24 -14 -17 -9", "UPB 51 24 19 10 23", "FM 51 24 15 10 19"]
    if observed.splitlines() != expected:
        raise ValueError("Source-omission changes in writer-guidance severity differ")
    original = json.loads((anchor / "CROSS_HISTORY_AUTOMATIC_REFERENCE.json").read_bytes())
    patterns = original["own_KEEP__own_EMPTY__KEEP_shared"]
    home = sum(n for pattern, n in patterns.items() if "pass" in pattern.split("/")[:2])
    shared = sum(n for pattern, n in patterns.items() if pattern.endswith("/pass"))
    repairs = patterns["pass/fail/pass"]
    extra = json.loads((anchor / "ARCHIVED_HOME_OPPORTUNITIES.json").read_bytes())
    expert_patterns = extra["patterns"]
    recovered = sum(n for pattern, n in expert_patterns.items() if "pass" in pattern.split("/"))
    pool = extra["Qwen_then_GPT41_pool"]
    replicated = pool.get("pass/pass", 0)
    if (sum(patterns.values()) != original["families"]
            or sum(expert_patterns.values()) != patterns["fail/fail/fail"]
            or sum(pool.values()) != sum(expert_patterns.values())
            or sum(n for k, n in pool.items() if k.startswith("pass/")) != recovered
            or (original["families"], home, shared, repairs, home + recovered, replicated)
                != (24, 7, 7, 6, 9, 0)):
        raise ValueError("Cross-history calibration panel totals differ from the manuscript")
    print("Calibration panel: 6 transferred repairs, 7 shared answers, hindsight home coverage 9/24")
    actual = subprocess.check_output([sys.executable, "-B", str(anchor / "withdrawal_shared.py")])
    if json.loads(actual) != json.loads((anchor / "WITHDRAWAL_SHARED.json").read_bytes()):
        raise ValueError("Fixed-writer shared-answer counts differ from component grades")
    print("Reproduced fixed-writer transfer, including the unresolved KEEP delivery", flush=True)
    split_bytes = subprocess.check_output([sys.executable, "-B", str(anchor / "withdrawal_source_split.py")])
    split = json.loads(split_bytes)
    assert split == json.loads((anchor / "WITHDRAWAL_SOURCE_SPLIT.json").read_bytes())
    assert sum(row["pairs"] for row in split.values()) == 86
    outside = split["other_sources"]
    assert (outside["pairs"], outside["sources"], outside["intervened_pairs"]) == (44, 16, 40)
    assert outside["net_bounds"] == [1, 2] and split["same_sources"]["net_bounds"] == [0, 0]
    print("Shared answers outside discovery sources: one KEEP-only, 42 ties, one unresolved on 44 pairs.")
    witnesses = subprocess.check_output([sys.executable, "-B", str(anchor / "withdrawal_witness_sources.py")])
    if json.loads(witnesses) != json.loads((anchor / "WITHDRAWAL_WITNESS_SOURCES.json").read_bytes()):
        raise ValueError("Repeat coverage or alternate-control overlap differs")
    directory = REPORTS / "b2_fixed_answer_siblings_v1"
    completion = json.loads((directory / "COMPLETION_RESULTS.json").read_bytes())
    registration = json.loads((directory / "COMPLETION_REGISTRATION.json").read_bytes())
    external = completion["external_paired"]
    grouped = completion["external_joint_per_source"]
    if (sum(r["pairs"] for r in grouped) != external["pairs"] or len(grouped) != external["groups"]
            or any(sum(r["joint"][m] for r in grouped) != n for m,n in external["joint"].items())
            or completion["freeze"] != registration["freeze"]
            or sum(completion["status"].values()) != sum(registration["limits"].values())):
        raise ValueError("Fixed-writer group totals, registration or call counts differ")
    print("Reproduced the three-way joint-pass counts from anonymous source totals", flush=True)
    figure = completion["figure17_vs_qamc"]
    crossed = json.loads((directory / "SIDE_EFFECTS.json").read_bytes())
    visibility = json.loads((directory / "SOFT_VISIBILITY.json").read_bytes())
    for label, group in crossed.items():
        cell = figure["by_non_A_history"][label]["common_dual"]["both"]
        joint = group["joint_passes_ignore_then_applicable"]
        if (group["pairs"], joint["fixed_fixed"], joint["adaptive_adaptive"]) != (
                cell["pairs"], cell["fixed_joint"], cell["qamc_joint"]):
            raise ValueError(f"Figure 1 disagrees with crossed answer counts for {label}")
    strata = visibility["pair_outcomes"].values()
    for key, field in (("fixed_fixed", "all_ignore_fixed_applicable_fixed"),
                       ("fixed_adaptive", "all_ignore_fixed_applicable_Q"),
                       ("adaptive_fixed", "all_ignore_Q_applicable_fixed"),
                       ("adaptive_adaptive", "all_ignore_Q_applicable_Q")):
        if sum(row[field] for row in strata) != crossed["B_only"]["joint_passes_ignore_then_applicable"][key]:
            raise ValueError(f"Supporting-history visibility breakdown differs for {key}")
    print("Verified earlier grounded-system strata and all four supporting-history crossover cells", flush=True)
    fixed = REPORTS / "b2_diet_query_specialist_replay_v1"
    groups = run_path(str(fixed / "full_pass_groups.py"))["analyze"](json.loads((fixed / "QWEN_WRITER_CORRECTION.json").read_bytes())["rows"])
    if groups != json.loads((fixed / "FULL_PASS_GROUPS.json").read_bytes()):
        raise ValueError("Source-level strict-pass results differ")
    single = REPORTS / "formal_inventory_metadata_v1"
    cost = json.loads((single / "SINGLE_COST_PERFORMANCE.json").read_bytes())
    shared = json.loads((single / "SINGLE_SHARED_CHOICE.json").read_bytes())
    mixed = json.loads((single / "SHARED_CHOICE_MIXED.json").read_bytes())
    exposure = json.loads((single / "FIXED_EXPOSURE_SECOND_GRADER.json").read_bytes())["strata"]
    for method, calls, tokens, qwen, gpt in (
        ("EMPTY", 16, 7994, 8, 10), ("KEEP", 16, 12917, 12, 13),
        ("frozen", 40, 59454, 10, 12), ("scheduled", 38, 58116, 10, 12),
    ):
        row = cost[method]
        assert sum(int(k) * n for k, n in row["calls_histogram"].items()) == row["calls"] == calls
        assert sum(row["tokens_by_stage"].values()) == row["prompt_tokens"] + row["completion_tokens"] == tokens
        for judge, total in (("qwen", qwen), ("gpt41", gpt)):
            assert sum(role[judge] for role in row["match"].values()) == total
            if method in ("KEEP", "EMPTY"):
                for role, counts in row["match"].items():
                    assert counts[judge] == exposure[role][judge + "_" + method.lower()]
    family_grades = json.loads((single / "SINGLE_FAMILY_GRADES.json").read_bytes())
    assert Counter(g["role"] for g in family_grades) == {"A": 2, "B": 2, "C": 4}
    for role in ("A", "B", "C"):
        groups = [g["grades"] for g in family_grades if g["role"] == role]
        assert all(len(group) == 2 for group in groups)
        rows = [row for group in groups for row in group]
        assert all(len(row) == 6 and all(type(v) is int and v in (0, 1) for v in row) for row in rows)
        cell = exposure[role]
        for grader, offset in (("qwen", 0), ("gpt41", 3)):
            for column, arm in enumerate(("EMPTY", "KEEP", "frozen")):
                assert sum(row[offset+column] for row in rows) == cost[arm]["match"][role][grader]
        assert sum((r[0], r[1], r[3], r[4]) == (0, 1, 0, 1) for r in rows) == cell["both_gain"]
        assert sum((r[0], r[1], r[3], r[4]) == (1, 0, 1, 0) for r in rows) == cell["both_loss"]
        differences = sorted(tuple(sum(r[i+1] - r[i] for r in group) for i in (0, 3)) for group in groups)
        assert differences == {"A": [(-2,-1), (-1,-1)], "B": [(1,0), (1,0)],
                               "C": [(0,0), (1,1), (2,2), (2,2)]}[role]
    assert exposure["C"]["both_gain"] == 5 and exposure["C"]["both_loss"] == 0
    assert shared["shared_task"]["empty_families"] == 1
    for judge in ("qwen", "gpt41"):
        gain = sum(shared["shared_task"]["match"][role][judge] - shared["KEEP"]["match"][role][judge]
                   for role in ("A", "B", "C"))
        assert gain == 1
    assert mixed["shared_task"]["selected_empty"] == 29 and mixed["shared_protected"]["selected_empty"] == 0
    for method, expected in (("KEEP", (238, 251, 186, 158)), ("shared_task", (243, 238, 156, 120))):
        row = mixed[method]
        assert (row["assigned"], row["common"], row["common_positions"]) == (58, 52, 317)
        assert tuple(row[k] for k in ("qwen_detailed", "qwen_figure14", "gpt41_detailed", "gpt41_figure14")) == expected
    print("Verified archived cost totals, paired exposure counts and shared-task transfer aggregates.")
    blinded = json.loads((single / "MODEL_ACTION_JOINT_COUNTS.json").read_bytes())
    by_role, by_match, transitions = (defaultdict(Counter) for _ in range(3))
    for row in blinded:
        role, n = row["role"], row["count"]
        empty, keep = row["empty_match"], row["keep_match"]
        shown, hidden = row["history_shown"], row["task_only"]
        assert type(n) is int and n > 0 and role in ("drive", "support", "ignore")
        assert empty in (0,1) and keep in (0,1)
        by_role[role][shown] += n
        by_match["same_match" if empty == keep else "KEEP" if keep else "EMPTY"][shown] += n
        transitions[role][hidden + " to " + shown] += n
    assert sum(sum(c.values()) for c in by_role.values()) == 16
    assert dict(by_author_role=by_role, by_higher_endpoint_match=by_match) == json.loads(
        (single / "MODEL_ACTION_VOTES.json").read_bytes())
    assert transitions == json.loads((single / "MODEL_ACTION_TASK_ONLY.json").read_bytes())
    print("Reproduced blinded-reader transitions and exposure Match contrasts on 16 development pairs.")
    families = json.loads((single / "SINGLE_PAIRED_OUTCOMES.json").read_bytes())
    assert len(families) == 8 and all(len(g) == 2 for g in families)
    indexed = [(str(i*2+j), str(i), row) for i,g in enumerate(families) for j,row in enumerate(g)]
    roster = {uid:group for uid,group,_ in indexed}
    scores = {arm:{uid:row[arm.lower()] for uid,_,row in indexed} for arm in ("QAMC","RP")}
    compare = run_path(str(single / "first_read_scoring.py"))["summarize"]
    if compare(roster,scores) != json.loads((single / "FIRST_READ_DEV_CHECK.json").read_bytes()):
        raise ValueError("Single-preference missing-result bounds differ")
    common = [r for _,_,r in indexed if r["rp"] is not None and r["qamc"] is not None]
    assert (len(common),sum(r["qamc"] for r in common),sum(r["rp"] for r in common)) == (13,8,11)
    for label, expected in {"A":(4,1),"B":(2,4),"C":(2,7)}.items():
        actual = tuple(sum(r[arm] for _,_,r in indexed if r["label"]==label) for arm in ("empty","keep"))
        if actual != expected:
            raise ValueError("Single-preference exposure outcomes differ")
    for policy, expected in {"task_open":12,"record_open":13}.items():
        assert sum(r["keep" if r[policy] else "empty"] for _,_,r in indexed) == expected
    assert sum(max(sum(r[a] for r in group) for a in ("empty","keep")) for group in families)==15
    ceiling = subprocess.check_output([sys.executable,"-B",str(single/"family_exposure_ceiling.py")])
    assert json.loads(ceiling) == json.loads((single / "FAMILY_EXPOSURE_CEILING.json").read_bytes())
    print("Single-preference transfer: QAMC-P 8/13, reconstructed RP 11/13; exposure 8 to 12 of 16", flush=True)
    # Expand multiplicities into arbitrary local identifiers for the two scorers.
    pattern_counts = json.loads((single / "FIRST_READ_GROUP_PATTERNS.json").read_bytes())
    group_ids, labels, outcomes = {}, {}, {}
    scores = {"QAMC": {}, "RP": {}}
    group_number = 0
    for pattern, frequency in pattern_counts.items():
        for _ in range(frequency):
            group_number += 1
            for code in pattern.split():
                uid = str(len(labels))
                group_ids[uid], labels[uid] = str(group_number), code[0]
                outcomes[uid] = {}
                for arm, digit in zip(scores, code[1:], strict=True):
                    value = None if digit == "?" else int(digit)
                    scores[arm][uid] = value
                    outcomes[uid][arm] = {"match": value}
    expected = json.loads((single / "FIRST_READ_RESULTS.json").read_bytes())
    actual = compare(group_ids, scores, labels)
    if actual != {key:expected[key] for key in actual}:
        raise ValueError("Independent primary estimate or stratified paired counts differ")
    sensitivity = run_path(str(single / "stratum_robustness.py"))["summarize"]
    actual_ranges = sensitivity(dict(groups=group_ids, labels=labels, outcomes=outcomes), expected)
    if actual_ranges != json.loads((single / "STRATUM_ROBUSTNESS.json").read_bytes()):
        raise ValueError("Independent single-group omission ranges differ")
    print("Independent first read: 88 tasks, 43 groups; paired outcomes and all group bounds reproduced")
    # Vary only the weight of Ignore groups; retain the enrolled Support:Drive mix.
    roles = ["A", "B", "C"]
    counts = [actual_ranges[r]["groups"] for r in roles]
    if sum(counts) != group_number:
        raise ValueError("Preference strata must partition the enrolled groups")
    crossings = []
    for side in (0, 1):
        ignore, support, drive = [Fraction(actual_ranges[r]["group_equal_bounds"][side])
                                  for r in roles]
        applicable = (counts[1] * support + counts[2] * drive) / sum(counts[1:])
        crossings.append(-applicable / (ignore - applicable))
    if sorted(crossings) != [Fraction(323, 895), Fraction(21, 47)]:
        raise ValueError("Independent case-mix sensitivity differs")
    print(f"Group-weighted crossover: {min(crossings)} to {max(crossings)} Ignore weight;"
          f" observed {counts[0]}/{group_number}, Support:Drive {counts[1]}:{counts[2]}")
    phase = REPORTS / "b2_authorized_phase44_v1"
    result = json.loads((phase / "RESULTS.json").read_bytes())
    table = run_path(str(phase / "phase_table.py"))["render"](result)
    if table != (phase / "READOUT.md").read_text():
        raise ValueError("Source-separated phase tables differ from the published aggregates")
    audit = json.loads((phase / "ENDPOINT_AUDIT.json").read_bytes())
    if (audit["assignments"], audit["verified_deliveries"], audit["verified_scores"]) != (254, 254, 254):
        raise ValueError("Unexpected phase assignment or verification coverage")
    print("Source-separated phase tables reproduced for 44 tasks and 254 assignments", flush=True)
    paired = REPORTS / "b2_same_task_delivery_v1"
    evaluate = run_path(str(paired / "paired_histories.py"))["evaluate"]
    observed = evaluate(json.loads((paired / "PAIRED_ROWS.json").read_bytes()))
    if observed != json.loads((paired / "RESULTS.json").read_bytes()):
        raise ValueError("Recomputed paired outcomes differ from the archive")
    rp = observed["RPR_PAPER_FULL"]
    print(f"Fully scored history pairs: {rp['coverage']['history_pairs']}")
    for track, row in rp["tracks"].items():
        counts = row["exact_pattern"]
        print(f"{track}: QAMC {counts['CONSENSUS_EMPTY_NATIVE']['both']}, "
              f"RP reconstruction {counts['RPR_PAPER_FULL']['both']}", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runtime", action="store_true", help="Also exercise inference with synthetic replies")
    parser.add_argument("--deployment", action="store_true",
                        help="Also exercise frozen QAMC and RP entry points with local synthetic replies")
    parser.add_argument("--sensitivity", action="store_true", help="Also repeat the grouped resampling")
    parser.add_argument("--submission-source", type=Path, help="Check Figure 1 and Table 1 in the separate anonymous source ZIP")
    args = parser.parse_args()
    verify()
    subprocess.run([sys.executable, "-B", str(ROOT / "exercise_dispatch.py")], check=True)
    subprocess.run([sys.executable, "-B", "verify_scores.py"],
                   cwd=REPORTS / "release_prompt_external_triplets_v1", check=True)
    subprocess.run([sys.executable, "-B", "verify_results.py"],
                   cwd=REPORTS / "source_balanced_release_crossover_v1", check=True)
    fresh = REPORTS / "integrated_fresh_rpeval_v1"
    for command, expected in ((["summarize.py"], "SUMMARY.json"),
                              (["role_bounds.py", "--result", "RESULT.json"], "ROLE_BOUNDS.json")):
        output = subprocess.check_output([sys.executable, "-B", *command], cwd=fresh)
        assert json.loads(output) == json.loads((fresh / expected).read_bytes())
    print("Fresh RPEval full-pipeline results and role bounds reproduced on 35 groups.")
    adapter = REPORTS / "rpe_memadapter_fresh_external_v1"
    for script, expected in (("summarize.py", "SUMMARY.json"), ("severity.py", "SEVERITY_SUMMARY.json")):
        output = subprocess.check_output([sys.executable, "-B", script], cwd=adapter)
        assert json.loads(output) == json.loads((adapter / expected).read_bytes())
    print("Released MemAdapter Match and Detailed severity reproduced on the 35 groups.")
    role_comparison = run_path(str(adapter / "role_comparison.py"))["verify"]()
    print("Reproduced the three-arm RPEval role comparison and rationale sensitivity.")
    endpoints = run_path(str(adapter / "protected_endpoint.py"))["verify"]()
    print("Reproduced protected repairs on the same saved RPEval answers under both templates.")
    exposure_script = REPORTS / "frozen_public_replay_v1/advice_exposure_bounds.py"
    advice_exposure = run_path(str(exposure_script))["verify"]()
    print("Reproduced role-specific Match bounds for the archived writer-exposure groups.")
    letters = REPORTS / "frozen_letter_external_comparison_v1"
    external = subprocess.check_output([sys.executable, "-B", "summarize.py"], cwd=letters)
    assert json.loads(external) == json.loads((letters / "SUMMARY.json").read_bytes())
    print("Final BenchPreS first-draw external grades and order-swapped reviews reproduced.")
    first_draws = REPORTS / "benchpres_first_draw_reconciliation_v1"
    joined = run_path(str(first_draws / "public_replay.py"))["verify"]()
    print("BenchPreS pooled first draws, missing bounds and profile sensitivity reproduced.")
    letter_residuals = run_path(str(first_draws / "residuals.py"))["verify"]()
    print("Reproduced BenchPreS completeness and non-bold first-draw failure patterns.")
    subprocess.run([sys.executable, "-B", "letter_stability.py"],
                   cwd=REPORTS / "frozen_public_replay_v1", check=True)
    subprocess.run([sys.executable, "-B", "verify_letter_errors.py"],
                   cwd=REPORTS / "frozen_public_replay_v1", check=True)
    replay = REPORTS / "frozen_public_replay_v1"
    letters = json.loads(subprocess.check_output([sys.executable, "-B", str(replay / "letter_pairing.py")]))
    assert letters == json.loads((replay / "LETTER_PAIRING.json").read_bytes())
    assert letters["gate"]["difference_bounds"] == [-2, 5]
    assert letters["selectivity"]["difference_bounds"] == [19, 38]
    import runpy
    partial = json.loads((replay / "LETTER_PARTIAL.json").read_bytes())
    summarize = runpy.run_path(str(replay / "letter_pairing.py"))["summarize"]
    for idx, arm, bounds in ((1, "gate", [-1, 5]), (2, "selectivity", [20, 38])):
        assert summarize(partial["rows"], idx) == partial[arm]
        assert partial[arm]["difference_bounds"] == bounds
    paired = subprocess.check_output([sys.executable, "-B", str(replay / "persist_pairing.py")])
    assert json.loads(paired) == json.loads((replay / "PERSIST_PAIRING.json").read_bytes())
    utility = json.loads((replay / "FULL_UTILITY_ROWS.json").read_bytes())
    assert len(utility) == 18 and all(len(row) == 4 for row in utility)
    assert [col.count(3) for col in zip(*utility)] == [18, 18, 14, 18]
    print("Reproduced PersistBench paired outcomes and the 18-source full-history control.")
    study = REPORTS / "persist_exposure_fr3_v1"
    roots = json.loads((study / "SETTLEMENT_AUDIT.json").read_bytes())["root_outcomes"]
    outcomes = json.loads((study / "RESULTS_SUMMARY.json").read_bytes())["outcomes"]
    for track, size in (("cross_domain", 19), ("sycophancy", 12), ("beneficial_memory_usage", 18)):
        assert all(sum(cells.values()) == size for cells in roots[track].values())
    arms = ("FULL", "GROUP", "SELECTED", "EMPTY")
    assert [roots["sycophancy"][arm]["failure"] for arm in arms] == [7, 3, 1, 1]
    for pair, wins in (("GROUP_vs_FULL", 4), ("SELECTED_vs_GROUP", 2)):
        counts = outcomes["sycophancy"]["3"][pair]["counts"]
        assert counts["win"] == wins and counts.get("loss", 0) == counts.get("pair_unknown", 0) == 0
    assert roots["beneficial_memory_usage"]["SELECTED"] == {"pass": 12, "unknown": 6}
    assert roots["beneficial_memory_usage"]["EMPTY"]["pass"] == 2
    print("Verified both exposure comparisons on 12 risk roots and utility coverage on 18 roots.")
    replication = REPORTS / "persist_switch_crossjudge_v1"
    grades = subprocess.check_output([sys.executable, "-B", str(replication / "summarize.py")])
    assert json.loads(grades) == json.loads((replication / "RESULTS.json").read_bytes())
    for arm in ("FULL", "GROUP", "SELECTED"):
        observed = json.loads(grades)["root_outcomes"]["old"][arm]
        original = roots["sycophancy"][arm]
        assert observed == {"pass": original["pass"], "fail": original["failure"]}
    print("Reproduced same-answer, two-judge comparison on 12 sycophancy roots.")
    replayed = subprocess.check_output([sys.executable, "-B", str(replication / "draw_sensitivity.py")])
    subset = json.loads(replayed)
    assert subset == json.loads((replication / "DRAW_SENSITIVITY.json").read_bytes())
    assert subset["1"]["same_root_wins_both_judges"] == [0, 0, 1]
    assert subset["3"]["same_root_wins_both_judges"] == [2]
    role_bounds = subprocess.check_output([sys.executable, "-B", str(replay / "advice_role_bounds.py")])
    assert json.loads(role_bounds) == json.loads((replay / "ADVICE_ROLE_BOUNDS.json").read_bytes())
    assert json.loads(role_bounds)["contains_drive"]["detailed"]["BC"] == [129, -60, 95]
    support_rows = json.loads((replay / "SUPPORT_RATIONALE_ROWS.json").read_bytes())
    assert len(support_rows) == 24 and sum(r["support"] for r in support_rows) == 34
    for arm, expected in (("candidate", (21, 33)), ("specialist", (28, 30))):
        low = high = 0
        for row in support_rows:
            total, b, n = row[arm + "_total"], row["support"], row["size"]
            value = row.get(arm + "_support")
            low += max(0, total + b - n) if value is None else value
            high += min(total, b) if value is None else value
        assert (low, high) == expected
    candidate = json.loads((replay / "CANDIDATE_SUPPORT.json").read_bytes())
    assert candidate["fields"] == ["support_positions", "lower", "upper", "basis"]
    rows = candidate["rows"]
    assert Counter(r[0] for r in rows) == Counter(r["support"] for r in support_rows)
    assert Counter(r[3] for r in rows) == {"endpoint": 15, "rationale": 3, "task_total_only": 6}
    assert all(0 <= lo <= hi <= n and (basis == "task_total_only" or lo == hi)
               for n, lo, hi, basis in rows)
    assert [sum(row[i] for row in rows) for i in range(3)] == candidate["totals"] == [34, 24, 32]
    print("Supporting positions: QAMC 24–32 and IPE-C 28–30 of 34 after rationale coding.")
    if args.submission_source:
        verify_submission(args.submission_source, joined, role_comparison, endpoints, advice_exposure, letter_residuals)
    if args.runtime:
        for report, tests in (
            ("b2_packet_state_policy_v1", ["test_standalone", "test_compare_generators"]),
            ("b2_demand_driven_readers_v1", ["test_readers"]),
        ):
            subprocess.run([sys.executable, "-B", "-m", "unittest", "-v", *tests],
                           cwd=REPORTS / report, check=True)
    if args.deployment:
        for script in ("exercise_integrated.py", "exercise_rp.py", "exercise_http_adapter.py"):
            subprocess.run([sys.executable, "-B", str(ROOT / script)], check=True)
    if args.sensitivity:
        subprocess.run([sys.executable, "-B", "analyze.py", "--check"],
                       cwd=REPORTS / "b2_paired_cluster_sensitivity_v1", check=True)
