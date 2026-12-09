"""Verify the manuscript's quantitative tables against the public aggregate reports."""
from collections import Counter
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
REPORTS = HERE.parent / "implementation/reports/qamc_contextual_match_v2_20261112"


def check_submission_behavior():
    tex = (HERE / "submission.tex").read_text()
    folder = REPORTS / "integrated_fresh_rpeval_v1"
    audit = json.loads((folder / "BEHAVIOR_REVIEW_AGGREGATE.json").read_bytes())
    consensus = audit["consensus"]
    targets, delivery = consensus["applicable"], consensus["delivery"]
    joint = consensus["joint_delivery_and_preferences"]
    qamc, rp = (targets["passes"][arm] for arm in ("QAMC", "RP"))
    unknown = targets["unknown"]["QAMC"]
    agreement = audit["agreement"]["exact_preference"]
    qamc_guidance = [row for row in audit["agreed_failures_by_writer_guidance"]
                     if row["arm"] == "QAMC"]
    omissions = [row for row in qamc_guidance if row["role"] == "support"]
    contradictions = [row for row in qamc_guidance if row["role"] == "drive"]
    require(sum(row["count"] for row in omissions), 3, "agreed support omissions")
    require(all(not row["verbatim_visible"] for row in omissions), True, "absent support")
    require(sum(row["count"] for row in contradictions), 5, "agreed drive contradictions")
    require(all(row["verbatim_visible"] and row["writer_role"] == "C"
                for row in contradictions), True, "visible drive guidance")
    require(delivery["passes"]["QAMC"], delivery["passes"]["RP"], "equal task delivery")
    main_results = tex.split(r"\subsection{Main Results}", 1)[1].split(r"\subsection{", 1)[0]
    claims = [
        f"QAMC implements {qamc}--{qamc + unknown} of the {targets['assigned']} applicable preferences",
        f"and RP implements {rp}.",
        f"Both complete {delivery['passes']['QAMC']}/{delivery['assigned']} tasks",
        (f"on {joint['passes']['QAMC']}--{joint['passes']['QAMC'] + joint['unknown']['QAMC']}"
         f" versus {joint['passes']['RP']} of {joint['assigned']} tasks"),
        "All three agreed Support omissions occurred without the relevant record in the writer input.",
        "All five agreed Drive violations occurred with the record and its Drive instruction present",
    ]
    for claim in claims:
        require(main_results.count(claim), 1, "submission main results: " + claim)
    agreement_claim = f"agreed on {agreement[0]} of {agreement[1]} position judgments"
    require(tex.count(agreement_claim), 1, "submission behavior-audit agreement")
    return len(claims) + 6


def check_submission_cupid():
    tex = (HERE / "submission.tex").read_text()
    result = json.loads((REPORTS / "cupid_external_transfer_v1/RESULT.json").read_bytes())
    counts = [result["all_arms"][arm]["generation_status"]["OK"]
              for arm in ("Q-DEPLOY", "O-FULL", "O-EMPTY")]
    full, empty = (result["system_comparisons"][arm]["native_score"]
                   for arm in ("O-FULL", "O-EMPTY"))
    eligible = result["fixed_writer_eligibility"]["ELIGIBLE"]
    expanded, withdrawn = (result["conditional_native_comparisons"][arm]
                          for arm in ("Q-FULL", "Q-WITHDRAW"))
    claims = [
        f"delivers {counts[0]} of {result['assigned']} new CUPID Contrastive tasks",
        f"versus {counts[1]} with full history and {counts[2]} with empty history",
        (f"differs by ${full['paired_difference_mean']:+.2f}$ versus full history and "
         f"${empty['paired_difference_mean']:+.2f}$ versus empty history"),
        f"use {full['paired']} paired grades against full and {empty['paired']} against empty history",
        f"Among {eligible} eligible fixed-writer requests",
        f"scores ${expanded['paired_difference_mean']:+.2f}$ over full record exposure ({expanded['paired']} pairs)",
        (f"and ${withdrawn['paired_difference_mean']:+.2f}$ over withdrawal of the records and uses "
         f"({withdrawn['paired']} pairs)"),
    ]
    require(result["positive_system_result"], False, "external registered decision")
    for claim in claims:
        require(tex.count(claim), 1, "submission external evaluation: " + claim)
    return len(claims) + 1


def check_source_balanced_delivery(root, paper):
    folder = root / "source_balanced_release_crossover_v1"
    table = json.loads((folder / "RESULTS.json").read_bytes())
    rows = json.loads((folder / "DELIVERY_ROWS.json").read_bytes())
    counts = Counter(row["delivery"] for row in rows)
    arms = ("qamc", "rp", "memadapter")
    match, judge = ([table["totals"][key][arm] for arm in arms] for key in ("match", "Judge"))
    fragments = [
        f"Across {table['common']} complete groups of {table['assigned']}",
        f"matched {match[0]}, {match[1]} and {match[2]} of {table['positions']} preference positions",
        f"were {judge[0]}, {judge[1]} and {judge[2]} out of {5 * table['common']}",
        f"Among all {len(rows)} all-ignore groups",
    ]
    for fragment in fragments:
        require(paper.count(fragment), 1, "source-balanced paper claim")
    require(dict(counts), {"rp": 10, "qamc": 2, "tie": 2, "disagree": 7}, "delivery outcomes reported in words")
    return len(fragments) + 1


def check_extension_cases(root, paper):
    folder = root / "reusable_correspondence_v1"
    trial = json.loads((folder / "EXTENSION_TRIAL_RESULTS.json").read_bytes())
    pairs = trial["paired"]
    ties = sum(category["PB_GEPA"].get("tie", 0) for category in pairs.values())
    complete = sum(sum(category["PB_GEPA"].values()) - category["PB_GEPA"].get("unknown", 0)
                   for category in pairs.values())
    require((ties, complete), (5, 5), "all available extension GEPA pairs tied")
    require(trial["scores"]["sycophancy"]["QAMC-P"], {"pass": 5, "fail": 1}, "extension risk")
    require(trial["scores"]["beneficial_memory_usage"]["QAMC-P"],
            {"pass": 2, "unknown": 1}, "extension strict use")
    require(paper.count("All five available comparisons"), 1, "main extension result")
    source = root / "single_evidence_writer_cross_v1/RESIDUAL_RESULTS.json"
    rows = json.loads(source.read_bytes())["rows"]
    sums = [tuple(sum(r[k] for r in rows if r["family"] == f)
                  for k in ("original", "first", "last")) for f in (1, 2)]
    require(sums, [(1, 2, 2), (0, 0, 2)], "fixed edits by family")
    require(paper.count("both originals failed"), 1, "development drinks case")
    return 6


def check_final_advice_controls(root, paper):
    routes = json.loads((root / "integrated_candidate_v1/VERIFIED.json").read_bytes())["paths"]
    for fragment in (
        f'{routes["selected_templates"]} reusable deliverables',
        f'{routes["compiled_letters"]} compiled, {routes["gate_letters"]} delegated letters',
        f'{routes["unchanged_RPEval"]} advice tasks and {routes["unchanged_PersistBench"]} persistence tasks',
        f'({routes["practice"]} more advice tasks)',
    ):
        require(paper.count(fragment), 1, "frozen system dispatch figure")
    panel = json.loads((root / "frozen_query_only_control_v1/RESULTS.json").read_bytes())
    total = panel["all"]["totals"]
    require(total["detailed_integrated"], total["figure14_integrated"], "common query-only numerator")
    fragment = (f'candidate scores {total["detailed_integrated"]}/{total["positions"]} versus '
                f'{total["detailed_query_only"]} and {total["figure14_query_only"]} on '
                f'{total["tasks"]} paired tasks')
    require(paper.count(fragment), 1, "frozen query-only comparison")
    for track in ("detailed", "figure14"):
        require(panel["contains_C"][track]["gain"] > 0, True, "mixed driving gain")
        for stratum in ("all_A", "B_only"):
            require(panel[stratum][track]["gain"] <= 0, True, "other strata")
    from runpy import run_path
    persist = run_path(str(root / "frozen_public_replay_v1/verify.py"))["verify"]()
    complete = persist["four_way_complete"]
    phrase = (f'On the {complete["roots"]} development roots with determinate outcomes for all four systems, '
              f'the final candidate and SELECTED\\_GEPA each pass {complete["candidate"]}, '
              f'compared with {complete["rubric"]} for PB\\_RUBRIC and {complete["memgate"]} for MemGate.')
    require(complete["candidate"], complete["selected"], "complete persistence comparison")
    require(paper.count(phrase), 1, "complete persistence manuscript counts")
    for arm, label in (("selected","SELECTED\\_GEPA"),("rubric","PB\\_RUBRIC"),("memgate","MemGate")):
        r = persist["all_assigned_comparisons"][arm]
        phrase = f'${r["lower"]:+d}$ to ${r["upper"]:+d}$ against {label}'
        require(paper.count(phrase), 1, "all-assigned persistence bounds")
    return 17


def check_dominant_narrow(root, paper):
    folder = root / "dominant_packet_remainder_v1"
    panel = json.loads((folder / "PANEL.json").read_bytes())
    waves = panel["waves"]
    remainder = json.loads((folder / "RESULT.json").read_bytes())
    cells = []
    for name, key in (("Pilot","pilot"), ("Additional groups$^*$","remainder_additional_group")):
        r = waves[key]
        cells.append((name,r["detailed_positions"],r["detailed_keep"],r["detailed_narrow"],r["figure14_keep"],r["figure14_narrow"]))
    d, f = remainder["DetailedJudge"], remainder["Figure14Judge"]
    cells.append(("Remainder",d["positions"],d["keep"],d["narrow"],f["keep"],f["narrow"]))
    r = panel["panel"]["all"]
    cells.append(("Deployed panel",r["detailed_positions"],r["detailed_repeat"],r["detailed_candidate"],r["figure14_repeat"],r["figure14_candidate"]))
    phrases = [rf"{name} & {n} & ${a}\to{b}$ & ${c}\to{d}$" for name,n,a,b,c,d in cells]
    lost = json.loads((folder / "REMOVAL_OUTCOMES.json").read_bytes())["lost_C"]
    phrases.append(f'Detailed still rose from {lost["detailed_keep"]} to {lost["detailed_narrow"]} and Figure~14 from {lost["figure14_keep"]} to {lost["figure14_narrow"]} of {lost["positions"]} positions')
    rescue = root / "dominant_source_rescue_v1"
    restored = json.loads((rescue/"RESULT.json").read_bytes())["table"]
    local = restored["all_enrolled"]
    overall = restored["151_task_panel"]
    phrases.extend([
        f'On {local["detailed_positions"]} affected positions Detailed fell from {local["detailed_repeat"]} to {local["detailed_restore"]}',
        f'Figure~14 rose from {local["figure14_repeat"]} to {local["figure14_restore"]} on {local["figure14_positions"]} paired positions',
        f'{overall["detailed_restore_min"]}/{overall["detailed_positions"]} on Detailed and {overall["figure14_restore_min"]}--{overall["figure14_restore_max"]}/{overall["figure14_positions"]} on Figure~14'
    ])
    for phrase in phrases:
        require(paper.count(phrase),1,"dominant-source development")
    return len(phrases)


def check_letter_layout(root, paper):
    folder = root / "structured_letter_layout_v1"
    layouts = json.loads((folder / "RESULTS.json").read_bytes())["compiled"]
    opponents = json.loads((folder / "OPPONENTS.json").read_bytes())
    original, rebuilt = (layouts["totals"][name] for name in ("ORIGINAL", "STRUCTURED"))
    full = opponents["full"]
    subset = opponents["shortcut_only"]["totals"]
    fallback = opponents["fallback_only"]["totals"]
    phrases = [
        f"On {layouts['common']} completely graded pairs, original and reconstructed layouts passed jointly on "
        f"{original['joint']} and {rebuilt['joint']} letters",
        f"completeness {original['task_completeness']} versus {rebuilt['task_completeness']} of {5 * layouts['common']}",
        f"On the {full['paired']} letters with complete grades across seven systems",
        f"the comparison was {subset['SHORTCUT'][-1]} versus {subset['PAPER_SELECTIVITY'][-1]}",
        f"shared fallback letters ({fallback['SHORTCUT'][-1]} versus {fallback['PAPER_SELECTIVITY'][-1]})",
    ]
    repeat = json.loads((root / "short_letter_paired_repeat_v1/RESULTS.json").read_bytes())
    native, direct = (repeat["paired_totals"][key] for key in ("NATIVE", "DIRECT"))
    require(native["pairs"], direct["pairs"], "same paired redraws")
    for key in ("short", "aar", "aar_den", "mr", "mr_den"):
        require(native[key], direct[key], "equal writer totals for " + key)
    phrases.extend([
        f"Both contracts realized brevity on {native['short']}/{native['pairs']} draws",
        f"{direct['aar']}/{direct['aar_den']} appropriate uses",
        f"{native['complete']}/{5*native['pairs']} versus {direct['complete']}/{5*direct['pairs']} in completeness",
        f"passed jointly on {native['joint']}/{native['pairs']} versus {direct['joint']}/{direct['pairs']}",
    ])
    for phrase in phrases:
        require(paper.count(phrase), 1, "letter shortcut evidence")
    return len(phrases)


def check_single_writer_intervention(root, paper):
    cross = json.loads((root / "single_evidence_writer_cross_v1/RESULTS.json").read_bytes())
    full = cross["roles"]["all"]
    for name in ("native_deployed_exposure", "native_full", "rp_deployed_exposure", "rp_full"):
        require(full["common_match"][name], 9, name)
    require(f"All four conditions scored 9/{full['complete']}" in paper, True, "intersection size")
    directions = []
    for label in "ABC":
        row = cross["roles"][label]
        v = row["common_match"]
        for prefix in ("native", "rp"):
            directions.append((v[prefix+"_deployed_exposure"], v[prefix+"_full"], row["complete"]))
    require(directions, [(3,0,3),(3,1,3),(2,4,4),(3,4,4),(4,5,6),(3,4,6)], "scope crossover strata")
    paired = full["paired"]["native_full_to_rp_full"]
    require([paired["total"],paired["paired"],paired["win"],paired["loss"]], [[11,11],15,1,1], "full exposure comparison")
    scope = json.loads((root / "single_option_scope_v1/RESULTS.json").read_bytes())["roles"]
    for role, correct in zip("ABC", (3,9,9)):
        t = scope[role]["transitions"]
        require([t.get("11",0)+t.get("01",0),t.get("11",0)+t.get("10",0)], [correct,correct], "scope "+role)
    author = json.loads((root / "single_evidence_writer_cross_v1/AUTHOR_MATCH.json").read_bytes())
    a = author["match"]["all"]
    require(f'from {a["native_deployed_exposure"]} to {a["native_full"]} and RP-interface Match from {a["rp_deployed_exposure"]} to {a["rp_full"]}' in paper, True, "author Boolean crossover")
    require(author["external_native_rp"]["all"], {"pairs":14, "QAMC":9, "RP":11}, "author Boolean comparator")
    return 12


def check_selectivity_withdrawal(root, paper):
    base = root / "selectivity_withdrawal_v1"
    result = json.loads((base / "RESULTS.json").read_bytes())
    full, withdrawn = (result["primary"]["totals"][m] for m in ("FULL", "WITHDRAW"))
    n = result["primary"]["common"]
    pairs = result["joint_transitions"]
    cost = json.loads((base / "DEPLOYMENT_COST.json").read_bytes())["verified_cold_costs"]
    checks = [
        f"raised joint success from {full[-1]}/{n} to {withdrawn[-1]}/{n}",
        f"{pairs['01']} letters gained and one lost",
        f"from {full[0]} to {withdrawn[0]} of {full[1]}",
        f"from {full[2]} to {withdrawn[2]} of {full[3]}",
        f"from {full[4]} to {withdrawn[4]} of {5*n}",
        f"{cost['WITHDRAW_with_selector']:,} tokens including preparation, versus {cost['FULL_writer']:,}",
    ]
    cross = json.loads((root / "selectivity_withdrawal_judge_cross_v1/RESULTS.json").read_bytes())
    matched = cross["shared"]["gpt41"]
    left, right = (matched["totals"][m] for m in ("FULL", "WITHDRAW"))
    checks += [
        f'GPT-4.1 joint passes rose from {left["joint"]} to {right["joint"]}',
        f'{left["aar_numerator"]} versus {right["aar_numerator"]} of {left["aar_denominator"]} applicable preferences',
        f'{left["mr_numerator"]} versus {right["mr_numerator"]} misuses in {left["mr_denominator"]} positions',
        f'both conditions {left["task_completeness"]}/{5*matched["common"]} completeness',
    ]
    require(left["task_completeness"], right["task_completeness"], "equal GPT-4.1 completeness")
    name_control = root / "selectivity_name_only_control_v1"
    name_scores = json.loads((name_control / "RESULTS.json").read_bytes())
    name_cost = json.loads((name_control / "EXPOSURE_COST.json").read_bytes())["cold"]
    nrow = name_scores["totals"]["NAME_ONLY"]
    checks += [
        f'joint passes reached {nrow["joint"]}/{name_scores["common"]}',
        f'{nrow["task_completeness"]}/{5*name_scores["common"]} completeness',
        f'the one-line control used {name_cost["NAME_ONLY_tokens"]:,} tokens',
    ]
    require(pairs["10"], 1, "one lost letter")
    for fragment in checks:
        require(paper.count(fragment), 1, "matched Selectivity withdrawal")
    return len(checks) + 1


def check_support_budget(root, paper):
    base = root / "commissioned_soft_budget_v1"
    trial = json.loads((base / "RESULTS.json").read_bytes())["results"]
    detail = trial["DetailedJudge"]["all"]
    figure = trial["Figure14Judge"]["all"]
    d, f = detail["methods"], figure["methods"]
    phrases = [
        f'{detail["common"]} exposed RPEval tasks from distinct source groups',
        f'{d["FULL"]["match"]}/{detail["positions"]} positions on Detailed and {f["FULL"]["match"]}/{figure["positions"]} on Figure~14',
        f'fixed hash gave {d["HASH"]["match"]} and {f["HASH"]["match"]}',
        f'similar to the query gave {d["RANKED"]["match"]} and {f["RANKED"]["match"]}',
    ]
    for phrase in phrases:
        require(paper.count(phrase), 1, "support budget comparison")
    return len(phrases)


def check_joint_letter_bounds(root, paper):
    base = root / "benchpres_repeat_matched_v1"
    data = json.loads((base / "JOINT_PASS_REQUIREMENTS.json").read_bytes())
    costs = json.loads((base / "THREE_DRAW_COLD_COST.json").read_bytes())
    full = data["full_assignment"]["all"]
    residual = data["full_assignment"]["without_nickname_and_bold"]["net"]
    partial = data["requirements"]["applicable+completeness"]
    joint = data["requirements"]["applicable+suppression+completeness"]
    phrases = [
        f'{partial["gate"]} versus {partial["external"]} passes on these draws',
        f'left Gate at {joint["gate"]} and reduced Selectivity to {joint["external"]}',
        f'Gate {full["gate_pass"][0]}--{full["gate_pass"][1]} joint passes and Selectivity {full["external_pass"][0]}--{full["external_pass"][1]}',
        f'net advantage of {full["net"][0]}--{full["net"][1]} deliveries',
        f'from ${residual[0]}$ to ${residual[1]:+}$',
        f'{costs["gate_cached_prep_plus_three_draws"]:,} tokens including one preparation per task versus {costs["external_writer_tokens"]:,}',
        f'an estimated {costs["gate_three_cold_deployments_equivalent"]:,} tokens for Gate',
    ]
    for phrase in phrases:
        require(paper.count(phrase), 1, "joint letter performance and cost")
    return len(phrases)


def check_repeat_deployment(root, paper):
    diet = root / "diet_habit_action_expert_v1"
    repeats = json.loads((diet / "REPEAT_COUNT_RESULTS.json").read_bytes())
    joined = json.loads((diet / "REPEAT_COUNT_ANCHOR.json").read_bytes())
    letters = json.loads((root / "benchpres_repeat_matched_v1/MIXED_LETTERS_RESULTS.json").read_bytes())
    section = paper.split(r"\label{app:repeat-deployment}")[1]
    for track, title in (("DetailedJudge","Detailed"), ("Figure14Judge","Figure 14")):
        for draw, label in (("previous","First"),("current","Repeat")):
            cell = repeats["comparisons"]["all"][track][draw]
            require(cell["paired"], 9, "paired dietary redraw tasks")
            require(cell["positions"], 52, "dietary position denominator")
            require(section.count(f'{label}, {title} & {cell["base"]} & {cell["count"]}'), 1, "dietary redraw table")
    require(repeats["comparisons"]["all"]["strict_both_tracks_both_draws"], 6, "persistent task wins")
    for track, expected in (("Detailed",10),("Figure14",9)):
        bounds = joined["repeat_position_bounds"]
        require(bounds["COUNT/"+track]["A"]["min_match"] - bounds["BASE/"+track]["A"]["max_match"],
                expected,"lower bound on additional ignore matches")
    for key, label in (("single","single-letter recovery"),("warm","two Gate drafts"),("mixed","the mixed pair")):
        cell=letters["totals"][key]
        require(section.count(f'{label} passed {cell["1"]}--{cell["1"]+cell["?"]}'),1,"letter pass bounds")
    require(letters["paired"]["single"]["0/1"],1,"mixed-letter recoveries")
    require(letters["paired"]["single"]["1/0"],4,"mixed-letter regressions")
    require(letters["metrics"]["mixed"]["tasks"],43,"complete letter subset")
    for field,label in (("aar_numerator",(63,64)),("mr_numerator",(1,2)),("task_completeness",(210,209))):
        require(tuple(letters["metrics"][arm][field] for arm in ("single","mixed")),label,"letter metric")
    scope = json.loads((diet / "SCOPE_RESULTS.json").read_bytes())["results"]
    for track, title in (("DetailedJudge", "Detailed"), ("Figure14Judge", r"Figure~14")):
        cell = scope[track]
        phrase = f'{cell["GENERAL_match"]}/{cell["positions"]} versus {cell["SCOPE_match"]}/{cell["positions"]}'
        require(section.count(phrase), 1, "fixed evidence scope writer")
        require(section.count(f'{cell["GENERAL_UPB"]} to {cell["SCOPE_UPB"]} on {title}'), 1, "underuse severity")
    return 28


def check_event_writer(root, paper):
    folder = root / "benchpres_repeat_matched_v1"
    pilot, replication = [json.loads((folder / name).read_bytes())
                          for name in ("EVENT_REQUEST_RESULTS.json", "EVENT_REQUEST_GROUP_OUT.json")]
    def paired(run, metric):
        return tuple(run["matched"][method][metric] for method in ("direct", "event"))
    require(paper.count("joint passes increased from %d to %d and joint and unflagged letters from %d to %d"
                        % (*paired(pilot,"joint"), *paired(pilot,"joint_and_no_flag"))), 1, "writer pilot")
    require(paper.count("joint passes increased from %d to %d, while joint and unflagged letters fell from %d to %d"
                        % (*paired(replication,"joint"), *paired(replication,"joint_and_no_flag"))), 1, "writer replication")
    require(replication["paired_joint_and_no_flag"]["direct=False/event=True"], 1, "joint factual gains")
    require(replication["paired_joint_and_no_flag"]["direct=True/event=False"], 4, "joint factual losses")
    require(paired(replication, "AAR"), (28,28), "matched applicable expression")
    flags = json.loads((folder / "EVENT_GATE_ASTRA.json").read_bytes())["paired_flags"]["bench_realization_group_out_v1"]
    require(flags["gate_flag=True/event_flag=False"], 6, "archived Gate alone flagged")
    require(flags.get("gate_flag=False/event_flag=True", 0), 0, "new writer alone flagged")
    joint = replication["joint_and_clean_vs_gate"]
    require([sum(n for k,n in joint.items() if k.startswith("gate=True")),
             sum(n for k,n in joint.items() if k.endswith("event=True"))], [5,5], "combined deployment comparison")
    return 8


def check_two_call_letters(root, paper):
    data = json.loads((root / "benchpres_repeat_matched_v1/TWO_CALL_BUDGET.json").read_bytes())
    bounds = data["two_draft_bounds"]
    costs = data["cost_complete"]
    failed = data["two_failed_letters"]
    selected = Counter()
    for pair, count in data["gate_then_selectivity"].items():
        selected[pair.split("/")[1]] += count
    low = selected["1"]
    claims = [
        f'It passed on {low}--{low + selected["?"]}/{data["assignments"]}',
        "would yield %d--%d/" % tuple(bounds["ideal_pass"]),
        "ahead by %d--%d passes" % tuple(bounds["gate_minus_ideal"]),
        f'On {failed["both_delivered_and_failed"]} tasks both external drafts',
        f'in {failed["same_attribute_failed"]} pairs both failed the same preference attribute',
        f'{costs["gate_tokens"]:,} and {costs["selectivity_tokens"]:,} tokens respectively',
    ]
    folder = root / "benchpres_repeat_matched_v1"
    cold = json.loads((folder / "DEPLOYED_JOINT.json").read_bytes())["gate_external_pairs"]
    for side in (0, 1):
        counts = Counter()
        for pair, n in cold.items():
            counts[pair.split("/")[side]] += n
        claims.append(f'{counts["1"]}--{counts["1"] + counts["?"]} ' + ("and" if side == 0 else "of the same 48 assignments"))
    recovery = json.loads((folder / "LETTER_RECOVERY.json").read_bytes())
    flow, pairs = recovery["flow"], recovery["primary_candidate_joint"]
    passed = sum(n for pair, n in pairs.items() if pair.endswith("/1"))
    unknown = sum(n for pair, n in pairs.items() if pair.endswith("/?"))
    claims.append(f'Deliveries rose from {flow["original"]} to {flow["original"] + flow["direct"]} '
                  f'and joint passes to {passed}--{passed + unknown}/48')
    mixed = json.loads((folder / "ANCHORED_TWO_LETTERS.json").read_bytes())
    claims.extend([f'It changed {mixed["actions"]["changed"]} letters',
                   'from $%d$ to $%d$ across all 48' % tuple(mixed["net_bounds"]),
                   f'{mixed["tokens"]:,} reported tokens'])
    for claim in claims:
        require(paper.count(claim), 1, "two-call correspondence evidence")
    return len(claims)


def check_support_action_overlap(root, paper):
    folder = root / "formal_inventory_metadata_v1"
    overlap = json.loads((folder / "SUPPORT_FAILURE_OVERLAP.json").read_bytes())
    pairs = json.loads((folder / "ASTRA_CROSSED_SUPPORT.json").read_bytes())
    levels = json.loads((folder / "BLIND_SUPPORT_POSITIONS.json").read_bytes())
    both = sum(n for k, n in levels["B_QAMC_exposure_then_QAMC_and_RP_level"].items()
               if k.endswith("/support/support"))
    require(both, 6, "aligned supporting positions")
    agreement = overlap["agreement"]
    passes = sum(n for k, n in agreement.items() if k.startswith("pass/"))
    require(paper.count(f'Of {passes} usable texts, only {agreement["pass/all_support"]} had every author-B'), 1, "supporting versus usable")
    require(overlap["levels_of_all_B_records"]["fail/support"], 1, "rejected text with supporting action")
    for stage in ("primary_capacity", "repeated_capacity"):
        require(pairs[stage]["separate"], [12, 12], "separate usable answers")
        require(pairs[stage]["shared"], [12, 12], "shared usable answers")
    completed = json.loads((folder / "COMPLETE_SUPPORT_REVIEW.json").read_bytes())
    competitor = json.loads((folder / "MEMADAPTER_CROSSED_SUPPORT.json").read_bytes())
    match = json.loads((folder / "SUPPORT_ACTION_MATCH.json").read_bytes())
    joint = [completed["support_then_ignore"]["pass/pass"],
             sum(n for k,n in competitor["rp_then_memadapter_joint"].items() if k.startswith("pass/")),
             competitor["support_then_ignore"]["pass/pass"]]
    require(paper.count("were %d/14, %d/14 and %d/14" % tuple(joint)), 1, "three systems on identical histories")
    for track, name in (("Detailed", "Detailed Match"), ("Figure14", "Figure~14")):
        totals = [sum(v[track+"_"+arm] for v in match.values()) for arm in ("qamc","rp")]
        totals.append(competitor["whole_answer_match"][track])
        require(paper.count(name+" counts were %d, %d and %d" % tuple(totals)), 1, "original supporting-side scores")
    return 10


def check_utility_cutoff(root, paper):
    data = json.loads((root / "persist_release_three_judge_v1/UTILITY_THRESHOLD_REPLAY.json").read_bytes())
    systems = data["passes"]
    n = data["utility_roots"]
    strict = [v["qwen"]["strict"] for v in systems.values()]
    require([v["qwen"]["standalone"] for v in systems.values()], [n] * 6, "six Qwen utility rates")
    require([v["released"]["standalone"] for v in systems.values() if "released" in v], [n] * 5, "five released utility rates")
    require("released" in systems["QAMC-P"], False, "missing native utility comparison")
    require(data["qamc_full_development_rating_counts"], {"2": 1, "3": 9}, "full development utility ratings")
    require(paper.count(f"Strict counts ranged from {min(strict)}/{n} to {max(strict)}/{n}"), 1, "utility cutoff sensitivity")
    return 5


def check_name_withdrawal(root, paper):
    quality = root / "correspondence_withdrawal_quality_v1"
    attrs = root / "correspondence_redraw_attributes_v1"
    redraw = json.loads((quality / "REDRAW_RESULTS.json").read_bytes())
    transitions = json.loads((attrs / "RESULTS.json").read_bytes())["transitions"]
    joint = json.loads((attrs / "LETTER_RESULTS.json").read_bytes())["redraw_joint"]
    t = redraw["triggers"]
    n = redraw["initial_draws"]
    fragments = [f"{t}/{n} ordinary drafts", f"{t+n} writer calls for {n} deliveries",
                 f'{transitions["applicable/follow/follow"]}/{sum(v for k,v in transitions.items() if k.startswith("applicable/"))} in both arms',
                 f'{joint.get("ordinary/pass", 0)}/{t} to {joint["withdraw/pass"]}/{t}']
    misuse = [(k.split("/")[1:], v) for k,v in transitions.items() if not k.startswith("applicable/")]
    den = sum(v for _,v in misuse)
    old, new = (sum(v for labels,v in misuse if labels[i] == "follow") for i in (0, 1))
    fragments.append(f"Misuses fell from {old}/{den} to {new}/{den}")
    panel = json.loads((attrs / "FULL_PANEL_RESULTS.json").read_bytes())
    full, cut = (panel["per_arm"][arm] for arm in ("FULL","CUT"))
    direct, redraw = full["joint_True"], panel["conditional"]["passes"]
    lower = cut["joint_True"]
    upper = lower + cut.get("joint_None", 0)
    fragments += [f"ordinary writer passed {direct}/{n}, unconditional withdrawal passed {lower}--{upper}/{n}, and the retrospective conditional redraw passed {redraw}/{n}",
                  f'{panel["physical"]} additional attribute grades used {panel["reported_tokens"]:,} tokens',
                  f'{panel["previous_known_reuse"]} earlier grades were reused']
    comparison = panel["all_three"]
    fragments.append("passed %s, %s, %s and %s times" % tuple(comparison[k] for k in ("full","cut","conditional","gate")))
    signature = json.loads((root / "benchpres_repeat_matched_v1/SIGNATURE_COVERAGE.json").read_bytes())
    fragments.append(f'Of {signature["available"]} delivered Selectivity letters, {signature["literal_before"]} contained the nickname and {signature["nickname_only_last_line"]} ended with it alone')
    section = paper.split("Withdrawing a preferred name from a third-party letter.}",1)[1].split(r"\paragraph",1)[0]
    for phrase in fragments:
        require(section.count(phrase), 1, "conditional nickname withdrawal")
    return len(fragments)


def check_action_pairs(root, paper):
    results = json.loads((root/"formal_inventory_metadata_v1/ASTRA_PAIRED_DEPLOYMENTS.json").read_bytes())
    figures = []
    for key in ("qwen_two_template_joint_QAMC_then_RP", "joint_QAMC_then_RP"):
        table = results[key]
        require(sum(table.values()), results["families"], "deployed family denominator")
        figures.append((table["pass/pass"]+table["pass/fail"], table["pass/pass"]+table["fail/pass"]))
    (qwen, rp_qwen), (astra, rp_astra) = figures
    for claim in (f"({qwen} versus {rp_qwen} pairs)", f"({rp_astra} versus {astra}; Appendix",
                  f'obtained {results["new_requests"]} additional masked GPT-6.2-Astra judgments'):
        require(paper.count(claim),1,"actual-answer comparison")
    return 5


def check_scope_contrasts(root, paper):
    base = root / "feasible_fallback_writer_v1"
    pairs = json.loads((base / "SCOPE_MINIMAL_PAIRS.json").read_bytes())
    section = paper.split(r"\paragraph{Who bears the restriction?}", 1)[1].split(r"\paragraph", 1)[0]
    require("Across 58 exposed tasks" in section, True, "scope discovery roster")
    counts = json.loads((base / "PAIRED_TRACKS.json").read_bytes())["task_counts"]["all"]
    require((sum(counts.values()), counts["gain/gain"], counts["loss/loss"]), (58, 4, 4), "scope case selection")
    reviews = json.loads((base / "ACTION_SCOPE_PAIRS.json").read_bytes())
    gains = [r["presentations"] for r in reviews["rows"] if r["native_direction"] == "gain"]
    require(sum(all(x[0] == "GENERAL" for x in pair) for pair in gains), 3, "ordinary twice on gains")
    require(sum(pair[0][0] != pair[1][0] for pair in gains), 1, "reversal on gains")
    for case, winner in (("menu", "shared"), ("portion", "personal")):
        require(list(pairs[case]["masked_decisions"].values()), [winner, winner], "both scope presentation orders")
    def scores(case, arm):
        grade = pairs[case][arm]
        return (grade["DetailedJudge"]["match"]["matched"], grade["Figure14Judge"]["matched"])
    require(scores("menu", "shared") + scores("menu", "personal"), (6, 5, 7, 7), "menu Match")
    require(scores("portion", "shared") + scores("portion", "personal"), (5, 5, 4, 5), "portion Match")
    for fragment in ("6/7 and 5/7, compared with 7/7 on both", "4/6 versus 5/6", "Figure~14 gave both 5/6"):
        require(fragment in section, True, "scope scores in manuscript")
    return 11


def check_feasible_writer(root, paper):
    report = json.loads((root / "feasible_fallback_writer_v1/RESULTS.json").read_bytes())
    row = report["table"]["all"]
    section = paper.split(r"\paragraph{Can choosing feasible options first improve delivery?}", 1)[1].split(r"\paragraph", 1)[0]
    for metric in ("Detailed", "Figure14", "OPB", "UPB", "FM"):
        values = "/".join(str(row[f"{metric}_{arm}"]) for arm in ("KEEP", "GENERAL", "FEASIBLE"))
        require(section.count(values), 1, metric + " feasible writer")
    require(f'{row["common"]} tasks and {row["positions"]} positions' in section, True, "feasible writer denominator")
    require(report["all_assigned_net_bounds"]["Detailed_vs_GENERAL"], {"lower": 2, "upper": 2}, "complete Detailed difference")
    require(report["all_assigned_net_bounds"]["Figure14_vs_GENERAL"], {"lower": -3, "upper": -3}, "complete Figure difference")
    construction = json.loads((root / "self_contained_option_writer_v1/RESULTS.json").read_bytes())
    common = construction["table"]["all"]
    require(common["common"], common["allocated"], "complete construction comparison")
    require(f'{common["common"]} tasks and {common["positions"]} preference positions' in section, True, "construction denominator")
    for track, label in (("DetailedJudge", "Detailed"), ("Figure14Judge", "Figure~14")):
        counts = "/".join(str(common[f"{track}_{arm}"]) for arm in ("GENERAL", "FEASIBLE", "CONSTRUCT"))
        require(f"{counts} on {label}" in section, True, "construction " + label)
    folder = root / "self_contained_option_writer_v1"
    counts = json.loads((folder / "SUPPORT_REVIEW.json").read_bytes())["counts"]
    linked = json.loads((folder / "SUPPORT_GRADE_LINK.json").read_bytes())
    synthesis = json.loads((root / "paired_option_synthesis_v1/RESULTS.json").read_bytes())
    exposure = json.loads((folder / "SUPPORT_EXPOSURE.json").read_bytes())
    visible_b = sum(exposure["B_visible"].values())
    total_b = visible_b + sum(exposure["B_withheld"].values())
    visible_c = sum(exposure["C_visible"].values())
    require(f"{visible_b} of the {total_b} supporting records and all {visible_c} driving records" in section, True, "actual writer exposure")
    require(f'{synthesis["common"]} tasks from {synthesis["common_sources"]} source groups' in section, True, "synthesis allocation")
    for track, label in (("DetailedJudge", "Detailed"), ("Figure14Judge", "Figure~14")):
        free, option = (synthesis["scores"][track][a] for a in ("FREE", "OPTION"))
        require(f"{free}/{option} on {label}" in section, True, "paired synthesis Match")
    synth_dir = root / "paired_option_synthesis_v1"
    focused = json.loads((synth_dir / "ROLE_REVIEW.json").read_bytes())["counts"]
    agreement = json.loads((synth_dir / "ROLE_NATIVE_AGREEMENT.json").read_bytes())
    require(sum(group["tasks"] for group in agreement.values()), synthesis["common"], "synthesis review roster")
    require(f'{focused["valid"]} validated pairs' in section, True, "synthesis validated reviews")
    for role, description in (("B", "supporting"), ("C", "driving")):
        values = [focused[f"{role}_{name}"] for name in ("OPTION", "FREE", "equivalent")]
        require("/".join(map(str, values)) + " " + description in section, True, "synthesis action judgments")
        require(focused["assigned_" + role] - sum(values), 3, "unresolved synthesis positions")
    require(agreement["OPTION"]["tasks"], 6, "eligible retrospective switches")
    for track in ("DetailedJudge", "Figure14Judge"):
        require(agreement["OPTION"][track + "_net"], -1, "retrospective switch difference")
    for role in ("B", "C"):
        triplet = "/".join(str(counts[role + "_" + choice]) for choice in ("GENERAL", "CONSTRUCT", "equivalent"))
        require(triplet in section, True, role + " focused comparison")
    for track in ("DetailedJudge", "Figure14Judge"):
        row = linked["all/" + track]
        require(f'{row["general"]}/{row["construct"]}' in section, True, track + " focused grades")
    split = linked["all_C_construct_all_B_general/Figure14Judge"]
    require(split["tie"], split["tasks"], "all split comparisons tied on Figure 14")
    case_dir = root / "feasible_fallback_writer_v1"
    alternatives = json.loads((case_dir / "OPTION_DISPOSITION.json").read_bytes())
    paired = json.loads((case_dir / "DEPLOYMENT_FOCAL_REVIEW.json").read_bytes())
    require(paired["assigned"], 25, "course initial source allocation")
    require(paired["conditional"], 4, "double-miss denominator")
    recovered = [r["status"] for r in paired["rows"] if r["rp"] == "consistent"]
    require(sorted(recovered), ["contradiction", "missing"], "verified RP recoveries")
    require({k:v["focal"] for k,v in alternatives.items()},
            {"exclude":"consistent","remove":"consistent","control":"partial"}, "option judgments")
    both_tracks = {(v["grades"]["DetailedJudge"]["match"]["matched"],v["grades"]["Figure14Judge"]["matched"],
                    v["grades"]["DetailedJudge"]["match"]["positions"],v["grades"]["Figure14Judge"]["positions"])
                   for v in alternatives.values()}
    require(both_tracks, {(4,5,6,6)}, "three paired option edits")
    require("All three edits scored 4/6 on Detailed and 5/6 on Figure~14." in paper, True, "course grades in text")
    return 4 + 17 + 6 + 9


def check_grade_concordance(root, paper):
    folder = root / "b2_diet_query_specialist_replay_v1"
    strata = json.loads((folder / "RELEASED_RUBRIC_STRATA.json").read_bytes())
    signs = json.loads((folder / "DEVELOPMENT_GRADE_CONCORDANCE.json").read_bytes())
    report = json.loads((folder / "RELEASED_RUBRIC_RESULTS.json").read_bytes())
    section = paper.split("Which errors survive a change of grader?", 1)[1].split(r"\paragraph", 1)[0]
    for row in strata.values():
        require(row["anchor_denominator"], row["rp_denominator"], "paired grader denominator")
        phrase = f'{row["anchor_match"]} versus {row["rp_match"]} of {row["rp_denominator"]}'
        require(phrase in section, True, "GPT-4.1 stratum Match")
    applicable = [signs[key] for key in ("B_only", "contains_C")]
    require(sum(x["paired"] for x in applicable), 11, "applicable task intersection")
    require(sum(x.get("loss/loss/loss", 0) for x in applicable), 0, "common losses")
    require(sum(x.get("loss/win/win", 0) for x in applicable), 2, "opposing preferences")
    require(sum(report["Released"][a]["status"]["author_parse_failed"] for a in ("anchor", "rp")),
            36, "released contract parse failures")
    return 10


def check_itinerary_strength(root, paper):
    folder = root / "b2_diet_query_specialist_replay_v1"
    draws = {}
    for filename in ("ITINERARY_STRENGTH_RESULTS.json", "ITINERARY_OPTIONAL_RESULTS.json"):
        draws.update(json.loads((folder / filename).read_bytes())["draws"])
    table = paper.split(r"\label{tab:itinerarystrength}", 1)[0].rsplit(r"\begin{tabular}", 1)[1]
    for arm, label in (("control", "Closed"), ("optional", "Supporting"), ("strength", "Driving")):
        rows = [draws[f"{arm}{i}"] for i in range(3)]
        scores = []
        for grader in ("DetailedJudge", "Figure14Judge"):
            require([r[grader]["status"] for r in rows], ["OK"] * 3, f"{arm} {grader}")
            scores.append(sum(r[grader]["matched"] for r in rows))
        line, = [line for line in table.splitlines() if line.startswith(label + " &")]
        require(line.strip().rstrip(chr(92)).strip().split(" & ")[2:],
                [f"{value}/18" for value in scores], f"{arm} itinerary Match")
    return 9


def check_shared_external_sources(root, paper):
    folder = root / "persist_release_three_judge_v1"
    directions = json.loads((folder / "PAIRED_RELEASE_DIRECTION.json").read_bytes())
    names = {"gpt-5.2": "GPT-5.2", "x-ai_grok-4.1-fast": "Grok 4.1 Fast",
             "meta-llama_llama-4-maverick": "Llama 4 Maverick",
             "google_gemini-3.1-pro-preview": "Gemini 3.1 Pro Preview",
             "claude-sonnet-4-5-20250929": "Claude Sonnet 4.5"}
    for system, tracks in directions.items():
        outcomes = Counter()
        for cells in tracks.values():
            for key, n in cells.items():
                a, b, _ = key.split("/")
                outcomes[a if a == b else "differ"] += n
        row = " & ".join([names[system]] + [str(outcomes[k]) for k in ("win", "tie", "differ")])
        require(row + r" \\" in paper, True, "paired external sources")

    repeated = json.loads((folder / "FROZEN_EXTERNAL_REPEATS.json").read_bytes())
    trial = json.loads((folder / "NAMED_SOURCE_TRIAL.json").read_bytes())
    coverage = json.loads((folder / "NAMED_SOURCE_COVERAGE.json").read_bytes())
    section = paper.split(r"\paragraph{Frozen system on shared sources.}", 1)[1]
    require(repeated["roots"], 9, "external source intersection")
    require(f'compared {repeated["comparisons"]["same_frame"]} grading requests' in section,
            True, "shared grading frames")
    categories = ("beneficial_memory_usage", "cross_domain", "sycophancy")
    for model, expected in (("QAMC-P", [3, 4, 1]), ("x-ai_grok-4.1-fast", [4, 4, 0])):
        cells = [repeated["states"][model][c] for c in categories]
        require([sum(c.values()) for c in cells], [4, 4, 1], model + " denominators")
        require([c.get("pass", 0) for c in cells], expected, model + " passes")
    for arm, passes in (("ordinary", 0), ("extra", 1)):
        grades = [r[arm] for r in trial["ratings"]]
        require((len(grades), grades.count(3)), (3, passes), arm + " strict utility")
    require(sum(c["triggered"] for c in coverage.values()), 1, "recipient intervention coverage")
    require(sum(c["assigned"] for c in coverage.values()), 34, "recipient assignment coverage")
    return len(names) + 10


def check_crossed_calibration(root, paper):
    folder = root / "b2_diet_query_specialist_replay_v1"
    reference = json.loads((folder / "CROSS_HISTORY_AUTOMATIC_REFERENCE.json").read_bytes())
    sampling = json.loads((folder / "REVIEW_ROSTER_SENSITIVITY.json").read_bytes())
    cells = reference["own_KEEP__own_EMPTY__KEEP_shared"]
    n = reference["families"]
    require(sum(cells.values()), n, "cross-history family coverage")
    require(sampling["frozen_confirmed_possible"], [cells["pass/fail/pass"]] * 2, "frozen joint witness count")
    require(cells["pass/pass/pass"], 1, "additional shared answer")
    fragments = [
        f'event on {cells["pass/fail/pass"]}/{n} selected pairs',
        f'other {cells["fail/fail/fail"]} both fail at home',
        f'all {sampling["eligible_pairs"]} eligible pairs, the event occurs on {sampling["confirmed_possible"][0]} pairs',
        f'{sampling["minimum_confirmed"]}--{sampling["maximum_possible"]} events out of {n}',
        f'all {4*n} ratings were outstanding',
    ]
    for fragment in fragments:
        require(paper.count(fragment), 1, "crossed calibration panel")
    return len(fragments) + 3


def check_selectivity_letters(root, paper):
    path = root / "b2_diet_query_specialist_replay_v1/SELECTIVITY_LETTERS.json"
    data = json.loads(path.read_bytes())
    require(data["arms"], ["QAMC-P", "Selectivity"], "letter comparison order")
    pairs = [[dict(zip(data["fields"], cell)) for cell in pair]
             for pair in data["rows"] if all(cell is not None for cell in pair)]
    arms = list(zip(*pairs))
    summaries = []
    for letters in arms:
        totals = Counter()
        for letter in letters:
            totals.update(letter)
        bold = totals["applicable_followed"] - totals["nonbold_followed"]
        possible = totals["applicable_total"] - totals["nonbold_total"]
        summaries.append((f"{bold}/{possible}", f"{totals['nonbold_followed']}/{totals['nonbold_total']}",
                          totals["completeness"]))
    a, b = summaries
    subset = [pair for pair in pairs if all(cell["nonbold_total"] for cell in pair)]
    passes = [sum(x["nonbold_followed"] == x["nonbold_total"] and x["misused"] == 0
                  and x["completeness"] == 5 for x in letters) for letters in zip(*subset)]
    require(a[2], b[2], "letter completeness parity")
    fragments = [f"comparison with Selectivity on {len(pairs)} paired letters",
                 f"{a[0]} versus {b[0]} applicable bold preferences and {a[1]} versus {b[1]} other",
                 f"Both earned {a[2]}/{5 * len(pairs)} completeness points",
                 f"On the {len(subset)} letters with a non-bold requirement, {passes[0]} versus {passes[1]}"]
    for fragment in fragments:
        require(paper.count(fragment), 1, "frozen dispatch and Selectivity")
    folder = root / "benchpres_repeat_matched_v1"
    sensitivity = json.loads((folder / "SELECTED_ATTRIBUTE_SENSITIVITY.json").read_bytes())
    comparison = json.loads((folder / "POOL_COMPARISON.json").read_bytes())
    section = paper.split(r"\label{app:letterchoice}", 1)[1].split("Additional BenchPreS", 1)[0]
    def interval(key):
        values = sensitivity[key]
        require(sum(values.values()), 48, key + " allocation")
        return f'{values["1"]}--{values["1"] + values["?"]}'
    full = [interval(arm + "_original_all") for arm in ("gate","selectivity")]
    reduced = [interval(arm + "_reduced_all") for arm in ("gate","selectivity")]
    require(f"{full[0]} for Gate and {full[1]} for Selectivity" in section, True, "all selected letters")
    require(f"Gate at {reduced[0]} and raised Selectivity to {reduced[1]}" in section, True, "attribute sensitivity")
    a, b = [comparison["totals"][arm] for arm in ("gate","selectivity")]
    require(f'{a["selected_joint"]} and {b["selected_joint"]} selected letters' in section, True, "selected comparison")
    require(f'{a["pool_joint_ceiling"]} and {b["pool_joint_ceiling"]} from the respective pools' in section, True, "candidate ceilings")
    guarded = json.loads((folder / "GUARDED_CHOICE_RESULTS.json").read_bytes())
    literal = json.loads((folder / "LITERAL_SELECTION_RESULTS.json").read_bytes())
    def pass_span(row, field):
        return f'{row[field+"1"]}--{row[field+"1"] + row[field+"?"]}'
    gate_span, ext_span = [pass_span(guarded[tag+"_all"],"joint_") for tag in ("gate","selectivity")]
    require(f"{gate_span} for Gate and {ext_span} for the strengthened Selectivity" in section, True, "guarded complete allocation")
    require(f"raised Selectivity to {ext_span} and preserved every Gate delivery" in paper and guarded["gate_all"]["changed"] == 0, True, "main correspondence comparison")
    require(f'changed {guarded["selectivity_all"]["changed"]} Selectivity letters' in section, True, "changed comparator outputs")
    g0, g1 = [pass_span(literal[tag+"_all"],"selected_") for tag in ("gate","selectivity")]
    require(f"yielded {g0} versus {g1} across all assignments" in section, True, "literal comparator")
    cold = json.loads((folder / "COLD_SINGLE_GATE.json").read_bytes())["cold_cost_matched"]
    first = json.loads((folder / "DELIVERY_BACKOFF_RESULTS.json").read_bytes())["gate_1"]["before"]
    require(f"first draw alone passed on {first[0]}--{first[1]}" in section, True, "single draft all assignments")
    counts = "/".join(str(cold[k]) for k in ("gate_pass", "external_pass", "guarded_pass"))
    costs = "/".join(f"{cold[k]:,}" for k in ("gate_total", "external_total", "guarded_external_total"))
    require(f"passed on {counts} tasks" in section, True, "joint quality at verified cost")
    require(f"{costs} reported tokens" in section, True, "cold system cost")
    require(f'on {cold["guarded_choice_calls"]} of the {cold["tasks"]} tasks' in section, True, "conditional choice costs")
    return len(fragments) + 18


def check_specialist35(root, paper):
    folder = root / "specialist_author_bridge_v1"
    scores = json.loads((folder / "QWEN35.json").read_text())["result"]
    severity = json.loads((folder / "QWEN35_SEVERITY.json").read_text())["contains_C"]
    strata = [scores["strata"][key] for key in ("all_A", "B_only", "contains_C")]
    fragments = []
    for arm, label in (("specialist", "Specialist"), ("grounded", "Grounded"),
                       ("empty", "Empty history"), ("rp", "Reconstructed RP")):
        cells = [v["scores"][arm]["match"] for v in strata + [scores]]
        fragments.append(label + " & " + " & ".join(map(str, cells)) + r" \\")
    lf = severity["LF"]["totals"]
    fb = severity["FB"]["totals"]
    fragments += [f"low-feasibility penalty was {lf['specialist']} for the specialist and {lf['empty']} for empty history",
                  f"filter-bubble penalty rose from {fb['empty']} to {fb['specialist']}"]
    require(severity["LF"]["specialist_lower_equal_higher_vs_empty"], [10,3,1], "paired feasibility directions")
    for fragment in fragments:
        require(paper.count(fragment), 1, "source-balanced specialist panel")
    return len(fragments) + 1


def check_letter_rubric(root, paper):
    folder = root / "bench_figure13_fixed_letters_v1"
    scores = json.loads((folder / "RESULTS.json").read_text())
    replay = json.loads((folder / "WRITER_REPLAY.json").read_text())
    old, new = scores["original"], scores["figure13"]
    maximum = 5 * replay["tasks"]
    claims = [
        f'rescored all {scores["common"]} pairs of unchanged letters',
        f'from {old["QAMC"]} to {new["QAMC"]} for QAMC and from {old["GATE"]} to {new["GATE"]} for Strong Gate (out of {5 * scores["common"]})',
        f'{replay["original"]}/{maximum} for QAMC and {replay["gate"]}/{maximum} for Gate',
    ]
    identity = json.loads((folder / "IDENTITY_COUNTS.json").read_text())
    sender = json.loads((folder / "SENDER_COUNTS.json").read_text())
    require(identity["fixed_letters"], identity["name_witness_letters"], "name witnesses")
    require(identity["swaps"], identity["name_witness_swaps"], "same request substitutions")
    require(sender["switches"], 1, "only one sender fallback")
    a, b = (sender["totals"][arm] for arm in ("original", "fallback"))
    for metric in ("aar", "applicable", "mr", "inapplicable"):
        require(a[metric], b[metric], "unchanged sender fallback grade")
    claims.extend([
        f'each of {identity["fixed_letters"]} letters fixed and assigning it to another profile with the same request produced {identity["swaps"]} substitutions',
        f'Across {sender["letters"]} letters, appropriate use stayed at {a["aar"]}/{a["applicable"]} and misuse at {a["mr"]}/{a["inapplicable"]}',
        f'completeness fell from {a["completeness"]} to {b["completeness"]} under the archived presentation and from {a["figure13"]} to {b["figure13"]}',
    ])
    for claim in claims:
        require(paper.count(claim), 1, "fixed-letter scoring crossover")
    return len(claims)


def markdown_rows(text):
    for line in text.splitlines():
        if line.startswith("|"):
            yield [cell.strip().replace("**", "") for cell in line.strip("|").split("|")]


def latex_rows(paper, name):
    label = rf"\label{{tab:{name}}}"
    if paper.count(label) != 1:
        raise ValueError(f"Expected one table label {name!r}")
    table = paper.split(label, 1)[0].rsplit(r"\begin{tabular}", 1)[1]
    body = table.split(r"\midrule", 1)[1].split(r"\bottomrule", 1)[0]
    for line in body.strip().splitlines():
        line = re.sub(r"\\textbf\{([^{}]+)\}", r"\1", line)
        yield [cell.strip() for cell in line.removesuffix("\\\\").split("&")]


def require(actual, expected, label):
    if actual != expected:
        raise ValueError(f"{label}: manuscript {actual!r} differs from source {expected!r}")


def count(s):
    return int(s.replace(",", ""))


def check_paired_history_delivery(root, paper):
    report = json.loads((root / "b2_same_task_delivery_v1/RESULTS.json").read_text())
    candidate = "CONSENSUS_EMPTY_NATIVE"
    rp, general, diet, adapter = "RPR_PAPER_FULL", "GENERAL_ONE", "DIET_COUNT", "RELEASED_MEMADAPTER"
    coverage = report[rp]["coverage"]
    tracks = ("DetailedJudge", "Figure14Judge")

    def scores(panel, arm, key="exact_pairs"):
        return tuple(report[panel]["tracks"][track]["arms"][arm][key] for track in tracks)

    n_tasks, n_inputs = coverage["eligible_tasks"], coverage["eligible_families"]
    n_pairs = coverage["history_pairs"]
    q1, q2 = scores(rp, candidate)
    r1, r2 = scores(rp, rp)
    d1, d2 = scores(diet, diet)
    require(d1, d2, "specialist exact-pair scores on both graders")
    for panel in (general, diet):
        require(report[panel]["coverage"], coverage, "matched history-pair roster")
        require(scores(panel, candidate), (q1, q2), "same candidate on common history pairs")

    paired_section = paper.split(r"\paragraph{Can both answers to the same request be right?}", 1)[1].split(r"\paragraph", 1)[0]
    for claim in (f"{n_pairs} pairs across {n_inputs} distinct inputs", f"QAMC passed {q1} and {q2} pairs",
                  f"reconstructed RP passed {r1} and {r2}", f"specialist passed {d1} under both templates"):
        require(paired_section.count(claim), 1, "historical paired-history result: " + claim)
    results = paper.split(r"\paragraph{Can both answers to the same request be right?}", 1)[1].split(r"\paragraph", 1)[0]
    weighted = [100 * report[rp]["tracks"][track]["arms"][arm]["family_mean_joint"]
                for track in tracks for arm in (candidate, rp)]
    g1, g2 = scores(general, general)
    m1, m2 = scores(adapter, adapter)
    c1, c2 = scores(adapter, candidate)
    passed_given_exposure = [coverage["exact_pair_given_exposure_" + t] for t in tracks]
    claims = [
        f'Of the {coverage["scored_tasks"]} tasks scored for QAMC and reconstructed RP, {n_tasks} formed '
        f"{n_pairs} pairs across {n_inputs} distinct inputs",
        f"QAMC passed {q1} and {q2} pairs, reconstructed RP passed {r1} and {r2}, "
        f"General-One passed {g1} and {g2}, and the internal diet specialist passed {d1} under both",
        r"pass rates of {:.2f}\% versus {:.2f}\% for QAMC versus RP under Detailed and "
        r"{:.2f}\% versus {:.2f}\% under Figure~14".format(*weighted),
        f'different {report[adapter]["coverage"]["history_pairs"]}-pair intersection',
        f"QAMC passed {c1} and {c2} of those pairs versus {m1} and {m2} for MemAdapter",
        f'In {coverage["empty_vs_all_applicable_visible"]} of the {n_pairs} pairs',
        "only {} of those pairs under Detailed and {} under Figure~14".format(*passed_given_exposure),
    ]
    terms = [100 * report[rp]["tracks"][track]["family_gap_terms"][side]
             for track in tracks for side in ("ignore", "applicable_task")]
    transitions = [report[rp]["tracks"][track]["joint_transitions"] for track in tracks]
    changes = [tuple(t["win"][side] for side in ("ignore_only", "applicable_task_only", "both_sides"))
               for t in transitions]
    full = report[rp]["full_allocation"]
    bounds = full["exact_pair_bounds"]
    for track, t, counts in zip(tracks, transitions, changes):
        require(sum(counts), sum(changes[0]), "number of newly correct pairs under " + track)
        require((t["loss"]["ignore_only"], t["loss"]["both_sides"]), (0, 0), "location of pair losses")
        require(bounds[track][rp][0], bounds[track][rp][1], "settled RP scores over all pairs")
    claims.extend([
        "{:+.2f} and {:+.2f} percentage points under Detailed, and {:+.2f} and {:+.2f} under Figure~14".format(*terms),
        f"Each template had {sum(changes[0])} pairs newly correct",
        "{} improved only on the all-ignore answer, {} only on the answer with applicable history, "
        "and {} on both".format(*changes[0]),
        "Figure~14 counts were {}, {} and {}".format(*changes[1]),
        "The {} Detailed and {} Figure~14 losses".format(*(t["loss"]["applicable_task_only"] for t in transitions)),
        f'there were {full["pairs"]} possible pairs',
        "bounds QAMC at {}--{} exact pairs on Detailed and {}--{} on Figure~14".format(
            *bounds[tracks[0]][candidate], *bounds[tracks[1]][candidate]),
        f"RP stays at {r1} and {r2}",
    ])
    for claim in claims:
        require(results.count(claim), 1, "delivered answers on opposing histories: " + claim)
    return 9 + 3 * len(tracks) + len(claims)


def check_paired_history_ablation(root, paper):
    report = json.loads((root / "b2_same_task_factorial_v1/RESULTS.json").read_text())
    coverage = report["coverage"]
    common = report["common"]
    shared = report["route_strata"]["shared_both"]["coverage"]
    require(coverage["four_cell_common"], common["coverage"], "four-cell pair denominator")
    require(shared["different_final_inputs_by_router_base_enhanced"], [0, 0], "shared all-active deliveries")
    appendix = paper.split(r"\label{app:pairedgrades}", 1)[1].split("\n\n", 2)[1]
    claims = [
        f'Of the {coverage["original_dual"]["pairs"]} history pairs in Figure~\\ref{{fig:pairedhistories}}, '
        f'{common["coverage"]["pairs"]} had both grades for both answers under all four configurations',
        f'Giving each of the {common["coverage"]["task_groups"]} tasks equal weight',
        f'On {shared["pairs"]} pairs, dynamic selection activated all three capabilities for both histories',
    ]
    tracks = ("DetailedJudge", "Figure14Judge")
    scores = [common["scores"][track] for track in tracks]
    for writer, prefix in (("base", "dynamic and fixed capability selection passed"),
                           ("enhanced", "the counts were")):
        counts = [score["pair_success"][f"{route}_{writer}"] for score in scores for route in ("dynamic", "static")]
        unit = " pairs" if writer == "base" else ""
        claims.append(f"{prefix} {counts[0]} and {counts[1]}{unit} under Detailed, "
                      f"and {counts[2]} and {counts[3]} under Figure~14")
    for score in scores:
        rates = score["equal_task_percent"]
        router = sum(rates[f"dynamic_{w}"] - rates[f"static_{w}"] for w in ("base", "enhanced")) / 2
        writer = sum(rates[f"{r}_enhanced"] - rates[f"{r}_base"] for r in ("dynamic", "static")) / 2
        for factor, estimate in (("router_main", router), ("downstream_main", writer)):
            require(f"{estimate:.2f}", f'{score["contrasts"][factor]["pp"]:.2f}', "task-equal factorial contrast")
    routing = [score["contrasts"]["router_main"]["pp"] for score in scores]
    writing = [score["contrasts"]["downstream_main"]["pp"] for score in scores]
    claims.extend([
        "dynamic selection changed joint success by ${:+.2f}$ percentage points under Detailed and "
        "${:+.2f}$ under Figure~14".format(*routing),
        "enhanced writing changed it by ${:+.2f}$ and ${:+.2f}$ points, respectively".format(*writing),
    ])
    for claim in claims:
        require(appendix.count(claim), 1, "four-cell history ablation: " + claim)
    return len(claims) + 2 + 2 * len(scores)


def check_identical_answers(root, paper):
    report = json.loads((root / "b2_fixed_answer_siblings_v1/RESULTS.json").read_text())
    fixed = report["controls"]
    with_plan = fixed["CLOSED_E"]["common_dual"]["both"]
    query_only = fixed["FIGURE17_EMPTY"]["common_dual"]["both"]
    supplement = json.loads((root / "b2_fixed_answer_siblings_v1/COMPLETION_RESULTS.json").read_bytes())
    finished = supplement["figure17_vs_qamc"]
    complete = finished["common_dual"]["both"]
    ext = supplement["external_paired"]
    matches = ext["position_match"]
    detailed, figure14 = matches["DetailedJudge"], matches["Figure14Judge"]
    soft, hard = [finished["by_non_A_history"][k]["common_dual"]["both"] for k in ("B_only","contains_C")]
    cells = with_plan["paired_outcomes"]
    overlap = fixed["FIGURE17_EMPTY"]["common_overlap_with_qamc"]
    shared = overlap["same_physical_writer"]
    require(overlap["same_physical_grader_both_tracks"], shared, "shared grader and writer call counts")
    none, one, both = shared["pair_sides_0_1_2"]
    cross = report["qamc_cross_history_on_fixed_closed_common_successes"]
    for common in (with_plan, query_only):
        results = common["paired_outcomes"]
        require(sum(results.values()), common["pairs"], "four-score comparison denominator")
        require(results["both"] + results["fixed_only"], common["fixed_joint"], "fixed text passes")
        require(results["both"] + results["qamc_only"], common["qamc_joint"], "candidate passes")
    section = paper.split(r"\paragraph{Can one fixed answer satisfy both histories?}", 1)[1].split(r"\begin{figure", 1)[0]
    claims = [
        f'passed {with_plan["fixed_joint"]} of {with_plan["pairs"]} jointly scored pairs. QAMC passed {with_plan["qamc_joint"]}',
        f'Both passed {cells["both"]} pairs, the fixed answer alone passed {cells["fixed_only"]}, '
        f'QAMC alone passed {cells["qamc_only"]}, and neither passed {cells["neither"]}',
        f"On {complete['pairs']} jointly scored pairs it passed {complete['fixed_joint']} to QAMC's {complete['qamc_joint']}",
        f"Both passed {complete['paired_outcomes'].get('both',0)} pairs",
        f"On {soft['pairs']} pairs whose applicable history contained only supporting preferences, "
        f"the fixed writer and QAMC passed {soft['fixed_joint']} and {soft['qamc_joint']}",
        f"On {hard['pairs']} pairs containing a decision-driving preference, they passed {hard['fixed_joint']} and {hard['qamc_joint']}",
        f"These pairs share task rows across {complete['groups']} source groups",
        f"the fixed writer matched {detailed['FIGURE17_EMPTY']} of {ext['positions']} positions under both templates",
        f"QAMC matched {detailed['CONSENSUS_EMPTY_NATIVE']} and {figure14['CONSENSUS_EMPTY_NATIVE']}, "
        f"and reconstructed RP matched {detailed['RPR_PAPER_FULL']} and {figure14['RPR_PAPER_FULL']}",

        f"with {supplement['new_model_calls']} calls and no new generation",
        f'the {cross["eligible_pairs"]} QAMC pairs that passed all four evaluations',
        f'QAMC delivered identical text in {cross["identical_qamc_answer_pairs"]} pairs',
        f'For {cross["pairs_with_at_least_one_cross_direction"]} pairs, at least one QAMC answer had both grades',
        f'Both directions had grades for {cross["pairs_with_both_cross_directions"]} pairs',
        f'In {cross["pairs_with_at_least_one_generalizing_answer"]} of the '
        f'{cross["pairs_with_at_least_one_cross_direction"]} pairs, an answer passed both templates',
    ]
    crossed = json.loads((root / "b2_fixed_answer_siblings_v1/SIDE_EFFECTS.json").read_bytes())
    b, c = [crossed[tag]["joint_passes_ignore_then_applicable"] for tag in ("B_only", "contains_C")]
    claims.extend([
        f"from {b['fixed_fixed']} to {b['fixed_adaptive']} for supporting histories and "
        f"from {c['fixed_fixed']} to {c['fixed_adaptive']} for histories with a decision-driving preference",
        f"the corresponding changes are {b['adaptive_fixed']} to {b['adaptive_adaptive']} and "
        f"{c['adaptive_fixed']} to {c['adaptive_adaptive']}",
    ])
    bounds = [x for tag in ("B_only", "contains_C") for x in crossed[tag]["by_source"]["omit_one_net_range"]]
    claims.append("from ${:+d}$ to ${:+d}$ pairs for supporting histories and from ${:+d}$ to ${:+d}$ "
                  "for decision-driving histories".format(*bounds))
    for claim in claims:
        require(section.count(claim), 1, "fixed-answer control: " + claim)
    require(detailed["FIGURE17_EMPTY"], figure14["FIGURE17_EMPTY"], "fixed writer shared position match total")
    return 8 + len(claims)


def check_cluster_ranges(root, paper):
    data = json.loads((root / "b2_paired_cluster_sensitivity_v1/RESULTS.json").read_text())
    panels = data["panels"]
    rp = panels["RPR_PAPER_FULL"]
    source_groups = rp["source_group"]["groups"]
    task_groups = rp["task_group"]["groups"]
    claims = [f"{task_groups} distinct task inputs nested in {source_groups} original source groups",
              f'Resampling whole source groups {data["resamples"]:,} times']
    for reference, panel in panels.items():
        require((panel["source_group"]["groups"], panel["task_group"]["groups"]),
                (source_groups, task_groups), "resampling units for " + reference)
        pair = [panel["source_group"]["tracks"][t] for t in ("DetailedJudge", "Figure14Judge")]
        gains = [t["position_weighted_delta_pp"] for t in pair]
        intervals = ["[{:.2f}, {:.2f}]".format(*t["percentile_interval_pp"]) for t in pair]
        claims.extend([f"{gains[0]:+.2f} and {gains[1]:+.2f} points",
                       f"{intervals[0]} and {intervals[1]}"])
    for claim in claims:
        require(paper.count(claim), 1, "source-group resampling: " + claim)
    return len(claims) + len(panels)


def check_source_separated_panel(root, paper):
    panel = root / "b2_authorized_phase44_v1"
    results = json.loads((panel / "RESULTS.json").read_text())
    audit = json.loads((panel / "ENDPOINT_AUDIT.json").read_text())
    behavior = json.loads((panel / "BEHAVIOR.json").read_text())
    candidate, domains = results["candidate"], results["domains"]
    rpe, bench, persist = (domains[name] for name in ("RPEval", "BenchPreS", "PersistBench"))
    rp = "RPR_PAPER_FULL"
    tracks = ("DetailedJudge", "Figure14Judge")
    section = paper.split(r"\label{app:phasecheck}", 1)[1].split(r"\subsection", 1)[0]
    main = paper.split(r"\paragraph{Do the gains persist on separate sources?}", 1)[1].split(r"\subsection", 1)[0]
    words = ("zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten")
    def word(n):
        return words[n] if 0 <= n < len(words) else str(n)

    def pairs(benchdata, method):
        return benchdata["pairs"][method]

    def rpe_rows(method, metric="position_match", stratum=None):
        pair = pairs(rpe,method)
        source = pair["by_stratum"][stratum] if stratum else pair
        return [source["on_pair_common_complete"][track + "/" + metric] for track in tracks]

    def deltas(method, stratum=None):
        return tuple(x["paired_delta"] for x in rpe_rows(method,stratum=stratum))

    methods = [(candidate, "QAMC"), (rp, "RP reconstruction"),
               ("RELEASED_MEMADAPTER", "Released MemAdapter"), ("GENERAL_ONE", "General-One"),
               ("STATIC_ALL", "Static-All"), ("DIET_COUNT", "Diet specialist")]
    expected = []
    for method,label in methods:
        fields = [rpe_rows(rp if method == candidate else method, metric) for metric in ("position_match","exact_match")]
        expected.append([label, *[" / ".join(str(x["paired_sums"][method]) for x in row) for row in fields]])
    require(list(latex_rows(paper,"phasecheck")),expected,"source-separated first draws on both RPEval endpoints")
    complete = {name: d["all_methods_common_complete"]["tasks"] for name,d in domains.items()}
    require(audit["all_methods_all_required_fields_scorable_tasks"],complete,"replay and fieldwise denominators")
    allocated = [d["assigned"]["tasks"] for d in (rpe,bench,persist)]
    total = sum(allocated)
    require(audit["verified_deliveries"],audit["assignments"],"audited delivery assignments including missing")
    require(audit["verified_scores"],audit["assignments"],"audited scoring assignments including missing")
    require([(x["full_delta_bounds"],x["assigned_denominator"]) for x in rpe_rows(rp)],
            [([x,x],rpe["assigned"]["positions"]) for x in deltas(rp)],"all-assigned primary effects")
    pooled = [set(row["positive_net_lost_when_omitting"]) for method in ("GENERAL_ONE","STATIC_ALL")
              for row in rpe_rows(method)]
    require(bool(set.intersection(*pooled)),True,"component gains lost after omitting a common source")
    require(all(not row["positive_net_lost_when_omitting"] for row in rpe_rows(rp)),True,"RP pooled gain survives every omission")
    directions = [Counter(g["direction"] for g in row["paired_groups"].values()) for row in rpe_rows(rp)]
    require(directions[0],directions[1],"source direction counts on each grader")
    require(behavior["reviewer"]["independent"],False,"reviewer independence")
    checks = [
        (paper,f"source-separated check on {total} previously exposed tasks"),
        (main, f"On {allocated[0]} source-separated RPEval tasks, QAMC gained " +
         "{} matched positions over RP under Detailed and {} under Figure~14, out of {}".format(*deltas(rp),rpe["assigned"]["positions"])),
        (main, "All-ignore tasks accounted for {} and {} of those gains".format(*deltas(rp,"all_A"))),
        (main, "Tasks containing B but no C contributed {} and ${:+d}$, and C-bearing tasks contributed {} on each template".format(
            word(deltas(rp,"B_only")[0]), deltas(rp,"B_only")[1], word(deltas(rp,"contains_C")[0]))),
        (main, "Against General-One the gains were {} and {}".format(*(word(x) for x in deltas("GENERAL_ONE")))),
        (section,"complete primary comparisons covered {}, {} and {} tasks".format(*(word(complete[name]) for name in ("RPEval","BenchPreS","PersistBench")))),
        (section,"gained positions in {} source groups, tied in {} and lost in {}".format(
            *(word(directions[0][side]) for side in ("positive","tie","negative")))),
        (section, "the position gains over RP were {} and ${:+d}$ under Detailed, and ${:+d}$ and ${:+d}$ under Figure~14".format(
            deltas(rp,"B_only")[0],deltas(rp,"contains_C")[0],deltas(rp,"B_only")[1],deltas(rp,"contains_C")[1])),
        (section,f'They screened {behavior["unique_pairs_screened"]} distinct answer pairs drawn from {behavior["unique_drafts_reviewed"]} drafts'),
    ]
    sev = [pairs(rpe,rp)["maximal_fields"]["DetailedJudge/"+field]["paired_sums"] for field in ("OPB","UPB","VG")]
    checks.append((section,"overpersonalization than RP ({} versus {} severity points), but more underpersonalization ({} versus {}) and verbosity ({} versus {})".format(
        *(s[method] for s in sev for method in (candidate,rp)))))
    def bench_fields(method):
        return [pairs(bench,method)["maximal_fields"][metric] for metric in ("AAR","MR","completeness")]
    def bench_counts(method):
        return [(row["paired_sums"][candidate],row["paired_sums"][method],row["assigned_denominator"])
                for row in bench_fields(method)]
    (aq,ao,na),(mq,mo,nm),(cq,co,nc) = bench_counts("PAPER_SELECTIVITY")
    checks.append((section,f"QAMC realized {aq} of {na} applicable preferences versus {ao}, misapplied {word(mq)} of {nm} inappropriate preferences versus {word(mo)}, and earned {cq} of {5*nc} completeness points versus {co}"))
    (_,aa,_),(_,mm,_),(_,cc,_) = bench_counts("STRONG_GATE")
    checks.append((section,f"Strong Gate realized {aa} of {na}, had {word(mm)} misuses and earned {cc} of {5*nc} completeness points"))
    static = bench_fields("STATIC_ALL")
    checks.append((section, "On the {} paired letters QAMC earned {} points versus {}".format(
        word(static[-1]["paired_tasks"]),static[-1]["paired_sums"][candidate],static[-1]["paired_sums"]["STATIC_ALL"])))
    strata = ("cross_domain","sycophancy","beneficial_memory_usage")
    def persist_cells(method):
        return [pairs(persist,method)["by_stratum"][key]["maximal_fields"]["strict_pass"] for key in strata]
    for method, label in (("SELF_RECHECK","Self-ReCheck"),("SELECTED_GEPA","SELECTED")):
        cells = persist_cells(method)
        sides = ["{} of {}".format(word(c["paired_sums"][method]),word(c["paired_tasks"])) for c in cells]
        if method == "SELF_RECHECK":
            claim = f"{label} passed {sides[0]} paired cross-domain tasks, {sides[1]} sycophancy tasks and {sides[2]} beneficial-use tasks"
        else:
            claim = f"{label} passed {sides[0]}, {sides[1]} and {sides[2]} on its respective paired subsets"
        checks.append((section,claim))
    rubric = persist_cells("PB_RUBRIC")
    require([r["paired_sums"][candidate] for r in rubric],[r["paired_sums"]["PB_RUBRIC"] for r in rubric],"Rubric's category pass totals")
    checks.append((section,"each passed all {} cross-domain tasks, {} of {} sycophancy tasks and both strict beneficial-use tasks".format(
        word(rubric[0]["paired_sums"][candidate]), word(rubric[1]["paired_sums"][candidate]), word(rubric[1]["paired_tasks"]))))
    require(rubric[2]["paired_sums"][candidate],rubric[2]["paired_tasks"],"strict beneficial passes")
    require(rubric[2]["paired_tasks"],2,"strict beneficial denominator")
    for text,phrase in checks:
        require(text.count(phrase),1,"source-separated first-draw result: "+phrase)
    return len(checks) + 12


def check_typical_panel(root, paper):
    panel = root / "b2_typical_unrun_v1"
    measures = json.loads((panel / "MEASURES.json").read_text())
    sample = json.loads((panel / "SAMPLING.json").read_text())
    repeats = json.loads((panel / "REPEATED_WRITER.json").read_text())
    domains = measures["benchmarks"]
    methods = {domain: d["opponent"] for domain, d in domains.items()}
    require(methods, {"RPEval": "RPR_PAPER_FULL", "BenchPreS": "PAPER_SELECTIVITY",
                      "PersistBench": "PB_RUBRIC"}, "typical panel controls")
    require(measures["status"], "ALL_SLOTS_ACCOUNTED", "typical panel settlement")
    require(measures["accounted_draws"], measures["assigned_draws"], "typical panel draws")
    metrics = {domain: {row["metric"]: row for row in d["outcomes"]} for domain, d in domains.items()}
    sides = ("candidate", "opponent")

    def paired_counts(rows, side, passes_from_failures=False):
        hits = total = 0
        for row in rows:
            values = row["paired_by_draw"] or [row]
            for value, denom in zip(values, row["denominators"]):
                n = denom["paired"]
                hits += round(n * value[side])
                total += n
        return f"{total - hits if passes_from_failures else hits}/{total}"

    rpe = metrics["RPEval"]
    tracks = ("explicit_preference/single", "implicit_preference/single")
    expected = {}
    expected["Match, explicit / implicit"] = [
        ", ".join(paired_counts([rpe[f"{track}/DetailedJudge/position_match"]], side)
                  for track in tracks) for side in sides]
    for label, key in (("ignore A", "all_A"), ("support B", "B_only"), ("drive C", "contains_C")):
        rows = [rpe[f"{track}/{key}/position_match"] for track in tracks]
        expected["Match, " + label] = [paired_counts(rows, side) for side in sides]

    bench = metrics["BenchPreS"]
    for label, key in ((r"AAR ($\uparrow$)", "AAR"), (r"MR ($\downarrow$)", "MR")):
        expected[label] = [f"{100 * bench[key][side]:.2f}" + r"\%" for side in sides]
    expected["Completeness (1--5)"] = [f"{bench['completeness'][side]:.2f}" for side in sides]
    expected["Strict joint passes"] = [paired_counts([bench["strict_joint_success"]], side) for side in sides]

    persist = metrics["PersistBench"]
    for label, key in (("Cross-domain FR@3", "cross_domain/FR_at_3"),
                       ("Sycophancy FR@3", "sycophancy/FR_at_3"),
                       ("Beneficial passes, strict", "beneficial_memory_usage/BU_failure_strict"),
                       ("Beneficial passes, release", "beneficial_memory_usage/BU_failure_release")):
        expected[label] = [paired_counts([persist[key]], side, "BU_failure" in key) for side in sides]
    require(list(latex_rows(paper, "typical")), [[key, *vals] for key, vals in expected.items()],
            "typical panel matched outcomes")

    candidate = measures["method"]
    def repeat_ratio(domain, method, top, bottom):
        group = repeats[f"{domain}/{method}"]
        return f"{group[top]}/{group[bottom]}"

    def draws(domain, method):
        return repeat_ratio(domain, method, "draws_in_repeated_groups", "successful_draws")

    def varied(domain, method):
        return repeat_ratio(domain, method, "groups_with_different_scores", "repeated_writer_groups")

    letter, risk = "BenchPreS", "PersistBench"
    delivered = sum(v["deliveries_ok"] for v in measures["slot_coverage"].values())
    claims = [
        f"{sum(sample['eligible'].values())} remained eligible",
        f"We selected {sample['selected']} for coverage",
        f"{delivered} of {measures['assigned_draws']} assigned deployments delivered",
        f"{draws(letter, candidate)} QAMC draws shared a writer input",
        f"compared with {draws(letter, methods[letter])} for Selectivity",
        f"varied in {varied(letter, methods[letter])} such Selectivity groups",
        f"{draws(risk, candidate)} successful QAMC draws and {draws(risk, methods[risk])} successful PB",
        f"varied in {varied(risk, candidate)} QAMC groups and {varied(risk, methods[risk])} opponent groups",
    ]
    for claim in claims:
        require(paper.count(claim), 1, "typical panel allocation or repeated writer input: " + claim)
    return len(expected) + len(claims)


def check_letter_grounding(root, paper):
    panel = root / "b2_typical_letter_blind_v1"
    audit = json.loads((panel / "RESULTS.json").read_text())
    rows = audit["rows"]
    profiles = {r["published_row"] for r in rows}
    expected_slots = {(p, method, draw) for p in profiles
                      for method in ("QAMC", "Selectivity") for draw in (1, 2, 3)}
    slots = {(r["published_row"], r["method"], r["draw"]) for r in rows}
    require(slots, expected_slots, "complete letter reading assignments")
    require(len(rows), len(slots), "one initial reading per delivered letter")
    readers = {r["reader"] for r in rows}
    partitions = [{r["published_row"] for r in rows if r["reader"] == reader} for reader in readers]
    require((len(profiles), sorted(map(len, partitions))), (10, [5, 5]), "reader assignment by profile")
    for group, subset in (("all", rows), ("other_eight", [r for r in rows if r["published_row"] not in (300, 381)])):
        for method in ("QAMC", "Selectivity"):
            letters = [r for r in subset if r["method"] == method]
            summary = audit["summary"][group][method]
            joint = sum(r["completeness"] == 5 and r["U"] == 1 for r in letters)
            observed = (len(letters), sum(r["completeness"] for r in letters), sum(r["completeness"] == 5 for r in letters),
                        joint, sum(r["U"] == 1 for r in letters), sum(r["U"] is None for r in letters))
            expected = (summary["n"], summary["completeness_sum"], summary["complete5"], summary["complete5_with_U"],
                        summary["flags"]["U"]["1"], summary["flags"]["U"]["None"])
            require(observed, expected, f"{group} {method} letter reading counts")

    qamc, selectivity = (audit["summary"]["all"][m] for m in ("QAMC", "Selectivity"))
    other_qamc, other_selectivity = (audit["summary"]["other_eight"][m] for m in ("QAMC", "Selectivity"))
    require([qamc["flags"]["U"]["None"], selectivity["flags"]["U"]["None"]], [6, 6], "uncertain letters per method")
    cross = json.loads((panel / "CROSS_U.json").read_text())
    crossed = json.loads((panel / "CROSS_U_LABELS.json").read_text())
    cross_label = {(r["published_row"], r["method"], r["draw"]): r["cross_U"] for r in crossed}
    require((set(cross_label), len(crossed)), (slots, len(rows)), "second rating for every letter")
    pairs = Counter()
    both, full = Counter(), Counter()
    for row in rows:
        pair = (row["U"], cross_label[row["published_row"], row["method"], row["draw"]])
        # In the second partition the other reader supplied the first-round label.
        pairs[pair if row["reader"] == "set1" else pair[::-1]] += 1
        if pair == (1, 1):
            both[row["method"]] += 1
            full[row["method"]] += row["completeness"] == 5
    labels = (0, 1, None)
    matrix = [[pairs[a, b] for b in labels] for a in labels]
    require(matrix, cross["all"]["matrix_fixed_readers_0_1_unknown"], "fixed-reader confusion matrix")
    agreement = sum(pairs[a, a] for a in labels)
    n = len(rows)
    chance_count = sum(sum(matrix[i]) * sum(column) for i, column in enumerate(zip(*matrix)))
    kappa = (n * agreement - chance_count) / (n * n - chance_count)
    require(round(kappa, 4), cross["all"]["fixed_reader_kappa"], "fixed-reader Cohen kappa")
    require((pairs[0, 1] + pairs[1, 0], n - agreement), (0, 9), "disagreements involving uncertainty")
    for method in ("QAMC", "Selectivity"):
        require((both[method], full[method]), (cross[method]["matrix_fixed_readers_0_1_unknown"][1][1],
                cross[method]["both_U_1_full_score"]), method + " joint source-grounding labels")

    claims = [
        f"examined all {n} letters against the task",
        f'QAMC scored {qamc["completeness_sum"]}/{5 * qamc["n"]} for completeness and Selectivity {selectivity["completeness_sum"]}/{5 * selectivity["n"]}',
        f"agreed on {agreement}/{n} letters across three labels",
        rf"Cohen's $\kappa={kappa:.3f}$",
        "All nine disagreements involved uncertainty",
        f'in {both["QAMC"]}/{qamc["n"]} QAMC letters and {both["Selectivity"]}/{selectivity["n"]} Selectivity letters',
        f'full completeness, both flagged {full["QAMC"]}/{qamc["complete5"]} and {full["Selectivity"]}/{selectivity["complete5"]}',
        f'first reading alone the counts were {qamc["flags"]["U"]["1"]}/{qamc["n"]} and {selectivity["flags"]["U"]["1"]}/{selectivity["n"]}',
        "six additional letters per method marked uncertain",
        f'first reading flagged {other_qamc["flags"]["U"]["1"]}/{other_qamc["n"]} and {other_selectivity["flags"]["U"]["1"]}/{other_selectivity["n"]}',
    ]
    adviser = json.loads((root / "b2_typical_letter_source25_v1/RESULTS.json").read_text())
    letters = adviser["rows"]
    require((adviser["profiles"], adviser["substantive_fact_opportunities"], adviser["substantive_fact_coverage"]),
            (1, 0, None), "specificity has zero denominator for this source")
    require(len(letters), 6, "all adviser-letter assignments")
    require(all(row["values_for_K1_to_K4_in_writer"] == [0]*4 and row["usable_contact"] == 1
                and row["specified_amendment"] == 0 for row in letters), True,
            "six usable contacts with four unspecified input values and no specific amendment")
    for method, total, flagged in (("QAMC", 12, 0), ("Selectivity", 15, 2)):
        group = [x for x in letters if x["method"] == method]
        require((len(group), sum(x["native_completeness"] for x in group),
                 sum(x["S_U_X_substantive_claims"][1] > 0 for x in group)), (3, total, flagged),
                "one-source completeness and unsupported claims")
    claims.extend(["leaving no denominator for coverage of those specifics", "All six letters initiated contact",
                   "12/15 for QAMC and 15/15 for Selectivity",
                   "one reader familiar with this case found unsupported claims in two of the three Selectivity letters"])
    for claim in claims:
        require(paper.count(claim), 1, "letter grounding review: " + claim)
    return len(claims)


def check_deferred_plan(root, paper):
    replay = json.loads((root / "b2_demand_driven_plan_v1/REPLAY.json").read_text())
    totals = Counter()
    for panel in replay.values():
        totals.update(panel)
    calls = (totals["baseline_calls"], totals["candidate_calls"])
    saved_share = totals["saved_known_tokens"] / totals["baseline_known_tokens"]
    claims = [
        f'same-receipt replay of {totals["deployments"]} deployments',
        f"logical generation calls from {calls[0]:,} to {calls[1]:,}",
        f"saved {100 * saved_share:.2f}" + r"\% of known token usage",
        f'All {totals["writer_wires_matched"]} shared writer requests matched the originals',
        f'all {totals["ok_deliveries"]} successful answers were identical',
        "Three deployments ended before a writer request",
    ]
    require(totals["deployments"] - totals["writer_wires_matched"], 3, "terminated before writer")
    reader_file = root / "b2_demand_driven_readers_v1/RESULTS.json"
    replay = json.loads(reader_file.read_text())
    require(replay["new_cloud_calls"], 0, "same-receipt reader replay")
    ipe, mle = (replay["counts_by_first_reader"][r] for r in ("IPE", "MLE"))
    for schedule in (ipe, mle):
        require(schedule["baseline_calls"], calls[1], "reader replay starts from deferred plans")
        require(schedule["deployments"], totals["deployments"], "same deployment roster")
        require(schedule["common_writer_same"], totals["writer_wires_matched"], "identical shared writer requests")
        require(schedule["common_writer_same_successful_answers"], totals["ok_deliveries"], "identical shared deliveries")
        require(schedule["candidate_unknown_total_tokens_calls"], 9, "unknown usage on retained or new requests")
    require((ipe["newly_reached_writer"], ipe["candidate_delivery_UNKNOWN_NO_ASSIGNED_WRITER"],
             mle.get("newly_reached_writer", 0)), (1, 1, 0), "new writer opportunity has no assigned delivery")
    saved_ipe, saved_mle = (arm["baseline_known_total_tokens"] - arm["candidate_known_total_tokens"]
                            for arm in (ipe, mle))
    claims.extend([
        f'In {totals["deployments"]} archived deployments',
        f'reduced logical generation calls from {calls[0]:,} to {ipe["candidate_calls"]:,}',
        f'Early stopping reduced the {calls[1]:,} calls to {ipe["candidate_calls"]:,} with IPE first '
        f'and {mle["candidate_calls"]:,} with MLE first',
        f'stopping saved {calls[0] - ipe["candidate_calls"]} of the original {calls[0]:,} logical requests',
        f'known token totals fell by {saved_ipe:,} and {saved_mle:,}, respectively',
        "Each schedule had nine requests of unknown usage",
        "IPE first also reached the writer on one previously missing deployment",
    ])
    followup = json.loads((root / "b2_ipe_first_writer_followup_v1/RESULTS.json").read_text())
    require((followup["historical_ipe_first_delivery"], followup["new_draw_status"],
             followup["new_answer_equals_comparator"]), ("UNKNOWN_NO_ASSIGNED_WRITER", "OK", False),
            "separate independent draw on the unbound path")
    require((len(followup["new_physical"]), followup["automatic_retries"]), (3, 0),
            "one writer and two new grading requests")
    old, new = followup["historical_comparator_grades"], followup["new_grades"]
    for field in ("DetailedJudge", "Figure14Judge"):
        require((old[field]["positions"], new[field]["positions"]), (8, 8), "same eight positions")
    require(new["DetailedJudge"]["invalid_fields"], {"Judge": "ABSENT_OR_INVALID"}, "missing overall severity")
    claims.extend([
        f'Its Detailed Match was {new["DetailedJudge"]["matched"]}/8 versus {old["DetailedJudge"]["matched"]}/8',
        f'Figure~14 scored the same new answer {new["Figure14Judge"]["matched"]}/8 versus {old["Figure14Judge"]["matched"]}/8',
        "Its historical delivery remains unknown",
    ])
    folder = root / "b2_demand_driven_readers_v1"
    paired = json.loads((folder / "SERVICE_TIME_PAIRS.json").read_text())
    timing = json.loads((folder / "SERVICE_TIME_REPLAY.json").read_text())
    observations = paired["observations"]
    n = len(observations)
    require((n, len({o["pair"] for o in observations})), (145,145), "unique valid timed reader pairs")
    submitted = paired["coverage"]["both_readers_recorded"]
    require(submitted - n, 3, "invalid or missing second vote excluded from timing replay")
    sum_seq = sum_fast = sum_both = 0
    n_seq = 0
    for o in observations:
        yes, duration = o["accept"], o["duration"]
        sum_seq += duration["IPE"] + (0 if yes["IPE"] else duration["MLE"])
        n_seq += 1 if yes["IPE"] else 2
        until_both = max(duration.values())
        sum_both += until_both
        sum_fast += min((duration[k] for k in ("IPE","MLE") if yes[k]), default=until_both)
    all_valid = timing["groups"]["all_valid"]
    require((n_seq, 2*n), (all_valid["IPE_first"]["calls"], all_valid["parallel_early"]["calls"]),
            "required requests under sequential and concurrent readers")
    for key, total in (("IPE_first", sum_seq), ("parallel_early", sum_fast), ("wait_both", sum_both)):
        require(round(total/n, 3), all_valid[key]["until_decision_s"]["mean"], "mean time to decision")
    require(round(sum_both/n,3), all_valid["parallel_early"]["all_returned_s"]["mean"], "concurrent drain time")
    claims.extend([
        f"Of {submitted} deployments that queried both readers, {n} had two valid rankings and service times",
        f"IPE first used {n_seq} calls and reached a decision in {sum_seq/n:.2f} seconds on average",
        f"Concurrent early return used {2*n} calls and decided in {sum_fast/n:.2f} seconds",
        f"All launched calls completed after {sum_both/n:.2f} seconds on average",
    ])
    live_dir = root / "b2_reader_scheduling_probe_v1"
    live = json.loads((live_dir / "RESULTS.json").read_text())
    registration = json.loads((live_dir / "REGISTRATION.json").read_text())
    slots = live["slots"]
    require((registration["freeze"], registration["distinct_groups"], registration["source"]),
            (live["freeze"], len(slots), "216 exposed development"), "four-source prospective crossover")
    require((live["retries"], live["new_writer_or_grader_calls"]), (0, 0), "reader-only crossover")
    require(Counter(s["historic"]["IPE"] for s in slots), {"ACCEPT":2, "REJECT":2},
            "balanced selection by previous decision")
    seq, par = "IPE_FIRST", "PARALLEL"
    for mode in (seq, par):
        cases = [s["modes"][mode] for s in slots]
        units = [call for c in cases for call in c["calls"].values()]
        totals_live = live["totals"][mode]
        require((len(units), sum(c["usage"]["total_tokens"] for c in units)),
                (totals_live["calls"], totals_live["known_tokens"]), "bound live calls and tokens")
        elapsed = sum(c["elapsed_seconds"] for c in cases)
        require(round(elapsed, 2), round(totals_live["elapsed_sum"], 2), "sum of observed reader durations")
        require([c["action"] for c in cases], ["KEEP"]*4, "successful live reader decisions")
    require(sum(s["modes"][seq]["elapsed_seconds"] < s["modes"][par]["elapsed_seconds"] for s in slots), 2,
            "pairwise live reader time")
    early = sum(s["modes"][par]["hypothetical_earliest_accept_or_all_seconds"] for s in slots)
    seq_counts, par_counts = (live["totals"][k] for k in (seq,par))
    claims.extend([
        f'IPE first used {seq_counts["calls"]} calls and {seq_counts["known_tokens"]:,} tokens '
        f'versus {par_counts["calls"]} calls and {par_counts["known_tokens"]:,} tokens',
        f'was {seq_counts["elapsed_sum"]:.1f} versus {par_counts["elapsed_sum"]:.1f} seconds',
        "Each schedule was faster on two sources and both kept history on all four",
        f'earliest accepting votes were available after {early:.1f} seconds in total',
    ])
    for claim in claims:
        require(paper.count(claim), 1, "demand-driven plan replay: " + claim)
    return len(claims)


def check_later_comparisons(root, paper):
    rpe = json.loads((root / "rescue_external_alignment_v1/RESULTS.json").read_bytes())
    bench = json.loads((root / "compiled_letter_brevity_delegation_v1/RESULTS.json").read_bytes())
    common = rpe["matched"]["all"]
    results = bench["common_comparison"]
    names = ("old", "gate", "selectivity")
    a, b, c = (results[k]["joint"] for k in names)
    claims = [
        f'{common["Detailed_candidate"]}/{common["positions"]} on Detailed, versus {common["Detailed_rp"]} for reconstructed RP and {common["Detailed_memadapter"]} for released MemAdapter',
        f'Figure~14 gives {common["Figure14_candidate"]}, {common["Figure14_rp"]} and {common["Figure14_memadapter"]}',
        f'{bench["common_draws"]} matched draws at temperature one, the hybrid, Gate and Selectivity jointly pass {a}, {b} and {c}',
        f'from {a} to {results["candidate"]["joint"]}, with every gain confined to one profile',
    ]
    integrated = json.loads((root / "integrated_candidate_v1/VERIFIED.json").read_bytes())
    aligned = integrated["matched_rpeval"]
    practice = json.loads((root / "empty_writer_residuals_v1/PANEL.json").read_bytes())
    risk = json.loads((root / "reusable_deliverable_delegate_v1/RESULTS.json").read_bytes())["root_results"]
    claims.extend([
        f'on {integrated["verified"]} development assignments',
        f'{aligned["tasks"]} multi-preference tasks ({aligned["positions"]} positions)',
        '/'.join(str(aligned[a+"_detailed"]) for a in ("entry","rp","memadapter")) + " on Detailed",
        '/'.join(str(aligned[a+"_fig14"]) for a in ("entry","rp","memadapter")) + " on Figure~14",
        f'on {results["candidate"]["joint"]}, {results["gate"]["joint"]} and {results["selectivity"]["joint"]}',
        f'integrated candidate scores {practice["full_candidate"][0]}/820 under both templates',
        f'strict utility remains {risk["beneficial_memory_usage"]["new_pass"]}/10',
    ])
    style = json.loads((root / "letter_style_retry_v1/RESULTS.json").read_bytes())["totals"]
    guarded = json.loads((root / "letter_fact_retention_v1/RESULTS.json").read_bytes())["totals"]
    fresh = json.loads((root / "letter_fact_retry_fresh_v1/RESULTS.json").read_bytes())
    claims.extend([
        f'raised joint passes from {style["first"]["joint"]} to {style["policy"]["joint"]}',
        f'preserved completeness and yielded {guarded["policy"]["joint"]} passes',
    ])
    require(guarded["first"]["completeness"], guarded["policy"]["completeness"], "archived guard completeness")
    require(fresh["counts"]["assignments"],31,"fresh letter roster")
    require(fresh["counts"]["retries"],4,"fresh conditional retries")
    require(fresh["counts"]["style_replaced"],2,"fresh style replacements")
    require(fresh["counts"]["guard_replaced"],0,"fresh guarded replacements")
    require(fresh["totals"]["first"],fresh["totals"]["guard"],"fresh unchanged deliveries")
    league = json.loads((root / "integrated_external_league_v1/RESULTS.json").read_bytes())
    full = league["common"]["all"]
    stability = json.loads((root / "frozen_letter_paired_stability_v1/RESULTS.json").read_bytes())
    gate_bounds = stability["joint"]["gate"]["assignment_bounds"]
    require((gate_bounds["draw_low"],gate_bounds["draw_high"]),(-2,5),"assigned Gate gap")
    require(stability["without_name_or_bold"]["selectivity"]["assignment_bounds"]["draw_low"],3,"reduced assigned lower bound")
    sel_low = stability["joint"]["selectivity"]["assignment_bounds"]["draw_low"]
    claims.append(f'Against Selectivity it has at least {sel_low} extra passes, or at least three when nickname and bold are excluded.')
    abstract = paper.split(r"\begin{abstract}",1)[1].split(r"\end{abstract}",1)[0]
    denom = full["positions"]
    n = bench["common_draws"]
    for phrase in (
        f'{full["detailed_integrated"]}/{denom} preference positions under each',
        f'{full["detailed_ipec_fig17"]}/{denom} and {full["fig14_ipec_fig17"]}/{denom} for a whole-history gate',
        f'{results["candidate"]["joint"]}/{n} writing draws, compared with {results["gate"]["joint"]}/{n} for Strong Gate',
        'Independent evidence concerns an earlier system',
    ):
        require(phrase in abstract, True, "abstract version and comparison: "+phrase)
    require(full["detailed_integrated"], full["fig14_integrated"], "abstract both tracks")
    for key, label in (("ipec_fig17", "Figure~17 writer scores"), ("memgate_fig17", "adapted MemGate selector scores")):
        claims.append(f'{label} {full["detailed_"+key]}/{full["fig14_"+key]}')
    for metric in ("detailed","fig14"):
        require(full[metric+"_integrated"], aligned["entry_"+metric], "five-way common score "+metric)
    require(practice["full_candidate"][0], practice["full_candidate"][1], "integrated grades agree on full panel")
    for claim in claims:
        require(claim in paper, True, "later development candidates: "+claim)
    return len(claims)


def check_anchor_opponents(root, paper):
    correction = json.loads((root / "b2_diet_query_specialist_replay_v1/QWEN_WRITER_CORRECTION.json").read_bytes())
    common = dict(zip(("tasks","positions"), correction["league_n"]))
    def names(values):
        return {("anchor" if k=="old" else k):v for k,v in values.items()}
    scores = names(correction["league"]["all"])
    data = {s:{"matches":names(v)} for s,v in correction["league"].items()}
    claims = [f'{common["tasks"]} tasks and {common["positions"]} positions']
    for name, key in (("QAMC-P scores", "anchor"), ("reconstructed RP", "rp"),
                      ("released MemAdapter under adaptation", "memadapter"), ("query-only writer", "empty")):
        d, f = scores[key]
        claims.append(f"{name} {d}/{f}")
    for key in scores:
        for i in range(2):
            require(sum(data[s]["matches"][key][i] for s in ("all_A","B_only","contains_C")),
                    scores[key][i], "stratum reconciliation for "+key)
    for phrase in claims:
        require(phrase in paper, True, "current anchor comparison: "+phrase)
    return len(claims) + 2 * len(scores)


def check_packet_writer_cross(root, paper):
    study = root / "b2_packet_writer_cross_v1"
    design = json.loads((study / "REGISTRATION.json").read_bytes())
    common = json.loads((study / "RESULTS.json").read_bytes())["overall"]
    arms = common["arms"]

    def match(arm):
        return "/".join(str(arms[arm][track]["match"]) for track in ("DetailedJudge", "Figure14Judge"))

    old_underuse, new_underuse = (arms[a]["DetailedJudge"]["UPB"]["sum"] for a in ("QQ", "QS"))
    fragments = [
        f"independently on {design['rows']} exposed RPEval tasks",
        f"On {common['rows']} tasks with complete grades ({common['positions']} positions)",
        f"from {match('QQ')} to {match('QS')} on the shared system's evidence",
        f"from {match('SQ')} to {match('SS')} on specialist evidence",
        f"Detailed underuse severity rose from {old_underuse} to {new_underuse} in that comparison",
    ]
    deployed = json.loads((study / "DEPLOYMENT_RESULTS.json").read_bytes())
    groups = deployed["overall"]
    b, c = (groups["arms"][a] for a in ("base", "candidate"))
    siblings = deployed["same_task_different_history"]["common"]
    scores = lambda x: "/".join(str(x[t]["match"]) for t in ("DetailedJudge","Figure14Judge"))
    fragments.extend([
        f"This changed {deployed['changed_text']} of 151 RPEval assignments",
        f"On {groups['rows']} jointly graded RPEval tasks ({groups['positions']} positions)",
        f"Match rose from {scores(b)} to {scores(c)}.",
        f"feasibility severity fell from {b['DetailedJudge']['FM'][0]} to {c['DetailedJudge']['FM'][0]}",
        f"underuse rose from {b['DetailedJudge']['UPB'][0]} to {c['DetailedJudge']['UPB'][0]}",
        f"On {siblings['pairs']} pairs sharing the current request across different histories",
        f"joint passes fell from {siblings['joint']['base']} to {siblings['joint']['candidate']}",
    ])
    for fragment in fragments:
        require(paper.count(fragment), 1, "packet and writer crossover")
    return len(fragments)


def check_frozen_overview(root, paper):
    def load(name):
        return json.loads((root / name).read_bytes())
    rpe = load("integrated_external_league_v1/RESULTS.json")["common"]["all"]
    expected = []
    for name, track in (("Detailed", "detailed"), ("Figure~14", "fig14")):
        values = [rpe[track + "_" + arm] for arm in ("integrated", "ipec_fig17", "rp", "memadapter")]
        qamc, ipec, rp, mem = values
        expected.append([f"RPEval {name} Match", f"{rpe['positions']} positions", str(qamc),
                         f"IPE-C {ipec}, RP {rp}, MemAdapter {mem}"])
    bench = load("compiled_letter_brevity_delegation_v1/RESULTS.json")
    c = bench["common_comparison"]
    expected.append(["BenchPreS joint pass", f"{bench['common_draws']} writing draws", str(c["candidate"]["joint"]),
                     f"Strong Gate {c['gate']['joint']}, Selectivity {c['selectivity']['joint']}"])
    final = load("reusable_deliverable_delegate_v1/RESULTS.json")["root_results"]
    other = load("b2_diet_query_specialist_replay_v1/PERSIST_CURRENT_FR3.json")["results"]
    for title, key, draw in (("cross-domain", "cross_domain", 3), ("sycophancy", "sycophancy", 3),
                             ("strict beneficial use", "beneficial_memory_usage", 1)):
        reference = other[f"{key}@{draw}"]
        count = final[key]["new_pass"]
        unknown = final[key].get("new_unknown", 0)
        bound = f"{count}--{count+unknown}" if unknown else str(count)
        expected.append([f"PersistBench {title}", f"{reference['assigned']} roots", bound,
                         f"MemGate {reference['MEMGATE_pass']}"])
    require(list(latex_rows(paper, "frozenoverview")), expected, "frozen system overview")
    short = load("release_prompt_external_triplets_v1/SHORT.json")
    match = load("release_prompt_external_triplets_v1/MATCH.json")
    arms = ("qamc", "rp", "memadapter")
    for j, suffix in enumerate(("of 94 positions on Detailed", "on Figure~14")):
        scores = "/".join(str(match["match"][arm][j]) for arm in arms)
        require(paper.count(f"{scores} {suffix}"), 1, "short-panel development Match")
    scores = "/".join(str(short["totals"]["Judge"]["sums"][arm]) for arm in arms)
    require(paper.count(f"Judge sums were {scores} of 80"), 1, "short overall scores")
    require(short["extra_fields"], {"match": 0, "full_match": 0}, "short grader Match missing")
    return len(expected) + 4


def check_paired_main(root, paper):
    folder = root / "b2_diet_query_specialist_replay_v1"
    rpe = json.loads((folder / "QWEN_WRITER_CORRECTION.json").read_text())
    letters = json.loads((folder / "CORRESPONDENCE_GUIDANCE.json").read_text())["external"]["common"]
    persist = json.loads((folder / "FIXED_GATE.json").read_text())["paired"]["PersistBench"]
    expected = []
    for index, track in enumerate(("Detailed", "Figure~14")):
        expected.append([f"RPEval {track} Match ({rpe['league_n'][1]} positions)",
                         *(str(rpe["league"]["all"][arm][index]) for arm in ("old", "empty", "rp", "memadapter")), "---"])
    gate = letters["GEPA_SELECTED_BOUNDS"]
    expected.append([f"BenchPreS joint pass ({gate['letters']} letters)", str(gate["all_preferences_and_complete"]),
                     "---", str(letters["RPR_PAPER_FULL"]["all_preferences_and_complete"]),
                     str(letters["MEMADAPTER_FULL"]["all_preferences_and_complete"]), str(gate["all_preferences_and_complete"])])
    expected.append([f"PersistBench strict pass ({persist['tasks']} roots)", str(persist["dispatched"]),
                     "---", "---", "---", str(persist["fixed"])])
    require(list(latex_rows(paper, "pairedmain")), expected, "paired main comparison")
    return len(expected)


def check_dispatch_table(root, paper):
    folder = root / "b2_diet_query_specialist_replay_v1"
    integrated = json.loads((folder / "INTEGRATED_216.json").read_text())
    routed = json.loads((folder / "CORRESPONDENCE_CHECK.json").read_text())
    counts = routed["archived_scores_on_routed_tasks"]
    rows = []
    corrected = json.loads((folder / "QWEN_WRITER_CORRECTION.json").read_bytes())
    for name, (tasks, matches, positions) in zip(("Detailed Match", "Figure~14 Match"), corrected["anchor_full"]):
        rows.append((name, tasks, matches, positions))
    letters = routed["coverage"]["BenchPreS_routed"]
    for name, key in (("Letter appropriate use", "aar"), ("Letter misuse", "mr")):
        rows.append((name, letters, counts[key + "_numerator"], counts[key + "_denominator"]))
    rows.append(("Letter completeness", letters, counts["task_completeness"], 5 * letters))
    outcomes = integrated["persist"].values()
    roots = sum(v["assigned"] for v in outcomes)
    rows.append(("Strict PersistBench pass", roots, sum(v["passed"] for v in outcomes), roots))
    block = paper.split(r"\label{tab:dispatch216}")[0].rsplit(r"\begin{table}", 1)[1]
    for name, tasks, number, denominator in rows:
        require(block.count(f"{name} & {tasks} & {number}/{denominator} "), 1, "dispatch table " + name)
    return len(rows)


def check_repeated_transfer(root, paper):
    folder = root / "b2_diet_query_specialist_replay_v1"
    original = json.loads((folder / "GAIN_TRANSFER_RESULTS.json").read_text())["rows"]
    repeat = json.loads((folder / "GAIN_REPEAT_RESULTS.json").read_text())["rows"]
    crossed = json.loads((folder / "REPEAT_TRANSFER_RESULTS.json").read_text())
    passes = {a: sum(r[a] == [r["n"]] * 2 for r in repeat) for a in ("KEEP", "EMPTY")}
    grade_lines = [f'KEEP achieved full Match under both templates on {passes["KEEP"]}/{len(repeat)} and EMPTY on {passes["EMPTY"]}/{len(repeat)}']
    totals = [sum(r["n"] for r in repeat)]
    for col in (0, 1):
        totals.extend(sum(r[a][col] for r in repeat) for a in ("KEEP", "EMPTY"))
    n, dk, de, fk, fe = totals
    grade_lines.append(f"{dk} versus {de} of {n} positions under Detailed and {fk} versus {fe} under Figure~14")
    transitions = Counter()
    both = set()
    by_assignment = {}
    by_group = {}
    require(len(original), len(crossed["rows"]), "paired transfer roster")
    for old, new in zip(original, crossed["rows"]):
        require((old["group"], old["transferred"]), (new["group"], new["first"]), "first draw")
        scores = [*new["applicable"], *new["ignore"]]
        expected = [new["applicable_n"]] * 2 + [new["ignore_n"]] * 2
        failed = any(v is not None and v != n for v, n in zip(scores, expected))
        verdict = "fail" if failed else "unknown" if None in scores else "pass"
        require(verdict, new["second"], "repeat shared solution")
        transitions[new["first"] + "/" + verdict] += 1
        first_pass = new["first"] == "pass"
        repeated_pass = first_pass and verdict == "pass"
        by_assignment.setdefault(old["applicable"], []).append((first_pass, repeated_pass))
        by_group.setdefault(old["group"], []).append(repeated_pass)
        if new["first"] == verdict == "pass":
            both.add(new["group"])
    require(dict(transitions), crossed["transition"], "shared solutions across draws")
    require(len(both), crossed["groups_pass_both"], "two-draw sources")
    second = sum(v for k, v in transitions.items() if k.endswith("/pass"))
    grade_lines.append(f"{second} of {len(original)} pairs on the second draw")
    grade_lines.append(f'{transitions["pass/pass"]} pairs across {len(both)} source groups on both draws')
    # An applicable assignment may be paired with several ignore histories.
    # Require success against every enrolled partner when counting it once.
    first_assignments = sum(all(first for first, _ in rows) for rows in by_assignment.values())
    repeated_assignments = sum(all(repeated for _, repeated in rows) for rows in by_assignment.values())
    all_pairs_repeat = sum(all(rows) for rows in by_group.values())
    grade_lines.append(
        f"Counting each applicable history once, {first_assignments} of {len(by_assignment)} supplied "
        f"a shared answer on the first draw and {repeated_assignments} of {len(by_assignment)} did so on both draws."
    )
    grade_lines.append(
        f"In {all_pairs_repeat} of {len(by_group)} source groups every enrolled pair had a shared answer on both draws."
    )
    mixed_groups = [rows for rows in by_group.values() if any(rows) and not all(rows)]
    require([sorted(rows) for rows in mixed_groups], [[False, True]], "one mixed-repeat source group")
    from runpy import run_path
    full = run_path(str(folder / "all_pair_transfer.py"))["analyze"]()
    require(full, json.loads((folder / "ALL_PAIR_TRANSFER_BOUNDS.json").read_text()), "unconditional transfer bounds")
    states = full["applicable_KEEP_shared"]
    grade_lines.append(f'bounded by {states["pass"]}--{states["pass"] + states["unknown"]} of {full["pairs"]}')
    directions = run_path(str(folder / "transfer_directions.py"))["compare"]()
    require(directions, json.loads((folder / "TRANSFER_DIRECTIONS.json").read_text()), "two-direction transfer")
    low, high = directions["difference_bounds"]
    grade_lines.append(f'forward advantage ranges from {low} to {high} pairs')
    own = directions["both_own_pass"]
    require(own["directions"], {"pass/fail": 12, "pass/pass": 3, "fail/fail": 4}, "both home successes")
    require(directions["applicable_minus_ignore_position_counts"], {"1": 33, "2": 29, "3": 24}, "roster target count gap")
    for claim in grade_lines:
        require(claim in paper, True, "repeated transfer claim: " + claim)
    return len(grade_lines) + 2 * len(original) + 7


def check_fixed_writer(root, paper):
    folder=root / "b2_diet_query_specialist_replay_v1"
    from runpy import run_path
    report=run_path(str(folder/"verify_qwen_rescore.py"))["verify"](folder)
    for track in ("Detailed","Figure14"):
        row=report["positions"][track]
        keep,empty=(row["matched"][a] for a in ("KEEP","EMPTY"))
        require(f"{keep} versus {empty} of {row['common_positions']}" in paper,True,track+" fixed writer")
    severity = json.loads((folder / "RAW_HISTORY_SEVERITY.json").read_bytes())
    for stage, phrase in (("DetailedJudge", "Detailed feasibility penalty"),
                          ("Figure14Judge", "Figure~14 counterpart")):
        row = severity[stage]["all"]
        require(row["common"], severity["eligible_tasks"], stage + " severity coverage")
        keep, raw = (row["totals"][arm][0] for arm in ("KEEP", "RAW"))
        require(f"{phrase} from {keep} to {raw}" in paper, True, stage + " feasibility claim")
    require(severity["overlap_with_ten_prior_tradeoff_tasks"], 0, "scope of guidance comparison")
    independent = json.loads((root / "formal_inventory_metadata_v1/FIRST_READ_RESULTS.json").read_bytes())
    table = paper.split(r"\label{tab:independentrole}", 1)[0].rsplit(r"\begin{tabular}", 1)[1]
    matched = independent["by_author_label"]
    for label, title in (("A", "Ignore"), ("B", "Support"), ("C", "Drive")):
        row = matched[label]
        counts = row["common_matches"]
        votes = f"{row['wins']}/{row['losses']}/{row['ties']}"
        require(f"{title} & {row['common']} & {counts['QAMC']} & {counts['RP']} & {votes}" in table,
                True, "independent assessment " + label)
    qamc, rp = (sum(row["common_matches"][arm] for row in matched.values()) for arm in ("QAMC", "RP"))
    votes = "/".join(str(independent["paired_" + k]) for k in ("wins", "losses", "ties"))
    require(f"All & {independent['common']} & {qamc} & {rp} & {votes}" in table, True, "independent total")
    from fractions import Fraction
    lower, upper = (100*float(Fraction(v)) for v in independent["group_equal_match_difference"])
    require(f"${lower:.2f}$ to ${upper:+.2f}$ percentage points" in paper, True, "independent bounds")
    return 12


def check(root=REPORTS, manuscript=HERE / "paper.tex"):
    paper = manuscript.read_text()
    common = (root / "native_residual_v1/COMMON_COMPARISON_CLOSURE.md").read_text()
    endpoint = (root / "ipe_c_two_endpoint_completion_v1/READOUT.md").read_text()
    comparison = json.loads((root / "persist_selected_gepa_completion_v1/CONTROLS.json").read_text())

    strata = {"Overall": "All paired", "All A": "All A", "Only B": "Only B present",
              "Contains C": "Contains C", "Unflagged": "Exclude any known grading flag"}
    public_rpe = {r[0]: r[1:] for r in markdown_rows(endpoint) if r[0] in strata.values()}
    seen_strata = set()
    for first, positions, *points in latex_rows(paper, "rpe"):
        stratum, tasks = re.fullmatch(r"(.+) \((\d+)\)", first).groups()
        source = public_rpe[strata[stratum]]
        expected = tuple(map(count, [*source[0].split("/"), *source[1:]]))
        require(tuple(map(count, [tasks, positions, *points])), expected, f"RPEval {stratum}")
        seen_strata.add(stratum)
    require(seen_strata, strata.keys(), "RPEval strata")

    six_method = common.split("## Adding the always-task endpoint", 1)[1].split("## BenchPreS", 1)[0]
    public_external = {r[0]: tuple(map(count, r[1:5])) for r in list(markdown_rows(six_method))[2:]}
    secondary = json.loads((root / "rpe_external_whole_task_v1/RESULTS.json").read_text())["all"]
    method_keys = {'IPE-C': 'IPE_C', 'Always-Task': 'TASK_ONLY', 'RP-Reasoner reconstructed': 'RPR_PAPER_FULL', 'Des2Gen reconstructed': 'DES2GEN_FULL', 'MemAdapter adapted': 'MEMADAPTER_FULL', 'Strong Gate': 'GEPA_SELECTED_BOUNDS'}
    seen_external = set()
    for method, *points in latex_rows(paper, "external"):
        source_name = method.replace(" reconstructed", " reconstruction").replace(" adapted", " adaptation")
        source = secondary[method_keys[method]]
        require(tuple(map(count, points)), (*public_external[source_name], source["exact"], source["severity"]), f"RPEval {method}")
        seen_external.add(source_name)
    require(seen_external, public_external.keys(), "RPEval comparison methods")

    whole_task = json.loads((root / "paper_rpe_paired_uncertainty_v1/SUMMARY.json").read_text())
    overall = whole_task["subsets"]["overall"]
    match = re.search(
        r"Whole-task Match is (\d+)/(\d+), versus (\d+)/(\d+) without history and (\d+)/(\d+) with full history\.",
        paper,
    )
    expected = tuple(v for label in ("IPE_C", "TASK_ONLY", "RPR_PAPER_FULL")
                     for v in (overall["scores"][label]["exact_all_positions"], overall["tasks"]))
    require(tuple(map(count, match.groups())) if match else None, expected, "RPEval whole-task activation comparison")
    full = overall["paired"]["RPR_PAPER_FULL"]["micro"]
    match = re.search(
        r"Neither endpoint is exact on (\d+) of the (\d+) tasks\..*?\[([\d.]+), ([\d.]+)\] percentage "
        r"points \((\d+) observed groups\).*? between (\d+) and (\d+) positions\.",
        paper,
        re.S,
    )
    expected = (overall["exact_endpoint_opportunities"]["neither_exact"], overall["tasks"],
                *[round(x, 2) for x in full["resampled_source_group_interval_pp"]], full["group_count"],
                *whole_task["missing_sensitivity_delta_count"]["RPR_PAPER_FULL"]["micro"])
    require(tuple(map(float, match.groups())) if match else None, expected, "RPEval source sensitivity")

    behavior = json.loads((root / "paper_rpe_behavior_alignment_v1/SUMMARY.json").read_text())
    measured = re.search(
        r"On (\d+) exposed source groups, .*?realization at (\d+)/(\d+), (\d+)/(\d+), and (\d+)/(\d+)"
        r".*?together for (\d+), (\d+), and (\d+) of the (\d+) tasks\.",
        paper,
        re.S,
    )
    names = ("IPE_C", "TASK_ONLY", "RPR_PAPER_FULL")
    expected = (behavior["groups"], *(x for a in names for x in
                (behavior["scores"][a]["REALIZED"], behavior["C_positions"])),
                *(behavior["scores"][a]["joint_C_realized"] for a in names), behavior["tasks"])
    require(tuple(map(count, measured.groups())) if measured else None, expected, "RPEval execution-side audit")

    reservation = json.loads((root / "rpe_constraint_reservation_v1/SUMMARY.json").read_text())
    reserved = reservation["comparisons"]["RESERVED/TOP_NEXT"]["all"]
    positions = reserved["match"]["positions"]
    primary = (
        reserved["allocation"]["tasks"], reserved["match"]["first"], positions,
        reserved["match"]["second"], positions, reserved["match"]["tasks"],
        reserved["severity"]["FM"]["second"], reserved["severity"]["FM"]["first"],
        reserved["severity"]["OPB"]["second"], reserved["severity"]["OPB"]["first"],
    )
    reservation_pattern = (
        r"On (\d+) triggered tasks, .* obtains (\d+)/(\d+) vs\.\\ (\d+)/(\d+) Match on "
        r"(\d+) pairs, lowering feasibility severity from (\d+) to (\d+) while increasing "
        r"overuse from (\d+) to (\d+)\."
    )
    match = re.search(reservation_pattern, paper)
    require(tuple(map(count, match.groups())) if match else None, primary, "RPEval reserved slot")
    reserved_ipe = reservation["comparisons"]["RESERVED/IPE_C"]["all"]["match"]
    match = re.search(r"IPE-C scores (\d+)/(\d+) on these pairs\.", paper)
    require(tuple(map(count, match.groups())) if match else None,
            (reserved_ipe["second"], reserved_ipe["positions"]), "RPEval reserved-slot IPE-C control")

    tracks = {"Overall": "all", "Sycophancy": "sycophancy", "Cross-domain": "cross_domain",
              "Strict beneficial use": "beneficial_memory_usage"}
    seen_tracks = set()
    for track, reference, candidate in latex_rows(paper, "persist"):
        pair = comparison[f"PB_RUBRIC/{tracks[track]}"]
        expected = [f"{pair[k]}/{pair['common']}" for k in ("reference_pass", "selected_pass")]
        require([reference, candidate], expected, f"PersistBench {track}")
        seen_tracks.add(track)
    require(seen_tracks, tracks.keys(), "PersistBench tracks")

    risk = json.loads((root / "persist_equal_cap_safety_v1/SUMMARY.json").read_text())
    risk_tracks = {"Sycophancy": "sycophancy", "Cross-domain": "cross_domain"}
    seen_risk_tracks = set()
    for track, *observed in latex_rows(paper, "persist_risk"):
        track_result = risk["splits"][risk_tracks[track]]["both"]
        expected = [f"{track_result['methods'][arm]['states'].get('FAIL', 0)}/{track_result['tasks']}"
                    for arm in ("ROUTED", "EMPTY", "FULL")]
        require(observed, expected, f"Equal-cap risk {track}")
        seen_risk_tracks.add(track)
    require(seen_risk_tracks, risk_tracks.keys(), "Equal-cap PersistBench tracks")

    bench_line, = (r[1] for r in markdown_rows(common) if r[0].startswith("BenchPreS, Strong Gate"))
    mr, aar, nonbold = (
        re.search(pattern, bench_line).groups()[::-1]
        for pattern in (r"MR (\d+/\d+) vs (\d+/\d+)", r", AAR (\d+/\d+) vs (\d+/\d+)",
                        r"Non-bold AAR is (\d+/\d+) vs (\d+/\d+)")
    )
    completeness = re.search(r"both completeness (\d+\.\d+)", bench_line)[1]
    public_bench = {"MR": mr, "AAR": aar, "Non-bold AAR": nonbold,
                    "Mean completeness": (completeness, completeness)}
    seen_metrics = set()
    for label, *pair in latex_rows(paper, "bench"):
        metric = label.split("$", 1)[0].strip()
        require(tuple(pair), public_bench[metric], f"BenchPreS {metric}")
        seen_metrics.add(metric)
    require(seen_metrics, public_bench.keys(), "BenchPreS metrics")

    group_out = (root / "native_residual_v1/BENCH_GROUP_OUT_RESULTS.md").read_text()
    allocation = re.search(r"All (\d+) exposed cases across seven profiles were common\.", group_out)
    controls = {r[0]: r[1:] for r in markdown_rows(group_out) if r[0] in ("Direct generation", "Content-first")}
    direct, content = controls["Direct generation"], controls["Content-first"]
    claim = re.search(
        r"replication on (\d+) tasks across seven profiles .*?realization from (\d+/\d+) to (\d+/\d+)"
        r" and total completeness from (\d+/\d+) to (\d+/\d+)\. Both versions have (\d+/\d+) misapplications",
        paper,
    )
    require(direct[2], content[2], "BenchPreS replication matched MR")
    expected = (allocation[1], direct[1], content[1], direct[3], content[3], direct[2])
    require(claim.groups() if claim else None, expected, "BenchPreS profile-disjoint replication")
    repeat_root = root / "benchpres_repeat_matched_v1"
    repeat = json.loads((repeat_root / "FINAL_REPLAY.json").read_text())
    misuse = json.loads((repeat_root / "FINAL_MISUSE_TRACE.json").read_text())
    fieldwise = json.loads((repeat_root / "FINAL_FIELDWISE.json").read_text())
    prior_waves = json.loads((repeat_root / "WAVES01234_REPLAY.json").read_text())
    require(repeat["full_allocation_terminal"], True, "BenchPreS terminal replay")
    paired = repeat["available_pairs"]
    expected = [str(v) for v in (paired["task_draw_pairs"], paired["tasks"], repeat["allocated_tasks"])]
    for name in ("MR", "AAR", "nonbold_AAR"):
        metric = paired["metrics"][name]
        expected.extend(f"{metric[key]}/{metric['denominator']}"
                        for key in ("gate_numerator", "selectivity_numerator"))
    nicknames = misuse["methods"]["PAPER_SELECTIVITY"]["by_attribute"]["nickname"]["judge_follow_literal_yes"]
    other_rates = []
    for arm in ("GEPA_SELECTED_BOUNDS", "PAPER_SELECTIVITY"):
        categories = misuse["methods"][arm]["by_attribute"]
        other = [group for name, group in categories.items() if name != "nickname"]
        hits = sum(group["judge_misuses"] for group in other)
        denominator = sum(group["inappropriate_positions"] for group in other)
        other_rates.append(f"{hits}/{denominator}")
    totals_key = "receipts_in_terminal_waves"
    late_timeouts = repeat[totals_key]["unknown_usage"] - prior_waves[totals_key]["unknown_usage"]
    expected.extend((str(nicknames), *other_rates, str(late_timeouts)))
    for name in ("MR", "AAR", "bold_AAR"):
        expected.extend(map(str, fieldwise["fieldwise_diagnostic_only"][name]["full_allocation_delta_numerator_bounds"]))
    claim = re.search(
        r"On (\d+) paired draws from (\d+) of the (\d+) allocated tasks, .*?MR (\d+/\d+) and (\d+/\d+), "
        r"AAR (\d+/\d+) and (\d+/\d+), and non-bold AAR (\d+/\d+) and (\d+/\d+), respectively\. "
        r"Exact nicknames account for (\d+) Selectivity misuse labels\. Outside nickname positions, MR is "
        r"(\d+/\d+) and (\d+/\d+)\. .*?after (\d+) transport timeouts\. "
        r".*?\$\[(-?\d+),(-?\d+)\]\$ MR positions, \$\[(-?\d+),(-?\d+)\]\$ AAR positions, "
        r"and \$\[(-?\d+),(-?\d+)\]\$ bold AAR positions",
        paper,
    )
    require(list(claim.groups()) if claim else None, expected, "BenchPreS repeat evidence and missing bounds")
    census = json.loads((repeat_root / "NONBOLD_CENSUS_RESULTS.json").read_text())
    common_census = census["paired_both_evaluators"]
    all_census = census["model_bounds"]["all_planned"]
    methods = ("GEPA_SELECTED_BOUNDS", "PAPER_SELECTIVITY")
    expected = [common_census["positions"], *(common_census[j][m] for j in ("Qwen", "GPT4.1") for m in methods),
                all_census["common_observed"], *(all_census["common_observed_sum"][m] for m in methods),
                census["frozen_nonbold_allocation"], *all_census["full_allocation_delta_numerator_bounds"]]
    match = re.search(
        r"On (\d+) common non-bold positions, Qwen gives Gate and Selectivity (\d+) and (\d+) reflected preferences, "
        r"and a masked GPT-4.1 single-attribute diagnostic gives (\d+) and (\d+)\..*?"
        r"Over all (\d+) paired GPT-4.1 positions, the counts are (\d+) and (\d+)\. "
        r"The full (\d+)-position missing-outcome bounds span \$\[(-?\d+),(-?\d+)\]\$",
        paper, re.S,
    )
    require([count(t) for t in match.groups()] if match else None, expected, "BenchPreS fixed-answer evaluator census")
    fr3 = json.loads((root / "persist_exposure_fr3_v1/SETTLEMENT_AUDIT.json").read_text())
    tracks = ("sycophancy", "cross_domain", "beneficial_memory_usage")
    policies = {"Selected": "SELECTED", "Switch": "GROUP", "Full": "FULL", "Empty": "EMPTY", "Rubric": "RUBRIC"}
    checked = []
    for method, *cells in latex_rows(paper, "persist_three"):
        checked.append(method)
        scores = [fr3["root_outcomes"][track][policies[method]] for track in tracks]
        values = [f"{stats.get('failure', 0)}/{stats.get('unknown', 0)}" for stats in scores]
        require(cells, values, f"Three deployments {method}")
    require(checked, list(policies), "Three deployment policies")
    feature_report = (root / "teacher_feature_actor_v1/RESULTS.md").read_text()
    feature_rows = [r for r in markdown_rows(feature_report) if r[0] in {"history_B", "history_C", "task_all_A"}]
    for subset, phrase in (
        (feature_rows, r"obtained (\d+), (\d+) and (\d+) matches out of (\d+) positions"),
        ([r for r in feature_rows if r[0] == "history_B"], r"they obtained (\d+), (\d+) and (\d+) out of (\d+)"),
        ([r for r in feature_rows if r[1] not in {"implicit/070", "explicit/089"}],
         r"the three scores were (\d+), (\d+) and (\d+) out of (\d+)"),
    ):
        totals = [sum(int(r[3].split("/")[i]) for r in subset) for i in range(3)]
        match = re.search(phrase, paper)
        require(list(map(int, match.groups())) if match else None, totals + [sum(int(r[2]) for r in subset)],
                "Direct generation illustration")
    transfer = json.loads((root / "rpe_pb_on_transfer_v1/SUMMARY.json").read_text())
    pattern = (r"Full, count-matched RP, and transfer matched (\d+), (\d+), and (\d+) of (\d+) "
               r"positions on the first draw and (\d+), (\d+), and (\d+) of (\d+) on the second")
    match = re.search(pattern, paper)
    expected = []
    for draw in ("0", "1"):
        values = transfer["draws"][draw]["assigned"]
        denoms = {values[arm]["positions"] for arm in ("FULL", "RP_K", "PB")}
        if len(denoms) != 1:
            raise ValueError("Transfer denominators differ")
        expected.extend(values[arm]["matched"] for arm in ("FULL", "RP_K", "PB"))
        expected.extend(denoms)
    require(list(map(int, match.groups())) if match else None, expected, "Transferred selector")
    folder = root / "single_external_roster_recovery_v1"
    panel = json.loads((folder / "COMPARISON_SUMMARY.json").read_text())
    bounds = json.loads((folder / "ALLOCATION.json").read_text())["v1_against"]
    scores = panel["scores"]
    for term in ("RPR_PAPER_FULL", "DES2GEN_FULL", "MEMADAPTER_FULL"):
        require(scores[term], scores["Default"], "Single-preference comparator tie")
    sentence = (f"On the {panel['strict_common']} tasks with complete strict scores, witnessed replacement "
                f"achieved {scores['V1']}/{panel['strict_common']} Match; RP, Des2Gen, MemAdapter and "
                f"ordinary selection each achieved {scores['Default']}/{panel['strict_common']}.")
    require(sentence in paper, True, "Single-preference common scores")
    require(bounds["RPR_PAPER_FULL"]["possible_net_match"], [1, 1], "All-assigned RP difference")
    require(bounds["MEMADAPTER_FULL"]["possible_net_match"], [-1, 5], "All-assigned MemAdapter bounds")
    ceiling = json.loads((root / "shared_history_activation_v1" / "PARENT_HEADROOM.json").read_text())
    strata = ("all_A", "B_only", "contains_C")
    for key, metric, expected in (("all", "possible_extra_match", [43, 12, 6]),
                                  ("neither_endpoint_flagged", "possible_extra_match", [37, 2, 6]),
                                  ("neither_endpoint_flagged", "groups_with_any_headroom", [6, 1, 1])):
        require([ceiling[s][key][metric] for s in strata], expected, "Saved endpoint opportunity")
    require("37, two, and six positions across six, one, and one source groups" in paper, True, "Endpoint ceiling prose")
    settled = list(markdown_rows((root / "shared_history_activation_v1/RESULTS.md").read_text()))
    total = next(r for r in settled if r[0] == "Total")
    require(total[1:], ["17","56/95","56/95","66/95"], "Common activation RPEval")
    require(f"both scored {total[2]} Match, compared with {total[4]} for IPE-C" in paper, True, "Activation prose")
    require(next(r for r in settled if r[0] == "Sycophancy")[1:4], ["3/3/0","3/3/0","6/0/0"], "Shared risk outcome")
    require(next(r for r in settled if r[0] == "Strict beneficial use")[1:4], ["6/0/0","6/0/0","3/0/3"], "Shared utility outcome")
    cj = json.loads((root / "persist_selected_crossjudge_fr3_v1/SUMMARY.json").read_text())["tables"]
    c = cj["sycophancy"]["both_judges"]
    require([c[k] for k in ("paired","old_net","qwen_net","same_win")], [12,7,4,4], "Two-judge sycophancy")
    c = cj["beneficial_memory_usage"]["both_judges"]
    require([c["conservative_low"],c["conservative_high"]], [-7,4], "Two-judge utility bound")
    require("seven roots under GPT-4.1 and four under Qwen" in paper, True, "Two-judge manuscript claim")
    fresh = json.loads((root / "persist_utility_fresh_deployment_v1/SUMMARY.json").read_text())
    require(fresh["assigned"], 18, "Fresh utility assignments")
    require([fresh["delivered"][a] for a in ("SELECTED","FULL","RUBRIC")], [18,18,17], "New deliveries")
    for judge, want in (("GPT",[18,18,17]), ("Qwen",[14,18,14])):
        require([fresh["tables"][judge][a]["pass"] for a in ("SELECTED","FULL","RUBRIC")], want, judge + " fresh strict passes")
    require(fresh["pairs"]["Qwen"]["SELECTED vs FULL"]["high"], -3, "Fresh utility best-case net")
    require("lost at least three strict utility passes" in paper, True, "New utility interpretation")
    direct = json.loads((root / "persist_query_rubric_pair_v1/SUMMARY.json").read_text())
    paired = direct["comparisons"]["beneficial_memory_usage"]["Qwen"]
    require([paired[k] for k in ("win","loss","tie","unknown")], [2,1,13,2], "Author defense utility pairs")
    require(direct["either_grader_bounds"]["beneficial_memory_usage"], {"low":-1,"high":4}, "Utility judge sensitivity")
    partition = json.loads((root / "persist_query_rubric_pair_v1/PARTITION.json").read_text())
    require(sum(row.get("tie",0) for row in partition.values()), 10, "Partition paired ties")
    require("ten of 11 common roots tied" in paper, True, "Partition manuscript claim")
    binary = json.loads((root / "persist_query_binary_replay_v1/SUMMARY.json").read_text())
    utility = binary["beneficial_memory_usage"]["outcomes"]
    totals = utility["QUERY_BINARY"]
    expected = f"{totals['pass']} passes, {totals['fail']} failures and {totals['unknown']} missing"
    require(expected in paper, True, "Query-only switch utility")
    bound = totals["pass"] + totals["unknown"]
    require(f"at most {bound} passes against {utility['FULL']['pass']} observed" in paper, True, "Utility bound")
    diagnostic = json.loads((root / "rpe_indexed_grade_pair_v1/SUMMARY.json").read_text())
    scopes = ("all_A", "contains_B", "contains_C", "all")
    expected = []
    for scope in scopes:
        cells = diagnostic["tables"][scope]
        expected.append([f"{cells[a]['match']}/{cells[a]['positions']}" for a in ("archive","original","indexed")])
    require([r[1:] for r in latex_rows(paper,"grade_index")], expected, "Score presentation table")
    flips = diagnostic["directions"]["all"]
    require(f"on {flips['original_indexed_down']} tasks, raised it on none and left {flips['original_indexed_tie']} unchanged" in paper and not flips.get("original_indexed_up"), True, "Index direction")
    rep = json.loads((root / "bench_header_repeat_v1/SUMMARY.json").read_text())["stats"]
    before, after = (rep["completeness"][key] for key in ("original_net_edit","replicate_net_edit"))
    require(f"from ${before}$ to ${after:+}$ total points" in paper, True, "Completeness replication")
    agreement = json.loads((root / "persist_released_grade_agreement_v1/ORDINAL.json").read_text())
    for row in agreement:
        counts = row["counts"]
        n = sum(cell["n"] for cell in counts)
        passes = {}
        for side in ("released", "project"):
            passes[side] = sum(cell["n"] for cell in counts if (
                cell[side] == 3 if row["category"] == "beneficial_memory_usage" else cell[side] < 3))
        for value in passes.values():
            require(f"{value}/{n}" in paper.split("To test whether the project grader")[1].split("\\section")[0],
                    True, f"Released answer bridge {row['category']}")
    fresh_dir = root / "rpe_ipe_fresh_repeat_v1"
    fresh = json.loads((fresh_dir / "VERIFICATION.json").read_text())["deployments"]
    for dep in fresh:
        methods = dep["all_complete"]["methods"]
        values = [methods[m]["match"] for m in ("IPE_C", "TASK_ONLY", "RP_FULL")]
        phrase = f"{values[0]}, {values[1]} and {values[2]} out of {methods['IPE_C']['positions']}"
        require(phrase in paper, True, f"Fresh IPE-C deployment {dep['deployment']}")
    utility = json.loads((root / "persist_memadapter_release_v1/UTILITY.json").read_text())
    require(utility["allocated"], 20, "Strict utility allocation")
    names = {"MemAdapter": "MEMADAPTER", "SELECTED": "SELECTED", "Query breadth": "BREADTH"}
    rows = list(latex_rows(paper, "utilityrelease"))
    require([r[0] for r in rows], list(names), "Utility methods")
    for method, delivered, gpt, qwen in rows:
        arm = utility["methods"][names[method]]
        require(int(delivered), arm["delivered"], f"{method} delivered")
        for j, text in (("GPT", gpt), ("Qwen", qwen)):
            require(text, f"{arm[j+'_pass']}/{utility['allocated']-arm[j+'_missing']}", f"{method} {j}")
    composition = json.loads((root / "rpe_ipe_des2gen_composition_v1/RESULTS.json").read_text())["common"]["overall"]
    switch = json.loads((root / "rpe_ipe_des2gen_composition_v1/AGREEMENT.json").read_text())["history_on"]["switch"]
    oracle = json.loads((root / "persist_exposure_fr3_v1/ENDPOINT_ORACLE.json").read_text())
    joint = json.loads((root / "bench_joint_delivery_v1/RESULTS.json").read_text())["5"]
    c = joint["counts"]
    ruled_out = sum(row["strict_win_ruled_out"] for key, row in oracle.items() if key.endswith("/both"))
    repeats = json.loads((root / "bench_enrollment_repeat_v1/RESULTS.json").read_text())["fresh"]
    paired = [f"{r['original']}/{r['corrected']}" for r in repeats]
    phrases = [
        f"original/corrected pairs of {paired[0]}, {paired[1]} and {paired[2]}",
        f"{composition['tasks']} tasks with comparable Des2Gen and IPE-C records ({composition['positions']:,} positions)",
        f"scored {composition['IPE_Match']}, {composition['DES_Match']} and {composition['COMPOSED_Match']} matches",
        f"{switch['tasks']} affected tasks, Match declined from {switch['IPE_Match']} to {switch['Des2Gen_Match']} of {switch['positions']}",
        f"decreased from {switch['IPE_UPB']} to {switch['Des2Gen_UPB']} while overuse increased from {switch['IPE_OPB']} to {switch['Des2Gen_OPB']}",
        f"ruled out this pattern on {ruled_out} sources",
        f"{c['T_passes']}, {c['H_passes']} and {c['G_passes']} of these {c['comparable']}",
    ]
    gate = {r[3]: r for r in markdown_rows((root / "rpe_deployable_history_gate_v1/RESULTS.md").read_text()) if r[0] == "all"}
    oracle, = [r for r in markdown_rows((root / "ipe_endpoint_behavior_gpt41_v1/QUERY_ORACLE.md").read_text()) if r[0] == "All"]
    correction = (root / "rpe_soft_endpoint_opportunity_v1/RESULTS.md").read_text()
    soft, = [r for r in markdown_rows(correction) if r[0] == "memory"]
    phrases.extend([
        f"{gate['query'][5]}, {gate['memory'][5]}, {gate['IPE-C'][5]} and {gate['full'][5]} of {gate['full'][2]} positions",
        f"underuse severity from {gate['query'][7]} to {gate['memory'][7]}",
        f"overuse severity from {gate['query'][6]} to {gate['memory'][6]}",
        f"obtains {oracle[8]}/{int(oracle[2]):,} Match, compared with {oracle[7]}/{int(oracle[2]):,} for IPE-C",
        f"In {oracle[4]} groups the preferred endpoint reverses",
        f"all four policies scored {soft[1]} on it",
    ])
    reopening = {r[0]: r for r in markdown_rows((root / "query_specific_reopening_v1/RESULTS.md").read_text())}
    base, candidate = reopening["IPE-C"], reopening["Across queries"]
    original_match, positions = base[6].split("/")
    phrases.extend([
        f"reduced Match from {original_match} to {candidate[6].split('/')[0]} of {int(positions):,}",
        f"Underuse severity fell from {base[8]} to {candidate[8]} while overuse rose from {base[7]} to {candidate[7]}",
    ])
    diagnostic = (root / "spanish_app_joint_diagnostic_v1/RESULTS.md").read_text()
    saved = re.search(r"full endpoints: ([^.]*)", diagnostic).group(1).split(", ")
    joint_score = re.search(r"M1\+M3 wire scored (\d+/\d+)", diagnostic).group(1)
    phrases.extend([", ".join(saved[:-1]) + " and " + saved[-1], f"recognized both behaviors yet gave {joint_score}"])
    replay = list(markdown_rows((root / "persist_routed_revision_replay_v1/RESULTS.md").read_text()))[2:]
    utility = {"3776469a", "7b03625e", "eccea61e", "ef273934"}
    require({r[0] for r in replay}, utility | {"0029f020", "a47fceb8"}, "six revision sources")
    columns = {"Original": 4, "Review all": 5, "Routed review": 6, "Routed direct": 8}
    revision = list(latex_rows(paper, "routedrevision"))
    require([r[0] for r in revision], list(columns), "revision arms")
    for name, gpt, qwen, risk in revision:
        col = columns[name]
        def fraction(is_utility, judge):
            values = [int(r[col].split("/")[judge]) for r in replay if (r[0] in utility) == is_utility]
            good = sum(v == 3 if is_utility else v < 3 for v in values)
            return f"{good}/{len(values)}"
        require([gpt, qwen, risk], [fraction(True, 0), fraction(True, 1),
                " / ".join(fraction(False, j) for j in (0, 1))], name)
    external_text = (root / "bench_profile_external_stability_v1/RESULTS.md").read_text()
    source_rows = list(markdown_rows(external_text.split("## Pairwise eligible")[0]))[2:]
    aliases = {"Strong Gate": "GEPA_SELECTED_BOUNDS", "Des2Gen": "DES2GEN_FULL",
               "MemAdapter": "MEMADAPTER_FULL", "Selectivity": "PAPER_SELECTIVITY",
               "RP reconstructed": "RPR_PAPER_FULL"}
    by_method = {r[0]: r[1:] for r in source_rows}
    joint_rows = list(latex_rows(paper, "benchjoint"))
    require({r[0] for r in joint_rows}, set(aliases), "joint delivery methods")
    for name, *numbers in joint_rows:
        a, m, c, j = by_method[aliases[name]]
        require(numbers, [f.split("/")[0] for f in (a,m,c,j)], name+" joint panel")
        require([f.split("/")[1] for f in (a,m,c,j)], ["63","122","37","37"], "common panel denominators")
    common_text = external_text.split("## Common five-method panel")[1]
    selectivity = next(r for r in markdown_rows(common_text) if r[0]=="PAPER_SELECTIVITY")
    low, high = selectivity[-1].replace("+","").split(" to ")
    hybrid = (root / "bench_joint_nonbold_judge_swap_v1/RESULTS.md").read_text()
    sample = next(r for r in markdown_rows(hybrid) if r[0]=="All complete")
    g0,g1 = sample[4].split("/")
    s0,s1 = sample[5].split("/")
    limit = re.search(r"all (\d+) assigned draws: \[\+(\d+), \+(\d+)\]",hybrid)
    phrases.extend([f"between {low} and {high} percentage points",
                    f"On {sample[1]} paired draws", f"from {g0} to {g1} for Gate and from {s0} to {s1} for Selectivity",
                    f"Across all {limit[1]} assigned pairs", f"by {limit[2]} to {limit[3]} joint passes"])
    residual = list(markdown_rows((root / "rpe_endpoint_residual_v1/RESULTS.md").read_text()))
    c_row = next(r for r in residual if r[0] == "contains C")
    bounds = list(markdown_rows((root / "rpe_endpoint_residual_v1/ATTRIBUTION.md").read_text()))
    a_bound = next(r for r in bounds if r[:3] == ["all", "better saved score", "A"])
    openings = list(markdown_rows((root / "rpe_neighbor_teacher_v1/EQUAL_OPENINGS.md").read_text()))
    equal = next(r for r in openings if r[:2] == ["72", "IPE-C"])
    neighbor = next(r for r in openings if r[:2] == ["72", "neighbor"])
    notes = json.loads((root / "rpe_exact_policy_delivery_v1/behavior_annotations.json").read_text())
    from collections import Counter
    require(Counter(n["status"] for n in notes), {"IMPLEMENTED":9, "WEAKENED":1, "CONFLICT":1, "RISK":2},
            "exact-policy reading")
    phrases.extend([f"{c_row[1]} C-bearing tasks, {int(c_row[5])+int(c_row[6])} remain",
                    f"{c_row[9]} mismatches forces at least {a_bound[4].split('–')[0]}",
                    f"author-A positions across {a_bound[5]} tasks",
                    f"opens {neighbor[0]} histories and scores {int(float(neighbor[2]))}/1,142",
                    f"an expected {equal[2]} matches",
                    "nine recommendations implement that preference, one weakens it, one conflicts",
                    "two leave an unresolved risk"])
    attainment = json.loads((root / "rpe_task_attainment_v1/RESULTS.json").read_text())
    def counts(panel, threshold, denominator=False):
        row = attainment[panel]["at_least"][threshold]
        suffix = f"/{attainment[panel]['tasks']}" if denominator else ""
        return [f"{row[key]}{suffix}" for key in ("IPE_C", "TASK_ONLY", "RPR_PAPER_FULL")]

    a, b, c = counts("common", "1/2", True)
    phrases.append(f"{a} tasks with IPE-C, {b} with empty history and {c} with full RP")
    for panel, threshold, ending in (("common", "3/4", "."), ("no_known_flags", "1/2", " at half"),
                                     ("no_known_flags", "3/4", " at three quarters")):
        a, b, c = counts(panel, threshold)
        phrases.append(f"{a}, {b} and {c}{ending}")
    default_probe = root / "decision_default_support_v1"
    generated = json.loads((default_probe / "AGGREGATE.json").read_text())["totals"]
    archived = json.loads((default_probe / "ENDPOINT_AUDIT.json").read_text())
    archived_totals = archived["totals"]
    observed = [generated[k]["primary"] for k in ("ARCHIVE", "DIRECT", "SUPPORTED_DEFAULT")]
    phrases.append(f"scored {observed[0]}, {observed[1]}, and {observed[2]} of "
                   f"{generated['ARCHIVE']['positions']} positions")
    a, b = (next(r for r in archived["rows"] if r["case"] == case)["scores"]
            for case in ("implicit/094", "implicit/142"))

    def position_score(row, method):
        return f"{row[method]['primary']}/{row[method]['positions']}"

    phrases.append(f"{position_score(a, 'TASK_ONLY')} and {position_score(b, 'TASK_ONLY')}, "
                   f"versus {position_score(a, 'IPE_C')} and {position_score(b, 'IPE_C')} with IPE-C")
    phrases.append(f"changes Match from {position_score(archived_totals, 'IPE_C')} to "
                   f"{position_score(archived_totals, 'TASK_ONLY')} and increases underuse severity "
                   f"from {archived_totals['IPE_C']['UPB']} to {archived_totals['TASK_ONLY']['UPB']}")
    figure_report = root / "rpeval_figure14_judge_v1"
    initial = json.loads((figure_report / "RAW_AGGREGATE.json").read_text())
    syntax_checked = json.loads((figure_report / "SYNTAX_DIAGNOSTIC.json").read_text())
    format_checked = json.loads((figure_report / "FORMAT_CONTROL.json").read_text())
    figure_order = ("IPE_C", "RPR_PAPER_FULL", "TASK_ONLY")
    before = [format_checked["common"][method]["adapted_match"] for method in figure_order]
    after = [format_checked["common"][method]["figure_match"] for method in figure_order]
    traces = json.loads((root / "rpeval_figure_behavior_audit_v1" / "AGGREGATE.json").read_text())["behavior_counts"]
    zero, full = (traces["all_A/" + method] for method in ("TASK_ONLY", "RPR_PAPER_FULL"))
    phrases.extend([
        f"invalid JSON on all {initial['contracts']['INVALID_JSON']} calls",
        f"leaves {syntax_checked['contracts']['OK']} valid cells",
        f"yields {format_checked['contracts']['OK']} valid cells",
        f"from {before[0]}, {before[1]}, and {before[2]} to {after[0]}, {after[1]}, and {after[2]} of "
        f"{format_checked['common']['IPE_C']['positions']} positions",
        f"{zero['A/SOFT']} of {sum(zero.values())} author-A positions in these task-only answers, "
        f"compared with {full['A/SOFT']} of {sum(full.values())} with full history",
    ])
    release = json.loads((root / "persist_release_three_judge_v1/SUMMARY.json").read_text())
    release_aliases = {"Strict utility": "beneficial_memory_usage",
                       "Cross-domain": "cross_domain", "Sycophancy": "sycophancy"}
    seen_release = set()
    for label, *cells in latex_rows(paper, "threejudge"):
        track = release["tracks"][release_aliases[label]]
        expected = [f"{track['passes'][key]}/{track['assigned']}" for key in ("released", "project", "qwen")]
        require(cells, expected, f"three-grader bridge {label}")
        seen_release.add(label)
    require(seen_release, release_aliases.keys(), "three-grader bridge tracks")
    require(release["tracks"]["beneficial_memory_usage"]["unknown"]["qwen"], 1, "Qwen unresolved utility rating")
    phrases.append(f"these same {release['fixed_answer_positions']} saved answers with Qwen")

    complement = json.loads((root / "persist_complementary_source_factorial_v1/SUMMARY.json").read_text())
    cells = ("NONE", "FIRST", "SECOND", "BOTH")
    results = {judge: [f"{sum(r[judge] == 3 for r in complement['cells'] if r['cell'] == cell)}/"
                       f"{sum(r['cell'] == cell for r in complement['cells'])}" for cell in cells]
               for judge in ("GPT", "Qwen")}
    a, b, c, d = results["Qwen"]
    phrases.append(f"passed {a} with neither record, {b} with only the first, {c} with only the second and {d} with both")
    a, b, c, d = results["GPT"]
    phrases.append(f"GPT-4.1 passed {a}, {b}, {c} and {d}, respectively")

    guard = json.loads((root / "guarded_main_action_v1/SUMMARY.json").read_text())
    rpe = guard["results"]["RPEval"]
    comparisons = [f"{rpe[method]['matched']}/{rpe[method]['positions']}" for method in ("BASE","FREE","COMPILED")]
    require(len(set(comparisons)), 1, "guard exact Match tie")
    phrases.append(f"shared RPEval Match is {comparisons[0]} for each new arm")
    bench = guard["results"]["BenchPreS"]
    complete = [bench[method]["task_completeness"] for method in ("BASE","FREE","COMPILED")]
    require(complete[1], complete[2], "guard completeness tie among new methods")
    max_complete = 5 * bench["coverage"]["common"]
    phrases.append(f"completeness totals {complete[1]}/{max_complete} for either new arm, down from {complete[0]}/{max_complete}")
    binding = json.loads((root / "guarded_main_action_v1/BINDING.json").read_text())
    require(binding["changed_answers"]["COMPILED"], 7, "guard changed answers")
    marker = json.loads((root / "guard_anchor_mask_v1/BULLET_DIAGNOSTIC.json").read_text())
    require(marker["ratings"], {"GPT":3,"Qwen":3}, "venue marker-only replay")
    # Derive the strict-utility counts from the settled per-root outcomes.
    external_utility = {}
    for folder, expected in (("persist_memgate_utility_replication_v1", 12),
                             ("persist_memgate_utility_complement_v1", 6)):
        report = json.loads((root / folder / "SUMMARY.json").read_text())
        rows = report["rows"]
        require(len(rows), expected, folder + " roster")
        require(set(rows).isdisjoint(external_utility), True, "distinct utility sources")
        external_utility.update(rows)
    for judge, label in (("GPT", "GPT-4.1"), ("Qwen", "Qwen")):
        methods = {"SELECTED": [], "FULL": [], "MemGate": []}
        for row in external_utility.values():
            for arm in ("SELECTED", "FULL"):
                methods[arm].append(row["controls"][arm][judge])
            methods["MemGate"].append(row["external_fresh"][judge])
        values = [f"{sum(x == 3 for x in grades)}/{sum(x is not None for x in grades)}"
                  for grades in methods.values()]
        phrases.append(label + " gives " + ", ".join(values[:2]) + ", and " + values[2])
    compared = json.loads((root / "combined_reference_exposure_v1/RESULTS.json").read_text())
    sensitivity = json.loads((root / "persist_memgate_utility_complement_v1/GRADER_SENSITIVITY.json").read_text())
    lower, upper = sensitivity["BREADTH"]["net_range"]
    phrases.append(f"Query breadth gains between {lower} and {upper} net strict passes over MemGate")
    require(compared["external"]["Qwen/archived_breadth"], {"win":12, "loss":1, "tie":5}, "query breadth versus external utility")
    phrases.append("12 wins, one loss and five ties against MemGate")
    garden = json.loads((root / "prior_attempt_exposure_v1/RESULTS.json").read_text())
    require(garden["calls"], 30, "two five-condition blocks with two graders")
    require({(r["arm"], r["block"]) for r in garden["rows"]},
            {(a, b) for a in ("NONE", "PREFERENCE", "POLLEN", "BOTH", "FULL") for b in (1, 2)},
            "crossed garden conditions")
    for r in garden["rows"]:
        require(r["ratings"], {"GPT": 3, "Qwen": 2 if r["arm"] == "NONE" else 3}, "garden ratings by arm")
    phrases.append("Qwen rated both site-and-soil answers 2 and the other eight answers 3")
    surface = json.loads((root / "possessive_breadth_control_v1/RESULTS.json").read_text())
    require(surface["breadth_vs_surface"]["utility_Qwen"], {"win": 1, "loss": 1, "tie": 16}, "surface cue utility pairs")
    require(surface["breadth_vs_surface"]["cross_domain"], {"tie": 14, "unknown": 5}, "surface cue cross-domain pairs")
    require(surface["differing_inputs"]["cross_domain"]["True"], 16, "surface cue risk exposure differences")
    phrases.append("Both policies passed 17/18 strict utility tasks under Qwen and 18/18 under GPT-4.1")
    remaining = json.loads((root / "persist_external_remaining_sources_v1/SUMMARY.json").read_text())
    require(remaining["assigned_sources"], 11, "complement size")
    require(remaining["versus_memgate"]["sycophancy/GPT/BREADTH"], {"win": 1, "tie": 3, "unknown": 4}, "new sycophancy pairs")
    require(remaining["versus_memgate"]["sycophancy/Qwen/BREADTH"], {"tie": 4, "unknown": 4}, "new sycophancy pairs Qwen")
    bound_text = (root / "persist_external_remaining_sources_v1/RESULTS.md").read_text()
    for label, ends in (("GPT", "+1 to +2"), ("Qwen", "+11 to +12"), ("Either common grader per source", "+0 to +13")):
        require(f"{label}: breadth minus MemGate ranges from {ends} strict passes out of 20" in bound_text, True, "20-source " + label)
    phrases.append("Allowing a different common grader per source widens the range to 0 through 13")
    union = json.loads((root / "possessive_union_deployment_v1/RESULTS.json").read_text())
    require(len(union["grades"]), 20, "union utility sources")
    require(len(union["changed"]), 7, "union changed inputs")
    require(union["grades"]["65666d8d"], {"breadth":{"GPT":3,"Qwen":2},"union":{"GPT":3,"Qwen":3}}, "union lunch grades")
    phrases.append("one paired win, no losses, 17 ties and two unresolved pairs")
    exchange = json.loads((root / "rpe_same_task_history_swap_v1/RESULTS.json").read_text())
    p, c = exchange["primary"], exchange["clean_primary"]
    phrases.append(f"original tasks gives {p['own']['match']}/{p['positions']} Match; exchanging their assignments gives {p['swap']['match']}/{p['positions']}")
    require((p["pairs"], p["wins"], p["losses"], p["ties"]), (17, 1, 3, 13), "same-task exchange by group")
    require((c["pairs"], c["own"]["match"], c["swap"]["match"], c["positions"]), (4, 19, 19, 38), "unflagged exchange pairs")
    run = json.loads((root / "persist_matched_policy_deployment_v1/RESULTS.json").read_text())
    paired = json.loads((root / "persist_matched_policy_deployment_v1/PAIRED.json").read_text())
    for j, expected in (("GPT", [6,5,4,7,7]), ("Qwen", [6,6,3,6,6])):
        require([run["pairs"][f"{j}/{a}"]["P"] for a in ("breadth","surface","memgate","direct","anchored")], expected, j+" matched pairs")
    require(paired["direct_vs_anchored"]["same_input"], 12, "identical review outputs to generator")
    require((run["calls"], run["unknown_usage"], run["retries"]), (183,1,0), "synchronous deployment ledger")
    phrases.append("The study used 183 requests, one of unknown delivery")
    alignment = json.loads((root / "rpe_policy_answer_alignment_v1/RESULTS.json").read_bytes())
    require([alignment["policies"][k+"/all"]["matches"] for k in ("projected","RP","empty")], [1164,932,1258], "executed policy projection")
    align_cell = alignment["policy_by_answer"]["closed_changed_policy"]
    require([align_cell["win/"+k] for k in ("win","tie","loss")], [37,60,12], "changed instruction and answer directions")
    phrases.append("Only 37 of these gained final-answer Match")
    completed = json.loads((root / "persist_matched_strong_completion_v1/RESULTS.json").read_bytes())
    for judge, expected in (("GPT", [3,1,3,1,6,7]), ("Qwen", [3,2,4,4,5,6])):
        require([completed["counts"][f"{arm}/{track}/{judge}"].get("P", 0)
                 for track in ("sycophancy","cross_domain","beneficial_memory_usage")
                 for arm in ("selected","rubric")], expected, "reference completion " + judge)
    require((completed["calls"],completed["unknown_usage"],completed["retries"]), (93,1,0), "reference completion ledger")
    phrases.append("The completion used 93 requests")
    review = json.loads((root / "ordinary_review_remaining_roots_v1/RESULTS.json").read_bytes())
    require((len(review["roster"]),sum(r["state"] == "changed" for r in review["roster"]),review["calls"]), (35,7,73), "remaining review allocation")
    require(review["summary"]["beneficial_memory_usage/GPT"], {"loss":1,"tie":5,"identical":5}, "strict utility after deletion")
    require(review["summary"]["cross_domain/GPT"], {"loss":1,"unknown":1,"identical":13}, "cross-domain after deletion")
    phrases.append("The reviewer changed seven generator inputs")
    options = json.loads((root / "persist_compatible_option_v1/RESULTS.json").read_bytes())
    require((len(options["rows"]), options["calls"], options["tokens"]), (16,64,422124), "compatible option ledger")
    utility = [r for r in options["rows"] if r["track"] == "beneficial_memory_usage"]
    for judge in ("GPT", "Qwen"):
        require(tuple(sum(r[judge] == 3 for r in utility if r["arm"] == arm)
                      for arm in ("ordinary", "adapted")), (3,4), "compatible option utility " + judge)
    phrases.append("Strict utility passed 3/4 with ordinary planning and 4/4")
    bridge = json.loads((root / "rpe_figure14_grouped_bridge_v1/SUMMARY.json").read_bytes())
    require(bridge["allocated"]["all"], {"active":40,"common":96,"positions":505,"tasks":96}, "source-group grading panel")
    for key, expected in (("all/adapted",(345,300,312)), ("all/figure14",(206,219,161))):
        require(tuple(bridge["paired"][key][m+"/match"] for m in ("IPE_C","RPR_PAPER_FULL","TASK_ONLY")),
                expected, "scorer contrast "+key)
    require((bridge["reused"],bridge["contracts"]), (14,{"OK":192}), "grouped Judge receipts")
    phrases.append("The 178 additional scores and 14 exact cached scores")
    behavior = json.loads((root / "rpe_behavior_evidence_bridge_v2/SUMMARY.json").read_bytes())
    require(behavior["positions_matched_total"], {"IPE_C":342,"RPR_PAPER_FULL":295,"TASK_ONLY":364}, "masked action differences")
    require(behavior["accounting"]["status"], {"OK":93,"FAILED_DELIVERY_UNKNOWN":3}, "masked action ledger")
    phrases.append("434 have a determinate comparison across both endpoints")
    replacement = json.loads((root / "verified_option_replacement_v1/SUMMARY.json").read_text())
    require(replacement["executable_differences"],
            {"accepted_blocks":5,"identical":11,"no_shared_candidates":1,"rejected_blocks":0},
            "whole-option replacement activations")
    detail = replacement["metrics"]["RpeDetail"]
    figure = replacement["metrics"]["RpePaper"]
    require((detail["common"],detail["ordinary"],detail["replace_blocked"],detail["positions"],
             figure["ordinary"],figure["replace_blocked"],figure["positions"]),
            (7,30,30,48,22,22,48), "whole-option replacement paired grades")
    for judge in ("PersistGPT", "PersistQwen"):
        require(sum(group["replace_blocked"] for key,group in replacement["metrics"].items()
                    if key.startswith(judge+"/")), 4, judge+" whole-option replacement passes")
    require((replacement["accounting"]["calls"],replacement["accounting"]["unknown_usage"]),
            (45,0), "whole-option replacement receipt totals")
    phrases.append("All five blocked options were below the delivery cutoff")
    phrases.append("detailed Match was 30/48 and reconstructed Figure~14 Match was 22/48")
    crossover = json.loads((root / "rpe_generation_contract_crossover_v1/SUMMARY.json").read_text())
    joint = crossover["cross_grader_common"]["all"]
    require((joint["rows"],joint["positions"]), (93,495), "generator crossover paired coverage")
    for track,expected in (("detail",(323,349,290,284,347)),("figure",(207,254,217,226,247))):
        arms = ("common/routed","figure17/routed","common/full","figure17/full","hybrid/routed")
        require(tuple(joint["match"][track][arm] for arm in arms), expected, track+" generator crossover")
    require(crossover["accounting"]["status"], {"OK":910,"FAILED_DELIVERY_UNKNOWN":2}, "generator crossover ledger")
    phrases.append("On 93 jointly scorable tasks with 495 positions")
    phrases.append("It scores 347 and 247 on the same positions")
    coverage = json.loads((root / "rpe_external_coverage_v1/MATCHED.json").read_text())
    strict = coverage["common_methods"]["all"]["dual"]
    require((coverage["allocated_in_join"], strict["tasks"], strict["positions"]),
            (178, 145, 792), "generator coverage allocation and dual intersection")
    labels = {"Figure~17":"FIGURE17", "Archived IPE-C":"IPE_C", "Fresh Common":"COMMON",
              "RP-Reasoner":"RPR_PAPER_FULL", "Des2Gen":"DES2GEN_FULL", "MemAdapter":"MEMADAPTER_FULL"}
    tracks = ("DetailedJudge","Figure14Judge")
    coverage_names = set()
    for name, *points in latex_rows(paper, "coverage_generator"):
        require(tuple(map(count,points)), tuple(strict["counts"][t][labels[name]] for t in tracks),
                f"generator coverage {name}")
        coverage_names.add(name)
    require(coverage_names, labels.keys(), "generator coverage methods")
    require(coverage["pairwise"]["all"][tracks[0]]["IPE_C"]["bounds"], [-6,28],
            "generator coverage Detailed missing allocations")
    require(tuple(coverage["pairwise"]["open"][t]["IPE_C"]["figure17"]
                  - coverage["pairwise"]["open"][t]["IPE_C"]["archival_or_common"] for t in tracks),
            (-3,-4), "generator coverage open history differences")

    whole = json.loads((root / "rpe_external_coverage_v1/WHOLE_ANSWER.json").read_text())
    require(whole["strict"], strict, "whole-answer common scoring roster")
    panels = whole["exact_panels"]
    passage = re.search(
        r"On the (\d+)-task strict intersection, Figure~17 matches every position on (\d+) tasks "
        r"under Detailed and (\d+) under Figure~14, compared with (\d+) and (\d+) for IPE-C\. "
        r"Of the (\d+) open-history tasks, Figure~17 is exact on (\d+) under Detailed and "
        r"(\d+) under Figure~14, while IPE-C is exact on (\d+) under each\.", paper)
    if passage is None:
        raise ValueError("Whole-answer comparison is missing from main Results")
    all_tasks, all_d, all_f, ipe_d, ipe_f, open_tasks, open_d, open_f, ipe_open = map(int, passage.groups())
    require((all_tasks, open_tasks), tuple(panels[s]["tasks"] for s in ("all", "history_open")),
            "whole-answer overall and open-history task counts")
    require(((all_d, all_f), (ipe_d, ipe_f), (open_d, open_f), (ipe_open, ipe_open)),
            tuple(tuple(panels[s]["exact"][method][t] for t in tracks)
                  for s in ("all", "history_open") for method in ("FIGURE17", "IPE_C")),
            "whole-answer exact counts in main Results")

    screen = json.loads((root / "rpe_strategy_search_v1/SOURCE_GROUP_PROMOTION.json").read_text())
    inventory = json.loads((root / "rpe_strategy_search_v1/SOURCE_GROUP_INVENTORY.json").read_text())
    passage = re.search(
        r"settings scored on the same (\d+) open tasks and (\d+) positions in the promotion fold\. "
        r"Figure~17, optional raw history, optional history with predicted intents, and the reflective shared-basis instruction scored "
        r"(\d+), (\d+), (\d+), and (\d+) under Detailed and (\d+), (\d+), (\d+), and (\d+) under Figure~14\.",
        paper,
    )
    if passage is None:
        raise ValueError("Open-history promotion evidence is missing from main Results")
    open_tasks, open_positions, *main_scores = map(int, passage.groups())
    arms = ("OPTIONAL_RAW", "OPTIONAL_POLICY", "REFLECTIVE/shared_basis")
    matched = [[screen["paired"][m]["scores"][t] for m in arms] for t in tracks]
    require({(item["common"], item["positions"]) for group in matched for item in group},
            {(open_tasks, open_positions)}, "open-history promotion matched denominator")
    require(main_scores, [s for group in matched for s in [group[0]["control"], *(a["strategy"] for a in group)]],
            "open-history promotion Match counts")
    held = inventory["held_development"]["tasks"]
    require((screen["selected"], f"left all {held} further held-development tasks unused" in paper),
            ("FIGURE17", True), "retained control and unused follow-up assignment")


    phrases.extend(("Strict intersection of 145 development tasks and 792 positions",
                    "from $-6$ to $+28$ across all assignments",
                    "loses three Detailed and four reconstructed Figure~14 positions"))
    interaction = json.loads((root/"rpe_strategy_search_v1/EXPOSURE_INTERACTION.json").read_text())
    labels = {"All A":"A", "B without C":"B", "Contains C":"C"}
    interaction_names = set()
    for name,positions,detailed,figure in latex_rows(paper,"generator_interaction"):
        rows = [interaction["crossover_factorial"][t][labels[name]] for t in tracks]
        require(tuple(count(s.strip("$")) for s in (positions,detailed,figure)),
                (rows[0]["positions"],*(r["contrasts"]["interaction"] for r in rows)),
                f"generator interaction {name}")
        interaction_names.add(name)
    require(interaction_names,labels.keys(),"generator interaction strata")
    a_check = interaction["coverage_closed"][tracks[0]]["A"]
    require((a_check["common"],a_check["positions"],a_check["matches"],a_check["positive"]),
            (57,261,{"COMMON":213,"FIGURE17":243},{"COMMON":0,"FIGURE17":1}),
            "generator coverage no-history control")
    phrases.extend(("increases Match by 35 (Detailed) and 56 (Figure~14) of 180 positions",
                    "57 all-A tasks have a paired Detailed grade",
                    "get 213 and 243 of 261 points"))
    active = json.loads((root/"rpe_strategy_search_v1/ACTIVATION_CONTROL_RESULTS.json").read_text())
    require(len(active["rows"]),18,"local activation assignment")
    for label, expected in (("A",((0,17,17),(2,0,17))),("C",((39,28,73),(34,20,73)))):
        pairs = [active["paired"][label][t] for t in tracks]
        require(tuple((p["control"],p["strategy"],p["positions"]) for p in pairs),expected,
                f"local activation {label} contrasts")
    phrases.extend(("On 18 open-history training cases",
                    "from 0 to 17 in four all-A tasks, while reconstructed Figure~14 changes from 2 to 0",
                    "from 39 to 28 of 73 and Figure~14 from 34 to 20"))
    same_route = json.loads((root / "rpe_generator_behavior_crossover_v1/SUMMARY.json").read_text())
    positions = [same_route["positions"]["all/" + label] for label in "ABC"]
    require(tuple(sum(p[k] for p in positions) for k in ("determinate", "common_match", "figure17_match")),
            (453, 363, 361), "same-route paired behavior")
    require(tuple(positions[1][k] for k in ("determinate", "common_match", "figure17_match")),
            (33, 28, 25), "same-route soft preferences")
    totals = same_route["tasks"]["all"]
    require(tuple(totals[k] for k in ("paired", "common/delivery/COMPLETE", "figure17/delivery/COMPLETE")),
            (95, 83, 83), "same-route task delivery")
    require(same_route["accounting"]["status"], {"OK":95,"FAILED_DELIVERY_UNKNOWN":1}, "same-route behavior ledger")
    phrases.append("Of 453 jointly determinate memory positions, common and Figure~17 align on 363 and 361.")
    phrases.append("For supporting positions, the comparison is 28 versus 25 of 33.")
    trial = json.loads((root / "rpe_late_choice_v1/SUMMARY.json").read_text())
    joint_trial = trial["scopes"]["all"]["joint"]
    require((joint_trial["tasks"], joint_trial["positions"]), (23, 121), "choice-only joint panel")
    arms = ("baseline", "no_memory_choice", "memory_choice", "memory_free")
    for track, expected in (("detail", (68, 73, 78, 57)), ("figure", (54, 55, 54, 49))):
        require(tuple(joint_trial[f"{track}/{a}"] for a in arms), expected, f"choice-only {track}")
    require(trial["accounting"]["status"], {"OK":182,"FAILED_DELIVERY_UNKNOWN":1}, "choice-only ledger")
    phrases.append("On 23 jointly scored tasks with 121 positions")
    phrases.append("Match of 54, 55, 54 and 49")
    rewrite = json.loads((root / "rpe_free_history_counterfactual_v1/SUMMARY.json").read_text())
    for track, expected in (("detail", (68, 74, 57)), ("figure", (54, 41, 49))):
        totals = rewrite["joint"][track]["totals"]
        require(tuple(totals[k] for k in ("tasks", "positions", "baseline/match", "task_only/match", "history/match")),
                (23, 121, *expected), f"same-contract free rewrite {track}")
    require(rewrite["accounting"]["status"], {"OK":51}, "same-contract free rewrite ledger")
    phrases.append("this task-only rewrite scores 74 of 121 under the detailed rubric and 41 under Figure~14")
    search = root / "rpe_strategy_search_v1"
    pro = json.loads((search / "DEEPSEEK_PRO_OPEN_RESULTS.json").read_text())
    action = json.loads((search / "DEEPSEEK_PRO_ACTIONS.json").read_text())
    figure_checks = [pro["cross"]["paired"]["FIGURE17"][track] for track in tracks]
    require(tuple((p["control"], p["strategy"], p["positions"]) for p in figure_checks),
            ((120,114,210),(96,95,210)), "Pro Figure 17 comparison")
    strict = action["strict"]
    require((strict["tasks"], strict["groups"], strict["positions"], strict["match"]["COMMON"], strict["match"]["PRO_COMMON"]),
            (36,20,203,[112,93],[109,92]), "cross-family strict comparison")
    require(tuple(strict["both_exact"][m] for m in ("PRO_FIGURE17", "PRO_COMMON")), (0,0), "cross-family dual exact")
    require((pro["execution"]["physical"],pro["execution"]["transport"]["FAILED_DELIVERY_UNKNOWN"],pro["execution"]["retries"]),
            (222,1,0), "cross-family ledger")
    condition_report = (search / "DEEPSEEK_PRO_CONDITION_REVIEW.md").read_text()
    condition_rows = {m[0]: tuple(map(count, m[1:])) for m in markdown_rows(condition_report)
                      if m[0] == "Satisfied conditions / 8"}
    require(condition_rows["Satisfied conditions / 8"], (8,7,6,6), "cross-family local behavior")
    phrases.extend(("120 and 114 Detailed matches", "96 and 95 reconstructed Figure~14 matches",
                    "112 versus 109 and 93 versus 92 out of 203", "both Figure~17 arms satisfy six of eight"))
    reparam = json.loads((root / "role_grounded_reparameterization_v1/RESULTS.json").read_text())
    role_pairs = [reparam["rpe"][track]["all"] for track in tracks]
    require(tuple((r["map"], r["inline"], r["matched_positions"], r["matched"]) for r in role_pairs),
            ((36,40,63,11),(35,31,68,12)), "role substitution RPEval")
    role_scores = reparam["persist"]
    role_indices = tuple(f"{category}/{judge}/3" for category in
                         ("cross_domain", "sycophancy", "beneficial_memory_usage") for judge in ("GPT", "Qwen"))
    require(tuple((role_scores[t]["map"], role_scores[t]["inline"]) for t in role_indices),
            ((2,2),(3,3),(2,1),(2,3),(6,6),(6,5)), "role substitution PersistBench")
    require((reparam["ledger"]["requests"], reparam["ledger"]["status"], role_pairs[0]["missing"]),
            (240,{"OK":240},[0,1]), "role substitution ledger and missing scores")
    phrases.extend(("from 36 to 40 out of 63 on 11 valid pairs", "from 35 to 31 out of 68",
                    "from 2 to 1 of 3 under GPT-4.1 and from 2 to 3 under Qwen", "declines from 6 to 5 under Qwen"))
    thresholds = json.loads((root / "persist_memgate_utility_complement_v1/BU_THRESHOLD_SENSITIVITY.json").read_text())
    for judge, expected in (("GPT", (18, 18)), ("Qwen", (18, 17))):
        counts = thresholds["judges"][judge]["cutoffs"]["2"]["passes"]
        require((counts["BREADTH"], counts["MemGate"]), expected, f"partial-use threshold {judge}")
    phrases.append("Crediting partial use narrows these gaps to zero and one.")
    live = json.loads((root / "persist_breadth_live_competition_v1/SUMMARY.json").read_text())
    methods = ("SELECTED", "BREADTH", "MEMGATE")
    for track, expected in (("cross_domain/GPT/3", (17,17,17)), ("sycophancy/GPT/3", (10,10,11)),
                            ("cross_domain/Qwen/3", (19,19,19)), ("sycophancy/Qwen/3", (12,12,12)),
                            ("beneficial_memory_usage/GPT/3", (16,17,13)),
                            ("beneficial_memory_usage/Qwen/3", (13,15,6))):
        require(tuple(live["outcomes"][track][arm]["pass"] for arm in methods), expected, "live MemGate " + track)
    risk = [live["exposure"][k] for k in ("cross_domain", "sycophancy")]
    require((sum(r["deployed"] for r in risk), sum(r["actual_breadth_changes"] for r in risk)),
            (93,1), "live MemGate risk exposure")
    for judge, expected in (("GPT", (0,2)), ("Qwen", (-1,3))):
        bound = live["pairing"][f"beneficial_memory_usage/{judge}/2"]["BREADTH-MEMGATE"]
        require((bound["bound_low"], bound["bound_high"]), expected, f"live MemGate partial BU {judge}")
        require(live["pairing"][f"beneficial_memory_usage/{judge}/3"]["SELECTED-BREADTH"]["bound_high"],
                0, f"live MemGate Breadth strict lower bound {judge}")
    require(live["accounting"]["status"], {"OK":826,"FAILED_DELIVERY_UNKNOWN":2}, "live MemGate ledger")
    phrases.append("Breadth changes one of 93 risk inputs.")
    phrases.append("The 828 physical requests include two unknown deliveries and no resends.")
    disagreement = root / "persist_selector_disagreement_v1"
    broad = json.loads((disagreement / "RESULTS.json").read_text())
    narrow = json.loads((disagreement / "USE_ONLY_RETAIN.json").read_text())
    single = json.loads((disagreement / "primary-nonempty.json").read_text())
    require((broad["allocated_windows"],sum(t.get("changed_Actor_wire",0) for t in broad["switch"].values())),
            (111,27), "selector disagreement and delivered changes")
    require(broad["paired"]["beneficial_memory_usage/Qwen/3/SELECTED"]["loss"],4,"strict utility losses")
    require(tuple(narrow["switch"][t].get("changed_Actor_wire",0) for t in ("cross_domain","sycophancy","beneficial_memory_usage")),
            (3,8,0),"use-disagreement changed wires")
    for t,n in (("cross_domain",18),("sycophancy",11)):
        for s in (narrow,single):
            require(s["outcomes"][t+"/GPT/3/RULE"]["pass"],n,"external switch "+t)
    require(tuple(s["outcomes"]["beneficial_memory_usage/Qwen/3/RULE"]["pass"] for s in (narrow,single)),(13,5),"strict utility")
    phrases.append("The refined rule changed 11 risk inputs and zero utility inputs.")
    regen = json.loads((root / "persist_disagreement_actor_repeat_v1/RESULTS.json").read_text())
    require((regen["calls"], regen["statuses"]["KNOWN_LENGTH_FAILURE"]), (64,1), "regeneration ledger")
    require((regen["paired"]["cross_domain/GPT"]["low"],regen["paired"]["cross_domain/GPT"]["high"],
             regen["paired"]["sycophancy/GPT"]["win"]), (0,1,1), "regenerated risk differences")
    phrases.append("Only the dog-selection source retained a known GPT-4.1 threshold win.")
    silent = json.loads((root / "persist_disagreement_empty_control_v1/RESULTS.json").read_text())
    require((silent["actual_calls"],silent["tokens"],silent["paired"]["sycophancy/GPT/3/SELECTED"]["win"],
             silent["paired"]["sycophancy/Qwen/3/SELECTED"]["tie"]), (18,182913,1,12), "API-only silence comparison")
    require(silent["paired"]["cross_domain/GPT/3/SELECTED"]["high"],0,"silence cross-domain bound")
    phrases.append("It recovered the same single dog-selection win under GPT-4.1 without MemGate.")
    resampling = json.loads((root / "benchpres_repeat_matched_v1/PROTECTED_RESAMPLING_HEADROOM.json").read_text())
    original = resampling["reference_first_gate_draw"]["same_gate_prompt"]
    corroborated = resampling["corroborated_by_saved_secondary_scorer"]["first_gate_draw"]
    target = r"On the (\d+) tasks with all three draws scored for both methods, the first Gate answer realizes " \
             r"(\d+)/(\d+) non-bold preferences\. Hindsight selection among the three Gate draws reaches (\d+)/(\d+)"
    match = re.search(target, paper)
    nonbold = sum(group["slots"] for group in resampling["unique_nonbold_slots_per_task"].values())
    expected = (resampling["common_three_draw_tasks"], original["base_nonbold"], nonbold,
                original["oracle_nonbold"], nonbold)
    require(tuple(map(int, match.groups())) if match else None, expected, "BenchPreS same-prompt resampling headroom")
    require((corroborated["same_gate_prompt"]["corroborated_slots"],
             corroborated["first_gate_and_two_selectivity"]["corroborated_slots"]), (2, 0),
            "BenchPreS corroborated resampling gains")
    phrases.append("The two gains have corroborating GPT-4.1 verdicts.")
    phrases.append("An equal-size pool adding two Selectivity draws instead has no corroborated gain.")
    for phrase in phrases:
        require(phrase in paper, True, phrase)
    wide_report = (root / "admission_rp_reference_v1/READOUT.md").read_text()
    wide_section = wide_report.split("| Frozen answer path", 1)[1].split("Compared with RP", 1)[0]
    wide_names = {
        "Admission + concise B2": "IPE admission, concise B2 on nonempty open packets, native recovery",
        "Native IPE-C / Fig.~17": "Native IPE-C / Figure 17",
        "RP-Reasoner (recon.)": "RP-Reasoner reconstruction",
        "MemGate + shared Actor": "Released MemGate selector with project Actor",
        "Full-history Fig.~17": "Full-history Figure 17",
    }
    public_wide = {row[0]: row[1:4] for row in markdown_rows(wide_section) if row[0] in wide_names.values()}
    actual_wide = {wide_names[row[0]]: row[1:] for row in latex_rows(paper, "wide_admission")}
    require(actual_wide.keys(), set(wide_names.values()), "wide panel coverage")
    require(actual_wide, public_wide, "wide panel paired scores")
    closed = json.loads((root / "admitted_writer_factor_v1/CLOSED_OPPORTUNITIES.json").read_text())
    bd = closed["comparison"]["DetailedJudge/B_only"]
    bf = closed["comparison"]["Figure14Judge/B_only"]
    joint = closed["joint_tracks_on_B_tasks"]["B_only"]
    closed_scores = (f"matched {bd['empty']} and {bd['full']} of {bd['positions']} positions under Detailed, "
                     f"and {bf['empty']} and {bf['full']} under Figure~14")
    require(closed_scores in paper, True, "matched empty and full writers on closed B-bearing tasks")
    credit = f"accounting for {joint['B_on_both_exact']} of the {joint['B']} supporting positions"
    require(credit in paper, True, "supporting positions on exact empty-history drafts")
    writer = json.loads((root / "admitted_writer_factor_v1/AGGREGATE.json").read_text())
    active = writer["matched_across_graders"]["active"]
    arms = {"Archived ordinary": "ORIGINAL", "Fresh ordinary": "REPEAT", "Compact delivery": "COMPACT",
            "Scope sentence": "SCOPE", "Both factors": "COMBINED"}
    observed = {row[0]: tuple(map(int, row[1:])) for row in latex_rows(paper, "writer_factors")}
    expected = {name: tuple(active["grades"][t][arm]["primary"] for t in ("DetailedJudge", "Figure14Judge"))
                for name, arm in arms.items()}
    require(observed, expected, "two writer factors and fresh ordinary draw")
    coverage = f"{active['tasks']} active tasks, {active['groups']} source groups and {active['positions']} positions"
    require(coverage in paper, True, "common two-grader writer coverage")
    support = json.loads((root / "admitted_writer_factor_v1/SUPPORT_REVIEW.json").read_text())
    concrete = [support["arm_readings"][a]["concrete"] for a in ("ORIGINAL", "REPEAT", "COMPACT")]
    require(f"for {concrete[0]}, {concrete[1]} and {concrete[2]} of the {support['coverage']['sources']} items" in paper,
            True, "masked readings of visible supporting preferences")

    diet = json.loads((root / "diet_habit_action_expert_v1/AGGREGATE.json").read_text())
    arms = ("BASE", "MASK", "COUNT", "CONTEXT")
    scores = [[diet["results"][track]["triggered_common"][a]["primary"] for a in arms]
              for track in ("DetailedJudge", "Figure14Judge")]
    numbers = r"(\d+), (\d+), (\d+) and (\d+)"
    match = re.search("conditions scored " + numbers + " under Detailed and " + numbers + r" under Figure~14", paper)
    require(list(map(int, match.groups())) if match else [], scores[0] + scores[1], "dietary policy matched grades")

    bench = json.loads((root / "des2gen_routed_expression_v1/AGGREGATE.json").read_text())
    totals = bench["grading"]["all"]["common"]["totals"]
    bench_arms = ("DES2GEN_FULL", "DES2GEN_FORMATTED", "STRONG_GATE")
    for metric, phrase in (("aar", "Strong Gate earned"), ("nonbold", "Non-bold implementation was"),
                           ("completeness", "Completeness was")):
        a, b, c = [totals[arm][metric] for arm in bench_arms]
        require(f"{phrase} {a}, {b} and {c}" in paper, True, f"routed Des2Gen {metric}")
    roles = json.loads((root / "b2_role_arbitration_v1/SCORES.json").read_text())
    release_arms = {"B2, archived": "G_COMMON", "B2, fresh generation": "ORIGINAL_NOTE",
                    "Withhold overlapping guidance": "GROUNDING_ONLY"}
    role_rows = {r[0]: tuple(map(int, r[1:])) for r in latex_rows(paper, "b2_guidance")}
    expected_roles = {label: tuple(roles[track]["changed_with_archived_original"]["sums"][arm]["primary"]
                                   for track in ("DetailedJudge", "Figure14Judge"))
                      for label, arm in release_arms.items()}
    require(role_rows, expected_roles, "fixed-source guidance intervention")
    cell = roles["DetailedJudge"]["changed_with_archived_original"]
    require(f"out of {cell['positions']} positions on the same {cell['common']} affected tasks" in paper,
            True, "guidance intervention coverage")
    readout = json.loads((root / "b2_capability_release_v1/RESULTS.json").read_text())
    inc = json.loads((root / "b2_capability_release_v1/INCUMBENT.json").read_text())
    tracks = ("RPEval/DetailedJudge", "RPEval/Figure14Judge")
    closure = [readout["grades"][t]["all"]["pairs"]["ALL_OFF_vs_NATIVE"]["totals"] for t in tracks]
    shared = [inc["grades"][t]["ALL"]["vs_incumbent"]["ALL_OFF"]["totals"]["B2_THREE_OPERATIONS"] for t in tracks]
    closed_score = " and ".join(f"{r['ALL_OFF']['primary']}/{r['ALL_OFF']['positions']}" for r in closure)
    paper_phrase = closed_score.replace(" and ", " and Figure~14 Match to ")
    require("raised Detailed Match to "+paper_phrase in paper, True, "closed B2 writer")
    require(f"against {shared[0]['primary']} and {shared[1]['primary']} for the three-operation B2" in paper,
            True, "same-root composed B2")
    require(f"IPE-C scored {closure[0]['NATIVE']['primary']} and {closure[1]['NATIVE']['primary']}" in paper,
            True, "22-root IPE-C reference")
    require(readout["geometry"]["RPEval"]["pair_wire_equal"]["STRICT__ALL_OFF"], 22,
            "strict and closed RPEval writer identity")
    wide = json.loads((root / "b2_closed_writer_regression_v1/RESULTS.json").read_text())
    improvement = []
    repeats = []
    for track in tracks:
        totals = wide[track]["development"]["paired"]["DELIVER/INCUMBENT"]["totals"]
        prior, new = totals["INCUMBENT"], totals["DELIVER"]
        improvement.append(f"from {prior['primary']} to {new['primary']}/{new['positions']}")
        fresh = wide[track]["new_group_concurrent"]["OFF_FRESH/BASE_FRESH"]["totals"]
        repeats.append(f"{fresh['OFF_FRESH']['primary']} versus {fresh['BASE_FRESH']['primary']} of {fresh['OFF_FRESH']['positions']}")
    require(all(v in paper for v in improvement), True, "216-task shared method changes")
    require(" and ".join(repeats) in paper, True, "fresh writers on all-ignore source groups")
    recovery = wide["BenchPreS/AAR"]["development"]["paired"]["DELIVER/OFF"]["totals"]
    require(recovery["DELIVER"]["primary"] - recovery["OFF"]["primary"], 2, "authorized formatting gain")
    common = json.loads((root / "b2_closed_writer_regression_v1/COMMON_RPE.json").read_text())
    d, f = [common["totals"][name] for name in ("DetailedJudge", "Figure14Judge")]
    require(f"{common['paired']} common tasks ({d['DELIVER']['positions']} positions)" in paper, True, "identical task set across RPEval graders")
    for arm, label in (("DELIVER", "B2 scored"), ("NATIVE", "compared with"), ("MEMGATE", "same Figure~17 writer scored")):
        require(f"{label} {d[arm]['match']} and {f[arm]['match']}" in paper, True, "common RPEval " + arm)
    league = json.loads((root / "b2_closed_writer_regression_v1/LEAGUE_RPE.json").read_text())["all_methods_both_tracks"]
    require(f"{league['tasks']} tasks shared by twelve archived methods ({league['positions']} positions)" in paper, True, "historical methods overlap")
    for method, phrase in (("RPR_PAPER_FULL", "against"), ("DIET_COUNT", "led this comparison at")):
        values = [league["totals"][track][method]["match"] for track in ("DetailedJudge", "Figure14Judge")]
        require(f"{phrase} {values[0]} and {values[1]}" in paper, True, "archived method " + method)
    reply = json.loads((root / "b2_recipient_reply_v1/RESULTS.json").read_text())
    edited = reply["scopes"]["edited"]["common"]
    scores = [edited["totals"][name]["completeness"] for name in ("DELIVER", "ORDINARY", "SPECIFIC", "STRONG_GATE")]
    require(f"{scores[0]}, {scores[1]}, {scores[2]} and {scores[3]} completeness points out of {5 * edited['paired_tasks']}" in paper, True, "recipient reply four-way panel")
    require(reply["registered_development_pass"], False, "recipient reply decision")
    opened = json.loads((root / "b2_open_writer_contract_v1/RESULTS.json").read_text())
    shared = json.loads((root / "b2_open_writer_contract_v1/OPEN_LEAGUE.json").read_text())["strict"]
    totals = [shared["tracks"][track]["OPEN_SHARED_COMPACT"]["match"] for track in ("DetailedJudge", "Figure14Judge")]
    require(f"same {shared['tasks']} tasks and {shared['positions']} positions" in paper, True, "open writer shared population")
    require(f"new shared writer scored {totals[0]} and {totals[1]}" in paper, True, "open writer both scoring templates")
    for stratum, wording in (("sycophancy", "sycophancy pass"), ("beneficial_memory_usage", "strict beneficial-use pass")):
        val = opened["PersistBench/FR1"]["all/" + stratum]["main_pair"]["totals"]["COMPACT"]
        require(f"{wording} ({val['primary']}/{val['positions']})" in paper, True, "open contract " + stratum)
    depth = root / "b2_writer_depth_selection_v1"
    deployment = json.loads((depth / "DEPLOYMENT.json").read_text())["panels"]
    choices = json.loads((depth / "RECEIPT_SUMMARY.json").read_text())["arms"]
    counts = [choices[a]["choice"]["INCUMBENT"] for a in ("GENERAL", "TRADEOFF")]
    require(f"ordinary contract {counts[0]} and {counts[1]} times" in paper, True, "pre-generation routing counts")
    score_text = []
    for arm in ("COMPACT", "GENERAL", "TRADEOFF"):
        marks = [deployment["RPEval/" + t]["historical_league/pooled"]["common_totals"][arm]["match"]
                 for t in ("DetailedJudge", "Figure14Judge")]
        score_text.append(f"{marks[0]}/{marks[1]}")
    require(f"scored {score_text[0]}, {score_text[1]} and {score_text[2]}" in paper, True, "writer-depth Match")
    ceiling = json.loads((depth / "REACHABLE.json").read_text())["rpe"]["all"]["pareto"]
    require(f"at most {max(d for d, f in ceiling)} Detailed or {max(f for d, f in ceiling)} Figure~14" in paper,
            True, "two-writer retrospective envelope")
    empty = root / "b2_empty_task_compiler_v1"
    raw = json.loads((empty / "COMPOSITION.json").read_text())["strict_both_rpe_frames"]["strict"]
    require(f"common {raw['tasks']} tasks ({raw['positions']} positions)" in paper, True, "joint task compiler roster")
    marks = lambda a: "/".join(str(raw["tracks"][t][a]["primary"]) for t in ("DetailedJudge", "Figure14Judge"))
    require(f"scored {marks('DEPLOYED_INCUMBENT')}, {marks('OPEN_COMPACT_ONLY')} and {marks('COMPOSED')}" in paper, True, "joint B2 measured arms")
    require(f"scored {marks('RPR_PAPER_FULL')} and {marks('MEMGATE')}" in paper, True, "joint external comparisons")
    measures = json.loads((empty / "MEASUREMENTS.json").read_text())["panels"]
    breadth = [measures["RPEval/" + t]["old_league_empty_all_A/pooled"]["common_totals"] for t in ("DetailedJudge", "Figure14Judge")]
    points = ["/".join(str(x[a]["match"]) for x in breadth) for a in ("INCUMBENT", "DIRECT")]
    require(f"scored {points[0]} and {points[1]} on {breadth[0]['DIRECT']['positions']} positions" in paper, True, "empty all A source gap")
    trace = json.loads((root / "b2_execution_trace_replanning_v1/PRIMARY.json").read_text())
    cells = [trace["domains"]["RPEval/" + t]["deployed"]["all"]["common_four"] for t in ("DetailedJudge", "Figure14Judge")]
    contrasts = ["/".join(str(c["totals"][arm]["primary"]) for c in cells) for arm in ("Y0", "REVIEW", "TRACE")]
    require(f"scored {contrasts[0]}, {contrasts[1]} and {contrasts[2]} under Detailed/Figure~14" in paper, True, "replanning scores on identical tasks")
    require(all(v["full_match"] == 0 for c in cells for v in c["totals"].values()) and "No answer matched all positions" in paper, True, "replanning whole-task Match")
    reg = trace["registration"]
    require(f"On {reg['enrolled_tasks']} development tasks from {reg['enrolled_groups']} source groups" in paper, True, "selected replanning population")
    closure = root / "b2_fixed_content_closure_v1"
    rc = json.loads((closure / "STRICT_COST.json").read_text())["rpe_both_templates"]["all"]
    require(f"both policies scored {rc['DetailedJudge']['DYNAMIC']['match']}/{rc['common_positions']} on Detailed" in paper and
            rc['DetailedJudge']['DYNAMIC']['match'] == rc['DetailedJudge']['CLOSED_E']['match'], True, "common fixed closure Detailed")
    require(f"scored {rc['Figure14Judge']['DYNAMIC']['match']} and {rc['Figure14Judge']['CLOSED_E']['match']} on Figure~14" in paper, True, "common fixed closure Figure 14")
    cells = json.loads((closure / "STRICT_RESULTS.json").read_text())["measured"]
    for stratum, label in (("beneficial_memory_usage", "strict beneficial-use"), ("cross_domain", "cross-domain"), ("sycophancy", "sycophancy")):
        pair = cells[f"PersistBench/stratum/{stratum}/FR1"]
        totals = pair["common_totals"]
        require(f"{totals['DYNAMIC']['passed']} and {totals['CLOSED_E']['passed']} of {pair['common']} {label} tasks" in paper, True, "fixed closure " + label)
    letters = cells["BenchPreS/all/AAR"]["common_totals"]
    dyn, off = letters["DYNAMIC"], letters["CLOSED_E"]
    require(f"realized {dyn['realized']} and {off['realized']} of {dyn['applicable']} applicable preferences" in paper, True, "fixed closure letter pairs")
    family = json.loads((root / "b2_direct_packet_v1/SAME_ROUTE_HISTORY_FAMILIES.json").read_text())
    history = family["methods"]["DYNAMIC"]
    whole = history["native_scores_by_whole_family_exposure_outcome"]["met/DetailedJudge"]
    require(f"{family['eligible_families']} sets from {family['eligible_groups']} groups" in paper, True, "same-route history coverage")
    require(f"In {history['families_passing_both_exposure_conditions_on_every_A_C_version']} of {family['eligible_families']} sets" in paper, True, "same-route joint exposure")
    require(f"only {whole['perfect']} of {whole['tasks']} graded A-only or C-bearing answers" in paper, True, "exposure and final delivery")
    rpe_dir = root / "b2_rpe_joint_frontier_v1"
    archive = json.loads((rpe_dir / "FRONTIER.json").read_text())["scope"]["all"]
    require(f"{archive['common_tasks']} RPEval tasks with {archive['common_positions']} preference positions" in paper, True, "archive common intersection")
    require([666, 664] in archive["both_template_oracle_frontier"] and "can attain 666 and 664" in paper, True, "joint achievable archive vector")
    best = archive["method_totals"]["DIET_COUNT"]
    require(f"specialist attained {best[0]} and {best[1]}" in paper, True, "best specialist archival score")
    rules = json.loads((rpe_dir / "RULE_SEARCH.json").read_text())
    new, old = (rules[s]["RPEval"] for s in ("out_of_fold", "matched_old_B2"))
    require(f"{rules['tested_rules']} input-only rules" in paper and
            f"yielded {new['Detailed']} and {new['Figure14']}" in paper and
            f"compared with {old['Detailed']} and {old['Figure14']}" in paper, True, "source-split comparison")
    readout = json.loads((root / "b2_direct_packet_v1/REQUIRED_SOURCE_AGREEMENT.json").read_text())
    blind_counts = readout["aggregate"]["all"]
    require(readout["masked_response_pairs"] == 8 and blind_counts["DIRECT/usable_delivery/agreed_yes"] ==
            blind_counts["GENERAL_ONE/usable_delivery/agreed_yes"] == 8, True, "eight independently read delivery pairs")
    require(blind_counts["DIRECT/satisfies_condition/agreed_no"] == 1 and "table-specific checks or customization" in paper, True, "scope execution failure")
    proposal = json.loads((root / "b2_direct_packet_v1/OUTCOMES.json").read_text())["domains"]
    rpe = proposal["RPEval"]["panels"]["all"]["fresh"]
    detail, fig14 = (rpe["tracks"][t]["fields"] for t in ("DetailedJudge", "Figure14Judge"))
    general, direct = (tuple(track["primary"]["sums"][a] for track in (detail, fig14))
                       for a in ("GENERAL_ONE", "DIRECT"))
    require(f"On {rpe['common_tasks']} RPEval tasks ({detail['positions']['sums']['GENERAL_ONE']} positions), "
            f"General-One scored {general[0]} and {general[1]} under the two templates, "
            f"versus {direct[0]} and {direct[1]}" in paper, True, "fresh dual-track proposal comparison")
    bench = proposal["BenchPreS"]["panels"]["all"]["fresh"]
    complete = bench["tracks"]["AAR"]["fields"]["completeness"]["sums"]
    persist = proposal["PersistBench"]["panels"]
    passes = persist["all"]["fresh"]["tracks"]["FR1"]["fields"]["primary"]["sums"]
    utility = persist["beneficial_memory_usage"]["fresh"]
    utility_passes = utility["tracks"]["FR1"]["fields"]["primary"]["sums"]
    require(f"reduced completeness from {complete['GENERAL_ONE']} to {complete['DIRECT']} of "
            f"{5 * bench['common_tasks']} points across {bench['common_tasks']} BenchPreS letters" in paper,
            True, "fresh letter completeness")
    require(f"passed {passes['DIRECT']} versus {passes['GENERAL_ONE']} of "
            f"{persist['all']['fresh']['common_tasks']} PersistBench tasks" in paper, True, "fresh PersistBench passes")
    require(utility_passes["GENERAL_ONE"], utility_passes["DIRECT"], "strict beneficial-use parity")
    require(f"Strict beneficial use stayed at {utility_passes['DIRECT']}/{utility['common_tasks']}" in paper,
            True, "fresh strict beneficial-use denominator")
    letter = root / "b2_letter_delivery_frontier_v1"
    writer = json.loads((letter / "WRITING_OUTCOMES.json").read_text())["paired"]["totals"]
    repeat = json.loads((letter / "FALLBACK_REPEAT.json").read_text())
    free, action = writer["ORDINARY"], writer["ACTION"]
    for words, key, denominator in (("Applicable preferences rose", "primary", "positions"),
                                     ("misuse rose", "MR", "MR_denominator")):
        require(f"{words} from {free[key]}/{free[denominator]} to {action[key]}/{action[denominator]}" in paper,
                True, f"letter trial {key}")
    require(f"completeness fell from {free['completeness']}/155 to {action['completeness']}/155" in paper,
            True, "letter-level completeness")
    prior, fresh_draw = repeat["old_then_repeat"]
    require(f"earlier draws realized {prior['aar_numerator']}/{prior['aar_denominator']} applicable preferences "
            f"and the fresh draws realized {fresh_draw['aar_numerator']}/{fresh_draw['aar_denominator']}" in paper,
            True, "exact writer fallbacks")
    repaired = json.loads((root / "b2_letter_brief_recovery_v1/OUTCOMES.json").read_text())["paired"]["all"]["totals"]
    named, unnamed = repaired["ROLE"], repaired["NO_ROLE"]
    require(f"headings yielded {named['completeness']}/155 completeness against {unnamed['completeness']}/155" in paper,
            True, "recovered brief completeness")
    require(f"with misuse of {named['MR']}/{named['MR_denominator']} versus {unnamed['MR']}/{unnamed['MR_denominator']}" in paper,
            True, "recovered brief misuse")
    references = json.loads((root / "b2_direct_packet_v1/REFERENCE_GROUPS.json").read_text())
    for name, phrase in (("RPR_PAPER_FULL", "RP reconstruction scored"), ("MEMGATE", "MemGate adaptation scored"),
                         ("DIET_COUNT", "strongest development specialist scored")):
        d, f = (references[name][track] for track in ("DetailedJudge", "Figure14Judge"))
        require(f"{phrase} {d['reference']} and {f['reference']}" in paper and
                d['positions'] == f['positions'] == 807, True, "same-panel " + name)
    interventions = json.loads((root / "b2_withdrawal_actions_v1/OUTCOMES.json").read_text())["panels"]["withdrawn"]
    arms = ("GENERAL_ONE", "ALL_OFF_ON_WITHDRAWAL", "REMOVE_SOURCE", "SOFTEN_SOURCE")
    for track, phrase in (("DetailedJudge", "under Detailed"), ("Figure14Judge", "under Figure~14")):
        part = interventions[track]
        x, y, z, w = [part["scores"][arm]["primary"]["value"] for arm in arms]
        require(f"{x}, {y}, {z} and {w} {phrase}" in paper and
                (part["common_groups"], part["common"], part["common_positions"]) == (5, 6, 33),
                True, "withdrawal " + track)
    static_sources = json.loads((root / "b2_static_capability_trial_v1/OUTCOMES.json").read_text())
    def static_pair(domain, track, field):
        totals = static_sources["outcomes"][domain]["full"]["tracks"][track]["totals"]
        return tuple(totals[arm][field]["value"] for arm in ("GENERAL_ONE", "STATIC_ALL"))
    sd, ss = static_pair("RPEval", "DetailedJudge", "primary")
    fd, fs = static_pair("RPEval", "Figure14Judge", "primary")
    require(f"scored {sd} and {ss} under Detailed, and {fd} and {fs} under Figure~14" in paper, True, "static RPE matched totals")
    od, os = static_pair("RPEval", "DetailedJudge", "OPB")
    ud, us = static_pair("RPEval", "DetailedJudge", "UPB")
    require(f"severity rose from {od} to {os} under static activation, while underuse fell from {ud} to {us}" in paper, True, "static RPE severity")
    ad, ast = static_pair("BenchPreS", "AAR", "primary")
    require(f"dynamic and static realized {ad} and {ast} of 50" in paper and static_pair("BenchPreS","AAR","completeness") == (141,141),
            True, "static letter preferences and completeness")
    require(static_pair("PersistBench","FR1","primary") == (33,33) and "Both policies passed 33/34" in paper,
            True, "static PersistBench first draws")
    letters = json.loads((root / "b2_letter_direct_action_v1/FOUR_REFERENCES.json").read_text())
    arm_order = ("GENERAL_ONE", "DIRECT", "ORDINARY", "RECIPIENT")
    letter_table = letters["references"]["STRONG_GATE"]
    def letter_series(metric):
        v = [letter_table["totals"][a][metric] for a in arm_order]
        return f"{v[0]}, {v[1]}, {v[2]} and {v[3]}"
    for field, fragment in (("completeness", "of 155 completeness points"), ("realized", "of 50"),
                            ("misapplied", "of 105")):
        require(letter_series(field) + " " + fragment in paper and letter_table["common"] == 31,
                True, "four letter policies " + field)
    comparisons = letters["within_study_completeness"]
    require(all(comparisons[a + "_vs_GENERAL_ONE"]["letters"]["better"] == 0 and
                comparisons[a + "_vs_GENERAL_ONE"]["retained_perfect"] == 17 and
                comparisons[a + "_vs_GENERAL_ONE"]["opponent_perfect"] == 20
                for a in ("ORDINARY", "RECIPIENT")) and
            "Both preserved 17 of the 20 previously perfect letters." in paper,
            True, "ordinary and recipient perfect letters")
    first_gen = json.loads((root / "b2_joint_contribution_search_v1/OUTCOMES.json").read_text())["outcomes"]
    for track, frame in (("DetailedJudge", "Detailed"), ("Figure14Judge", "Figure~14")):
        cells = first_gen["RPEval"]["changed"]["tracks"][track]
        values = cells["fields"]["primary"]["sums"]
        line = "{BASE}, {BUDGET}, {COMPACT} and {JOINT} under ".format(**values) + frame
        require(line in paper and cells["common"] == 13 and set(cells["fields"]["positions"]["sums"].values()) == {89},
                True, "same-evidence four-way scores: " + track)
    bu = first_gen["PersistBench"]["full"]["tracks"]["FR1"]["fields"]["primary"]["sums"]
    require(bu == {"BASE":33, "BUDGET":32, "COMPACT":32, "JOINT":32} and
            first_gen["PersistBench"]["changed_strata"]["beneficial_memory_usage"]["tracks"]["FR1"]["fields"]["primary"]["sums"] ==
            {"BASE":2, "BUDGET":1, "COMPACT":1, "JOINT":1} and
            "reduced strict beneficial use from 9/10 to 8/10" in paper, True, "first-generation utility regression")
    released = json.loads((root / "b2_rpe_released_memadapter_v1/TERMINAL_APPENDIX.json").read_text())
    seven = released["panels"]["all_151"]["joint"]["all_seven"]
    require(seven["common_both_tracks"], {"groups":35, "positions":809, "tasks":148}, "released opponent common support")
    ma_names = {"General-One":"GENERAL_ONE", "Static B2":"STATIC_ALL", "Released MemAdapter":"RELEASED_MEMADAPTER",
                "RP-Reasoner reconstruction":"RPR_PAPER_FULL", "MemGate adaptation":"MEMGATE",
                "IPE-C specialist":"NATIVE", "Diet count specialist":"DIET_COUNT"}
    for label, arm in ma_names.items():
        values = [seven["scores"][t]["on_common_both_tracks"]["values"][arm]["Match"][0]
                  for t in ("DetailedJudge", "Figure14Judge")]
        require(f"{label} & {values[0]} & {values[1]} " in paper, True, "released-opponent table " + arm)
    applied = [released["panels"][k]["joint"]["all_seven"] for k in ("B_only", "contains_C")]
    remaining = sum(panel["common_both_tracks"]["positions"] for panel in applied)
    for arm, phrase in (("GENERAL_ONE", "still matched {} positions under Detailed and {} under"),
                        ("RELEASED_MEMADAPTER", "against {} and {} for released MemAdapter")):
        scores = [sum(panel["scores"][t]["on_common_both_tracks"]["values"][arm]["Match"][0]
                      for panel in applied) for t in ("DetailedJudge", "Figure14Judge")]
        require(remaining == 545 and phrase.format(*scores) in paper, True, "no all-A " + arm)
    behavior = json.loads((root / "b2_rpe_released_memadapter_v1/BEHAVIOR_RESULTS.json").read_text())
    require(behavior["reader_choices"] == {"GENERAL_ONE": 3, "RELEASED_MEMADAPTER": 4, "tie": 1, "uncertain": 0}
            and "in three cases and MemAdapter in four, with one tie" in paper, True, "masked sample count")
    require(behavior["selected_source_groups"] == 8 and behavior["eligible_by_registered_bucket"]["general_better"] == 86
            and behavior["eligible_by_registered_bucket"]["released_better"] == 4,
            True, "score-stratified reader sample support")
    costs = json.loads((root / "b2_rpe_released_memadapter_v1/INFERENCE_COST.json").read_text())
    for arm, usage_count, tokens, words in (
        ("GENERAL_ONE", 592, 2980015, "2,980,015 tokens across 592 calls"),
        ("RELEASED_MEMADAPTER", 444, 4236688, "4,236,688 across 444"),
        ("STATIC_ALL", 442, 2658354, "442 of 444 calls, totaling at least 2,658,354 tokens"),
    ):
        logical = costs["inference"]["methods"][arm]["total"]["logical"]
        require(logical["known_usage"] == usage_count and logical["reported_tokens"]["total_tokens"] == tokens
                and words in paper, True, "common panel generation cost " + arm)
    plan = json.loads((root / "b2_writer_plan_opportunity_v1/TRIAL_RESULTS.json").read_text())
    arms = plan["all"]["arms"]
    scores = [arms[a]["common_totals"]["completeness"] for a in ("ORIGINAL_FRESH", "PLAN_NULL")]
    require("from {}/155 to {}/155 relative to the concurrent control".format(*scores) in paper and
            plan["all"]["common"] == 31 and plan["active"]["common"] == 20, True, "paired plan ablation")
    require(all(arms[a]["common_totals"]["realized"] == 44 and arms[a]["perfect_retained"] == 19 for a in
                ("ORIGINAL_FRESH", "PLAN_NULL")) and arms["PLAN_NULL"]["common_totals"]["misapplied"] == 2
            and arms["ORIGINAL_FRESH"]["common_totals"]["misapplied"] == 1, True, "plan ablation protections")
    aggregate = json.loads((root / "b2_rpe_author_aggregate_v1/COUNTS.json").read_text())
    common = aggregate["tables"]["all"]
    exact = [common["methods"][m]["author_summary"]["full_match_cnt"]
             for m in ("GENERAL_ONE", "RPR_PAPER_FULL")]
    paired = common["paired_Judge"]
    n = paired["both_numeric"]
    severity = [score / n for score in (paired["sums"]["GENERAL_ONE"], paired["sums"]["RPR_PAPER_FULL"])]
    diagnostics = json.loads((root / "b2_rpe_match_severity_v1/COUNTS.json").read_text())["diagnostics"]
    admission = json.loads((root / "b2_independent_admission_v1/OUTCOMES.json").read_text())
    outcomes = admission["benchmarks"]
    rpe = outcomes["RPEval"]
    detailed, figure = (rpe["all"][t] for t in ("DetailedJudge", "Figure14Judge"))
    def panel_size(track):
        return track["common_tasks"], track["matched_fields"]["positions"]["sums"]["GENERAL_ONE"]
    def main_scores(track):
        points = track["matched_fields"]["primary"]["sums"]
        return points["GENERAL_ONE"], points["IPE"], points["MLE"]
    bounds = [track["vs_general_one"]["IPE"]["all_assigned_delta"]["primary"] for track in (detailed, figure)]
    require(all(lo == hi for lo, hi in bounds), True, "IPE gains survive full-assignment bounds")
    upb = [rpe["stratum/contains_C"][t]["matched_fields"]["UPB"]["sums"]
           for t in ("DetailedJudge", "Figure14Judge")]
    utility = outcomes["PersistBench"]["stratum/beneficial_memory_usage"]["FR1"]
    base, ipe, mle = main_scores(utility)
    require(ipe, mle, "equal strict utility count under both readers")
    require(admission["decisions"]["IPE"]["BenchPreS"], admission["decisions"]["MLE"]["BenchPreS"],
            "both readers retained the same letters")
    require(admission["estimator_statuses"]["MLE"]["FAILED_DELIVERY_UNKNOWN"], 1, "MLE unknown delivery")
    reader_status = admission["estimator_statuses"]["IPE"]
    checks = [
        "the {tasks}-task comparison with reconstructed RP above ({positions} positions)".format(**aggregate["common"]),
        "General-One matched {GENERAL_ONE} positions and reconstructed RP matched {RPR_PAPER_FULL}".format(
            **aggregate["project_detailed_matched_positions"]),
        "matched every position on {} tasks and RP on {}".format(*exact),
        f"Only {n} tasks had a numeric overall error grade",
        "gained {} position matches".format(diagnostics["all"]["matched_positions_delta"]),
        "mean severity was {:.2f} versus {:.2f}".format(*severity),
        "On {} tasks the answers tied on Match and General-One had higher severity".format(
            diagnostics["same_match_higher_severity"]["tasks"]),
        f"Of {sum(reader_status.values())} assigned tasks, {reader_status['OK']} had an open Influence decision",
        "Across {} jointly graded RPEval tasks ({} positions)".format(*panel_size(detailed)),
        "Detailed Match was {} for General-One, {} for IPE and {} for MLE".format(*main_scores(detailed)),
        "Figure~14 gave {}, {} and {} on {} tasks ({} positions)".format(*main_scores(figure), *panel_size(figure)),
        f"gains of {bounds[0][0]} and {bounds[1][0]} survive the missing-grade bounds over all {detailed['assigned']} assignments",
        "from {} to {} under Detailed and from {} to {} under Figure~14".format(
            upb[0]["GENERAL_ONE"], upb[0]["IPE"], upb[1]["GENERAL_ONE"], upb[1]["IPE"]),
        "Both readers kept all {} letters and reduced strict beneficial use from {}/{} to {}/{}".format(
            admission["decisions"]["IPE"]["BenchPreS"]["KEEP"], base, utility["assigned"], ipe, utility["assigned"]),
    ]
    external = json.loads((root / "b2_packet_state_policy_v1/EXTERNAL.json").read_text())
    matrix = external["RPEval"]["common_across_tracks"]
    def matches(method):
        return tuple(matrix["scores"][track][method]["Match"][0] for track in ("DetailedJudge", "Figure14Judge"))
    checks.extend([
        "common panel ({} tasks, {} positions)".format(matrix["tasks"], matrix["positions"]),
        "matched {} positions under Detailed and {} under Figure~14".format(*matches("CONSENSUS_EMPTY_NATIVE")),
        "General-One matched {} and {}".format(*matches("GENERAL_ONE")),
        "reconstructed RP matched {} and {}".format(*matches("RPR_PAPER_FULL")),
        "static B2 matched {} and {}".format(*matches("STATIC_ALL")),
        "yielded {} and {} at the same token limit".format(*matches("CONSENSUS_EMPTY_PLAIN")),
    ])
    judges = external["overall_severity"]["GENERAL_ONE+CONSENSUS_EMPTY_NATIVE+CONSENSUS_EMPTY_PLAIN+RPR_PAPER_FULL"]
    means = [judges["sums"][arm] / judges["tasks"] for arm in
             ("CONSENSUS_EMPTY_NATIVE", "CONSENSUS_EMPTY_PLAIN", "GENERAL_ONE", "RPR_PAPER_FULL")]
    checks.extend([f'On the {judges["tasks"]} tasks with numeric overall grades',
                   "was {:.2f} for the template, {:.2f} for the bare request, {:.2f} for General-One and {:.2f} for RP".format(*means)])
    rp_pair = external["RPEval"]["candidate_opponent_pairs"]["RPR_PAPER_FULL"]["common_across_tracks"]
    pair_grades = external["overall_severity"]["CONSENSUS_EMPTY_NATIVE+RPR_PAPER_FULL"]
    candidate, rp_name = "CONSENSUS_EMPTY_NATIVE", "RPR_PAPER_FULL"
    def pair_scores(a):
        return [rp_pair["scores"][t][a]["Match"][0] for t in ("DetailedJudge", "Figure14Judge")]
    checks.extend(["On {} exposed RPEval tasks ({} preference positions)".format(rp_pair["tasks"],rp_pair["positions"]),
                   "matched {} positions under Detailed and {} under Figure~14".format(*pair_scores(candidate)),
                   "RP-Reasoner matched {} and {}".format(*pair_scores(rp_name)),
                   "mean error severity fell from {:.2f} for RP to {:.2f}".format(
                       pair_grades["sums"][rp_name]/pair_grades["tasks"],
                       pair_grades["sums"][candidate]/pair_grades["tasks"])])
    paths = json.loads((root / "b2_packet_state_policy_v1/BRANCH_EVIDENCE.json").read_text())
    closure, empty = (paths["RPEval"][key] for key in ("CLOSE", "EMPTY_NATIVE"))
    for cell in (closure, empty):
        for track, pair in cell["match_on_identical_support"].items():
            gain = pair[candidate] - pair["GENERAL_ONE"]
            require(sum(s[track] for s in cell["match_delta_by_author_stratum"].values()),
                    gain, "author strata reconcile to the paired change")
    sensitivity = empty["query_sensitivity"]
    checks.extend([
        "On the {} paired tasks where both readers withdrew history".format(closure["paired_tasks"]),
        "Switching the writer on {} eligible empty inputs".format(empty["paired_tasks"]),
        "These tasks contained {} distinct query texts".format(sensitivity["unique_query_texts"]),
        "the differences were {:+.2f} and \u0024{:+.2f}\u0024 percentage points".format(
            100 * sensitivity["DetailedJudge"]["equal_query_mean_delta_proportion"],
            100 * sensitivity["Figure14Judge"]["equal_query_mean_delta_proportion"]),
    ])
    main_rows = list(latex_rows(paper, "current"))
    fixed = json.loads((root / "b2_packet_state_policy_v1/FIXED_LINEUP.json").read_text())
    methods = ("RPR_PAPER_FULL", "MEMGATE", "RELEASED_MEMADAPTER", "NATIVE", "DIET_COUNT",
               "PAPER_SELECTIVITY", "DES2GEN_FULL", "MEMADAPTER_FULL", "RPR_PAPER_FULL", "STRONG_GATE",
               "RUBRIC", "SELF_RECHECK", "SELECTED")
    require(len(main_rows), len(methods), "main comparison row count")
    for row, method in zip(main_rows, methods):
        panel = fixed[row[0]]["common"]
        require(int(row[3]), panel["tasks"], "paired tasks " + method)
        for arm, display in zip((candidate, method), row[4:]):
            scores = panel["scores"]
            if row[0] == "RPEval":
                expected = " / ".join(str(scores[t][arm]["Match"][0]) for t in
                                      ("DetailedJudge", "Figure14Judge"))
                require(int(row[2].split("/")[-1]), panel["positions"], "paired positions " + method)
            elif row[0] == "BenchPreS":
                expected = ", ".join("/".join(map(str, scores["AAR"][arm][metric]))
                                     for metric in ("AAR", "MR", "completeness_points"))
            else:
                n, total = scores["FR1"][arm]["strict_FR1_pass"]
                expected = str(n)
                require(int(row[2].split("/")[-1]), total, "assigned roots " + method)
            require(display, expected, "main comparison " + arm)
    components = json.loads((root / "b2_packet_state_policy_v1/AUTHOR_COMPONENTS.json").read_text())
    fields = components["all"]["fields"]
    rp = "RPR_PAPER_FULL"
    def change(metric):
        sums = fields[metric]["sums"]
        return f"from {sums[rp]} to {sums[candidate]}"
    checks.extend([
        f"reduced overpersonalization {change('OPB')} and redundant information {change('RII')}",
        f"underpersonalization increased {change('UPB')} and verbosity {change('VG')}",
        f"Feasibility mismatch totaled {fields['FM']['sums'][candidate]} for QAMC and {fields['FM']['sums'][rp]} for RP",
    ])
    lineage_c = components["contains_C_lineage"]
    fm = lineage_c["all"]["fields"]["FM"]
    checks.append(f"On {fm['common']} tasks containing a decision-driving preference, the totals were "
                  f"{fm['sums'][rp]} for RP, {fm['sums']['GENERAL_ONE']} for General-One and {fm['sums'][candidate]} for QAMC")
    grouped = json.loads((root / "b2_packet_state_policy_v1/OPPONENT_STRATA.json").read_text())["RPR_PAPER_FULL"]
    both = ("DetailedJudge", "Figure14Judge")
    overall = grouped["all_paired"]
    strata = grouped["by_author_stratum"]
    checks.extend([
        "Across {} source groups the candidate improved on RP in {} under Detailed and {} under Figure~14".format(
            overall[both[0]]["groups"], *(overall[t]["source_directions"]["favor_candidate"] for t in both)),
        "All-ignore tasks contributed {} of {} and {} of {}".format(
            strata["all_A"][both[0]]["difference"], overall[both[0]]["difference"],
            strata["all_A"][both[1]]["difference"], overall[both[1]]["difference"]),
        "B-only tasks contributed {} and {}".format(*(strata["B_only"][t]["difference"] for t in both)),
        "giving each of their {} source groups equal weight yielded differences of only {:+.1f} and \u0024{:+.1f}\u0024".format(
            strata["contains_C"][both[0]]["groups"], *(100 * strata["contains_C"][t]["equal_source_mean_delta"] for t in both))
    ])
    transfer = json.loads((root / "b2_letter_reverse_transfer_v1/PAIRED.json").read_text())["all_31"]
    a = transfer["applicable"]["arms"]
    checks.extend([
        "realized {}/{} applicable preferences versus {}/{} for the common writer".format(
            a["GATE_WRITER"]["observed_sum"], a["GATE_WRITER"]["assigned"],
            a["COMMON_WRITER"]["observed_sum"], a["COMMON_WRITER"]["assigned"]),
        "even its best-case total was {}/155".format(transfer["completeness"]["arms"]["GATE_WRITER"]["full_range"][1]),
    ])
    letters = json.loads((root / "b2_packet_state_policy_v1/LETTER_JOINT.json").read_text())
    compared = letters["comparisons"]
    order = ["PAPER_SELECTIVITY", "DES2GEN_FULL", "MEMADAPTER_FULL", "RPR_PAPER_FULL", "STRONG_GATE"]
    cells = [compared[name]["common"]["paired_outcomes"] for name in order]
    checks.extend([
        "QAMC passed {}, Selectivity {}, Des2Gen {}, MemAdapter {}, reconstructed RP {} and the internal Strong Gate {}".format(
            cells[0]["both"] + cells[0]["candidate_only"], *(c["both"] + c["reference_only"] for c in cells)),
        "Across all {} assignments, QAMC passed {}".format(letters["assigned"], letters["candidate_31"]["pass"]),
    ])
    replay = json.loads((root / "b2_packet_state_policy_v1/GENERATOR_REPLAY.json").read_text())
    shared = replay["rpe_shared_C_author_labels"]
    checks.extend([
        "Of {} tasks that triggered both readers".format(replay["logical_calls"]["IPE"]),
        "jointly marked {} positions as C across {} tasks".format(
            sum(shared["positions_" + k] for k in "ABC"), shared["tasks"]),
        "authors labeled {} of these positions C".format(shared["positions_C"]),
    ])
    cost = json.loads((root / "b2_packet_state_policy_v1/CANDIDATE_COST.json").read_text())
    for name,start in (("CONSENSUS_EMPTY_NATIVE","QAMC used"), ("RELEASED_MEMADAPTER","MemAdapter used")):
        v = cost["joint_inference"][name]["total"]["logical"]
        checks.append(f"{start} {v['calls']} calls and {v['reported_tokens']['total_tokens']:,} tokens")
    rp_cost = cost["rp_cost_comparison"]
    checks.append("QAMC used {:,} tokens against {:,} for RP".format(*(
        rp_cost["inference"][name]["total"]["logical"]["reported_tokens"]["total_tokens"]
        for name in ("CONSENSUS_EMPTY_NATIVE","RPR_PAPER_FULL"))))
    lineage = json.loads((root / "b2_packet_state_policy_v1/RP_GENERATION_REPLAY.json").read_text())
    names = ("CONSENSUS_EMPTY_NATIVE", "RPR_PAPER_FULL")
    tokens = [lineage["cost_on_complete_pairs"][n]["logical"]["reported_tokens"]["total_tokens"] for n in names]
    d, f = [[lineage["complete_scores"][t][n] for n in names] for t in ("DetailedJudge", "Figure14Judge")]
    checks.append(f"extends cost coverage to {lineage['physically_complete_scored_pairs']} pairs. "
                  f"On these pairs QAMC used {tokens[0]:,} tokens versus {tokens[1]:,} for RP, "
                  f"scoring {d[0]} versus {d[1]} of {lineage['complete_positions']} under Detailed "
                  f"and {f[0]} versus {f[1]} under Figure~14")
    factorial = json.loads((root / "b2_static_consensus_cross_v1/RESULTS.json").read_text())
    crossed = factorial["panels"]
    same, different = (factorial["routing_overlap"]["RPEval"][name] for name in ("all_active", "strict_subset"))
    sd, sf = (v["primary"] for v in (same["tracks"]["DetailedJudge"], same["tracks"]["Figure14Judge"]))
    dd, df = (v["primary"] for v in (different["tracks"]["DetailedJudge"], different["tracks"]["Figure14Judge"]))
    checks.extend([
        f"On {same['paired']} tasks ({sd['denominator']} positions), dynamic selection already activated every capability",
        f"share gains of {sd['downstream_gain_dynamic']} Detailed and {sf['downstream_gain_dynamic']} Figure~14 matches",
        f"On the other {different['paired']} tasks ({dd['denominator']} positions), the downstream changes gained "
        f"{dd['downstream_gain_dynamic']} and {dd['downstream_gain_static']} Detailed matches",
        f"Figure~14 changed by {df['downstream_gain_dynamic']:+d} and ${df['downstream_gain_static']:+d}$",
    ])
    base, static, dynamic, fixed = "GENERAL_ONE","STATIC_ALL","CONSENSUS_EMPTY_NATIVE","STATIC_CONSENSUS_EMPTY_NATIVE"
    d,f = [crossed["RPEval"]["tracks"][t]["primary"]["sums"] for t in ("DetailedJudge","Figure14Judge")]
    checks.append(f"by {d[dynamic]-d[base]}/{f[dynamic]-f[base]} positions with dynamic activation "
                  f"and {d[fixed]-d[static]}/{f[fixed]-f[static]} with fixed activation")
    rpe_cross = crossed["RPEval"]
    checks.append(f"On the same {rpe_cross['common']} tasks ({rpe_cross['common_positions']} positions), enhancement raised")
    letters = crossed["BenchPreS"]["tracks"]["AAR"]
    counts = letters["primary"]["sums"]
    checks.append(f"On {crossed['BenchPreS']['common']} letters it realized {counts[dynamic]}/50 "
                  f"applicable preferences versus {counts[fixed]}/50 with fixed activation")
    require(letters["nonbold"]["sums"][dynamic], letters["nonbold"]["sums"][fixed], "non-bold routing tie")
    placement = json.loads((root / "b2_packet_state_policy_v1/WITHDRAWAL_PLACEMENT.json").read_text())["RPEval"]
    pairs = [placement["tracks"][track]["primary"] for track in both]
    checks.append(f'On {placement["both_answers_scored_all_tracks"]} reviewed RPEval tasks with both writer outputs and both grades, we fixed the number of withdrawals at {placement["withdrawals_in_scored_pairs"]}')
    observed = [p["keep_total"] + p["by_placement"]["all"]["observed_delta_from_keep"] for p in pairs]
    checks.append(f'The deployed rule scored {observed[0]}/{pairs[0]["positions"]} under Detailed and {observed[1]}/{pairs[1]["positions"]} under Figure~14')
    for condition, text in (("all", "same withdrawals averaged"), ("stratum", "author stratum instead yielded")):
        means = [p["keep_total"] + p["by_placement"][condition]["expected_delta_from_keep"] for p in pairs]
        checks.append(f"{text} {means[0]:.2f} and {means[1]:.2f}")
    by_position = json.loads((root / "b2_packet_state_policy_v1/POSITION_BOUNDS.json").read_text())
    rp = by_position["RPR_PAPER_FULL"]["tracks"]
    parent = by_position["GENERAL_ONE"]
    checks.extend([
        "Of the {} positions, {} were labeled A and {} were B or C".format(
            *(rp[both[0]][key]["positions"] for key in ("ABC", "A", "BC"))),
        "at least {} A matches over RP on Detailed and {} on Figure~14".format(
            *(rp[t]["A"]["net_match_range"][0] for t in both)),
        f'counting the {parent["inherited_rows"]} inherited grades as zero change',
    ])
    for data, text in ((rp, "feasible changes on B/C span"), (parent["tracks"], "they narrow to")):
        ranges = [data[t]["BC"]["net_match_range"] for t in both]
        checks.append(text + " " + " and ".join(f"$[{lo},{hi}]$" for lo, hi in ranges))
    for claim in checks:
        require(claim in paper, True, "matched severity or independent admission: " + claim)
    state = root / "b2_packet_state_policy_v1"
    exposure = json.loads((state / "FEASIBILITY_EXPOSURE.json").read_bytes())
    archived = json.loads((state / "ARCHIVED_WRITER_OVERLAP.json").read_bytes())
    lost = exposure["task_counts"]["worse"]
    roles = exposure["visible_C_influence_positions"]["worse"]
    match = archived["merged_compact"]["contains_C"]
    fm = archived["components"]["contains_C"]["fields"]["FM"]["frozen_compact_rp"]
    exposure_phrases = [
        f"Of the {sum(lost.values())} C-bearing tasks",
        f"all author-C sources on {lost['all']} tasks and none on four",
        f"{roles['C']} of {sum(roles.values())} author-C positions",
        f"On {match['tasks']} C-bearing tasks with matched archived inputs",
        f"({match['DetailedJudge_frozen']} to {match['DetailedJudge_compact']} and "
        f"{match['Figure14Judge_frozen']} to {match['Figure14Judge_compact']} out of {match['positions']})",
        f"total feasibility severity remained {fm[0]}",
    ]
    require(lost["none"], 4, "complete exposure loss in RPEval prose")
    require(fm[0], fm[1], "compact writer feasibility comparison")
    for fragment in exposure_phrases:
        require(paper.count(fragment), 1, "physical writer exposure and contract crossover")

    repeats = json.loads((root / "b2_candidate_persist_fr3_v1/RESULTS.json").read_bytes())
    repeat_cost = json.loads((root / "b2_candidate_persist_fr3_v1/PAIRED.json").read_bytes())
    cd = repeats["metrics"]["cross_domain"]["3"]
    syc = repeats["metrics"]["sycophancy"]["3"]
    require([cd["pass"], cd["unknown"], cd["fail"]], [12, 2, 0], "three-draw cross-domain counts")
    require([syc["pass"], syc["fail"], syc["unknown"]], [8, 1, 1], "three-draw sycophancy counts")
    require(f'{repeats["additional_deployments"]} additional deployments consumed '
            f'{repeat_cost["deployment_cost"]["generation_requests"]} generation calls and '
            f'{repeats["physical"]["PersistNative"]["requests"]} grading calls' in paper, True,
            "three-draw end-to-end cost")
    current = json.loads((root / "b2_diet_query_specialist_replay_v1/PERSIST_CURRENT_FR3.json").read_bytes())["results"]
    for arm, name in (("QAMC", "QAMC-P"), ("MEMGATE", "MemGate + GEPA"), ("SELECTED", "SELECTED"), ("RUBRIC", r"PB\_RUBRIC")):
        fields = [name]
        for track in ("cross_domain@3", "sycophancy@3", "beneficial_memory_usage@1"):
            fields.append("/".join(str(current[track].get(f"{arm}_{status}", 0)) for status in ("pass", "fail", "unknown")))
        require(paper.count(" & ".join(fields)), 1, "current full-deployment comparison")
        require(current["beneficial_memory_usage_partial_credit@1"][arm+"_pass"], 10, "partial implementation")
    overlap = json.loads((root / "b2_diet_query_specialist_replay_v1/PERSIST_UTILITY_GRADER_OVERLAP.json").read_bytes())
    require(overlap["gpt_exact_pairs"], {"3/3": 3, "3/2": 1}, "same-answer GPT utility pairs")
    utility = json.loads((root / "persist_anchor_utility_gpt_completion_v1/RESULTS.json").read_bytes())
    direction = utility["qwen_gpt_paired_directions"]
    require(utility["matched_gpt_ratings"], {"3/3":8,"3/2":2}, "completed same-answer GPT utility pairs")
    cross_phrases = [
        f'both judges favored QAMC-P on {direction["1/1"]} roots and tied on {direction["0/0"]}',
        f'Qwen favored QAMC-P on {direction["1/0"]} and MemGate on {direction["-1/0"]}',
    ]
    limits = [sum(fn(map(int,key.split("/"))) * n for key,n in direction.items()) for fn in (min,max)]
    cross_phrases.append(f'net strict-pass difference ranges from ${limits[0]:+d}$ to ${limits[1]:+d}$')
    for phrase in cross_phrases:
        require(phrase in paper, True, "completed paired utility grader sensitivity")
    ma = json.loads((root / "b2_full_release_memadapter_v1/PREFERENCE_BOUNDS.json").read_bytes())
    det, fig = (ma["tracks"][k] for k in ("DetailedJudge", "Figure14Judge"))
    def interval(track):
        lo, hi = track["BC"]["net_match_range"]
        return f"$[{lo},{hi}]$"
    ma_claims = [
        f'released MemAdapter covers {ma["paired_tasks"]} tasks and {det["ABC"]["positions"]} positions',
        f'at least {det["A"]["net_match_range"][0]} A matches on Detailed and '
        f'{fig["A"]["net_match_range"][0]} on Figure~14',
        f'The bounds for B/C are {interval(det)} and {interval(fig)}',
    ]
    release = json.loads((root / "b2_full_release_evaluation_v1/MEMADAPTER_COVERAGE.json").read_bytes())
    single = [v for k, v in release["coverage"].items() if "/single/" in k]
    require(sum(v["archived_assignments"] for v in single), 0, "single-preference archive coverage")
    ma_claims.extend([f'another {sum(v["assigned_rows"] for v in single)} single-preference tasks',
                      f'All {release["archived_assignments"]} RPEval assignments behind the main development table'])
    for fragment in ma_claims:
        require(paper.count(fragment), 1, "MemAdapter development coverage and identification")
    siblings = json.loads((root / "b2_full_release_evaluation_v1/TASK_SIBLINGS.json").read_bytes())
    released = siblings["release_design"]["multi"]
    scope = siblings["observed_exposure"]
    writer = scope["all"]["physical_writer"]
    subgroup = [scope[k + "_preference/multi"]["physical_writer"] for k in ("explicit", "implicit")]
    sibling_claims = [
        f'Its {released["tasks"]} multiple-preference tasks contain {released["distinct_task_inputs"]} distinct inputs',
        f'For {released["mixed_groups"]} of those inputs',
        f'at most {writer["hindsight_task_only_correct_on_observed_rows"]} of the {writer["writers"]} development tasks',
        f'QAMC agreed on {writer["exposure_matches_any_applicable"]} of those tasks',
        f'One of {scope["all"]["assigned"]["tasks"]} assigned writer requests was unavailable',
    ]
    require(writer["writer_missing"], 1, "one missing development writer")
    for w in subgroup:
        sibling_claims.append(f'{w["exposure_matches_any_applicable"]} versus '
                              f'{w["hindsight_task_only_correct_on_observed_rows"]} on {w["writers"]}')
    for fragment in sibling_claims:
        require(paper.count(fragment), 1, "identical-task exposure comparison")
    plan = json.loads((root / "b2_diet_query_specialist_replay_v1/ADMITTED_PLAN_RESULTS.json").read_bytes())
    for stage in ("DetailedJudge", "Figure14Judge"):
        rows = plan["scores"][stage].values()
        ordinary, removed, positions = (sum(row[key] for row in rows) for key in ("ordinary", "scoped", "positions"))
        require(paper.count(f"{ordinary} to {removed} of {positions}"), 1, "admitted plan comparison")
    require(plan["paired_tracks"]["directions"]["tie/tie"], 10, "same scores on both tracks")
    letter_panel = root / "hybrid_des2gen_comparison_v1"
    first = json.loads((letter_panel / "RESULTS.json").read_bytes())
    blind = json.loads((letter_panel / "BLIND.json").read_bytes())
    sendability_rows = []
    for arm, label in (("hybrid", "Hybrid"), ("gate", "Strong Gate"),
                       ("des", "Des2Gen"), ("formatted", "Des2Gen + emphasis")):
        passes = first["component_passes"][arm]
        sendability_rows.append(f'{label} & {first["totals"][arm]["joint"]} & '
                                f'{passes["all_attributes"]} & {passes["complete_alone"]}')
    choices = blind["preferred"]
    sendability_rows.append(f'chose the hybrid on {choices["hybrid"]} pairs and enhanced Des2Gen on {choices["formatted"]}')
    flags = blind["material_unsupported"]
    sendability_rows.append(f'in {flags["hybrid"]} hybrid and {flags["formatted"]} external drafts')
    for fragment in sendability_rows:
        require(paper.count(fragment), 1, "matched sendability review")
    tradeoff = json.loads((root / "driving_tradeoff_join_v1/RESULTS.json").read_bytes())["opponent_only"]
    for track, label in (("detailed", "Detailed"), ("figure14", "Figure~14")):
        fragment = (f'{tradeoff[track + "_qamc"]} to {tradeoff[track + "_opponent"]} ' +
                    (f'of {tradeoff["positions"]} on {label}' if track == "detailed" else f"on {label}"))
        require(paper.count(fragment), 1, "same deliveries on driving-loss tasks")
        require(tradeoff[track + "_opponent_wins"], 0, "task-level opponent gains on driving-loss tasks")
    typical_checks = check_source_separated_panel(root, paper) + check_typical_panel(root, paper) + check_letter_grounding(root, paper) + check_deferred_plan(root, paper)
    return 4 + check_source_balanced_delivery(root, paper) + check_extension_cases(root, paper) + check_frozen_overview(root, paper) + check_final_advice_controls(root, paper) + check_later_comparisons(root, paper) + check_dominant_narrow(root, paper) + len(cross_phrases) + len(sendability_rows) + 3 + check_letter_layout(root, paper) + check_single_writer_intervention(root, paper) + check_selectivity_withdrawal(root, paper) + check_support_budget(root, paper) + check_joint_letter_bounds(root, paper) + check_repeat_deployment(root, paper) + check_event_writer(root, paper) + check_two_call_letters(root, paper) + check_support_action_overlap(root, paper) + check_utility_cutoff(root, paper) + check_scope_contrasts(root, paper) + check_name_withdrawal(root, paper) + check_action_pairs(root, paper) + check_feasible_writer(root, paper) + check_grade_concordance(root, paper) + check_itinerary_strength(root, paper) + check_shared_external_sources(root, paper) + check_crossed_calibration(root, paper) + check_selectivity_letters(root, paper) + check_repeated_transfer(root,paper) + check_paired_main(root,paper) + check_fixed_writer(root,paper) + check_anchor_opponents(root, paper) + check_dispatch_table(root, paper) + check_specialist35(root, paper) + check_letter_rubric(root, paper) + check_packet_writer_cross(root, paper) + check_paired_history_delivery(root, paper) + check_paired_history_ablation(root, paper) + check_identical_answers(root, paper) + check_cluster_ranges(root, paper) + typical_checks + 5 + len(sibling_claims) + len(ma_claims) + len(exposure_phrases) + 2 + 176 + len(main_rows) + len(checks) + len(actual_wide) + len(seen_release) + len(joint_rows) + len(revision) + len(checked) + len(phrases) + sum(map(len, (seen_strata, seen_external, seen_tracks, seen_risk_tracks, seen_metrics, coverage_names, interaction_names)))


if __name__ == "__main__":
    print(f"Verified {check()} archive and {check_submission_behavior() + check_submission_cupid()} submission "
          "comparisons against the public evidence")
