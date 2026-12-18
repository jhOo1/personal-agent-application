"""Build the anonymous offline supplement for all three panels."""
import ast
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

HERE = Path(__file__).resolve().parent
EXP = HERE.parent
IMPL = EXP.parents[1]
sys.path.insert(0, str(EXP))
sys.path.insert(0, str(HERE))
import package_edits
import package_route
import package_grades
import package_briefs
import package_fresh
import package_regrade
import package_notes
import replay_light
import package_policy
import package_letters
import package_selection
from confirmation_results import require
from support_results import load
from intent_results import prepare, policy
import omission_probe
import need_gate
import need_budget
import need_regrade_results
import omission_results
import matched_calls
from qamc import decision_use, situational_use
import des2gen_export as export
import profile_report
import priority_results as priority


PAIRS_SHA = "c5d907ace0e1a666de72427852ae303f5c1b0de65ac1eb32a52217576cce0381"


def direct_rows():
    ledger, stats = load("selected_direct"), load("selected_direct_stats")
    require(export.digest(ledger) == stats["ledger"], "Changed direct-writing ledger")
    data = {}
    original, selected = priority.project(priority.complete.reconstruct(load("profile_completion")),
                                          load("priority"), "both")
    require(not set(selected).intersection(load("unified")["rows"]), "Overlapping interventions")
    release = [(r["label"], r["changed"], r["scores"]["one_record"]) for r in original if r["label"] in selected]
    balanced = [(r["label"], bool(r["groups"]["strict"]), r["scores"]["strict"])
                for r in load("intent")["rows"] if policy.should_read(r["action"],r["order"],1)]
    require({k for k, _, _ in release+balanced} == set(ledger["rows"]), "Incomplete sets")
    for name, panel in (("release", release), ("balanced", balanced)):
        group = sorted([[int(linked), prior["Macro"], ledger["rows"][k]["grade"]["Macro"]]
                        for k, linked, prior in panel])
        for key, linked in (("verified", 1), ("unverified", 0), ("selected", None)):
            ref = stats[name][key]
            part = [v for v in group if linked is None or v[0] == linked]
            require([sum(v[1] for v in part), sum(v[2] for v in part), len(part)] ==
                    [ref["current"]["Macro"], ref["direct"]["Macro"], ref["n"]], "Table 10 drift")
        data["RPEval" if name == "release" else "Balanced"] = group
    extra = profile_report.validate(load("profile_pairs"))
    data["Additional"] = sorted([[int("existing" in row["answers"]),
                                  *[row["scores"]["qwen"][profile_report.decision(row, arm)[0]]["Macro"]
                                    for arm in ("original", "direct_decisive")]]
                                 for row in extra if row["order"] == "BCA"])
    return data


def light_results():
    pairs=load("des2gen_pairs")["rows"]
    ledger=load("selected_direct")
    require(export.digest(ledger)==load("selected_direct_stats")["ledger"],"Different direct outputs")
    grades={v[0]:[ledger["rows"][v[0]]["grade"][f] for f in export.FIELDS]
            for v in pairs if v[0] in ledger["rows"]}
    data=replay_light.summary(pairs,grades)
    require(data["totals"]==[1701,474,623,289],"Wrong one-call totals")
    return data,grades


def replay_source(direct):
    # Copy only the standard-library verifier. Exclude all private export machinery.
    src = Path(export.__file__).read_text(encoding="utf-8")
    public = [node for node in ast.parse(src).body if (
        isinstance(node, (ast.Import, ast.ImportFrom)) and "argparse" not in ast.unparse(node)
        or isinstance(node, ast.Assign) and getattr(node.targets[0], "id", None) != "LOCK"
        or isinstance(node, ast.FunctionDef) and node.name in ("digest", "check", "validate", "calculate", "verify"))]
    lines = [ast.get_source_segment(src, node) for node in public]
    lines += [f"PAIRS_SHA = {PAIRS_SHA!r}", f"DIRECT_SHA = {export.digest(direct)!r}", """
root = Path(__file__).resolve().parent
result = verify(root / "des2gen_pairs.json", PAIRS_SHA)
profiles = json.loads((root / "direct.json").read_bytes())
check(digest(profiles) == DIRECT_SHA, "Changed direct results")
counts = {}
for panel, n in (("RPEval", 42), ("Balanced", 20), ("Additional", 37)):
    rows = profiles[panel]
    check(len(rows) == n and all(len(v) == 3 and all(type(x) is int and x in (0, 1)
          for x in v) for v in rows), "Invalid selected outcomes")
    counts[panel] = {}
    for group, linked in (("Linked", 1), ("No link", 0), ("All selected", None)):
        part = [v for v in rows if linked is None or v[0] == linked]
        counts[panel][group] = [sum(v[1] for v in part), sum(v[2] for v in part), len(part)]
print(json.dumps({"Verification comparison": result, "Table 10": counts}, indent=2))
"""]
    return "\n\n".join(lines)


def rows():
    cases = prepare(load("intent"), load("intent_meta"))
    calls = load("matched_calls")
    require(matched_calls.report(calls) == load("matched_calls_stats"), "Cost drift")
    flags = load("omission")
    fixes = load("omission_repair")
    require(omission_results.report(flags,fixes) == load("omission_stats"), "Changed outcomes")
    judges = load("intent_grading")["judges"]
    direct = load("role_instruction")["rows"]
    for case in sorted(cases, key=lambda x:x["question"]):
        label = case["label"]
        eligible = policy.should_read(case["action"],case["order"],1,"first")
        _,reads,writes = calls["calls"][label]
        scores = {k:v["Macro"] for k,v in case["scores"].items()}
        row = dict(question=case["question"], reference=case["role"], eligible=eligible,
                   order=case["order"] if eligible else None, reads=reads, writes=writes,
                   original=scores["v41"], reread=scores["first"], raw=scores["flat"],
                   plan=scores["plan"], probe=flags["rows"].get(label), repair=label in fixes["recovered"])
        if writes:
            row.update({arm:s["Macro"] for arm,s in direct[label]["scores"].items()})
        if case["groups"]["strict"]:
            row["judgments"] = {"Qwen":[scores["v41"],scores["strict"]]}
            for name, model in [("GLM","glm-5.3-flash"), ("DeepSeek","deepseek-flash")]:
                pair = judges[model][label]
                row["judgments"][name] = [pair["v41"]["Macro"],pair["strict"]["Macro"]]
        yield row


def screen():
    main,receipts,other=[load(n) for n in ("need_paired","need_receipts","need_deepseek")]
    first=need_budget.heldout(main)
    second=need_regrade_results.join(main,receipts,other)
    for a,b in zip(first,second,strict=True):
        require(a["key"]==b["key"],"Wrong paired advice")
        row=dict(order=a["order"],need=a["grade"],link=a.get("linked"))
        if "base" in a:
            for model,item in (("Qwen",a),("DeepSeek",b)):
                row[model]=[item[key]["Macro"] for key in ("base","rescue")]
        yield row


def prompts():
    tree = ast.parse((EXP/"role_instruction_run.py").read_text(encoding="utf-8"))
    direct, = [ast.literal_eval(n.value) for n in tree.body if isinstance(n,ast.Assign) and
               getattr(n.targets[0],"id",None) == "ACTIONS"]
    expansion = ast.parse((EXP/"profile_pairs.py").read_text(encoding="utf-8"))
    writer, = [ast.literal_eval(n.value) for n in expansion.body if isinstance(n,ast.Assign)
               and getattr(n.targets[0],"id",None) == "DIRECT"]
    legacy = IMPL/"reports/qamc_contextual_match_v2_20261112/source_exclusion_rescue_v1/exclusion_policy.py"
    text = legacy.read_text(encoding="utf-8")
    rule, = re.findall(r'^EXCLUSION = re.compile\(r"([^"]+)"\)',text,re.M)
    require(len(rule.split("|")) == 14, "Wrong exclusion rule")
    sections = {"Decision plan": decision_use.PLAN, "Evidence proposal":decision_use.LINK,
                "Writer":decision_use.WRITE, "Additional guidance for situation links":situational_use.GUIDANCE,
                "Single-call writer on additional profiles":writer,
                "Direct optional instruction":direct["optional"], "Direct decisive instruction":direct["decisive"],
                "Omission check":omission_probe.PROMPT,
                "Draft need check for the separate advice extension":need_gate.PROMPT,
                "Initial compiler exclusion expressions for multiple records":rule}
    return "\n\n".join("## "+title+"\n\n"+v.strip() for title,v in sections.items())+"\n"


README = """# Compiling memory for personalized assistants

Use Python 3.10 or later. All replays run offline with the standard library.

## A worked example of the policy

    python -I -B -S replay_route.py
    python -I -B -S replay_policy.py
    python -I -B -S replay_grades.py

README_Route.md covers the upstream dispatcher and its deterministic gates.
Policy.md explains the decisions, source types, permission table and the two
editor paths. PolicyMessages.json shows reader decisions and writer inputs.
README_Grades.md describes the grading prompts and parsing examples for all
three benchmarks. These examples use invented cases.

## Two destinations for the same opinion

    python -I -B -S replay_briefs.py
    python -I -B -S replay_sensitivity.py

The second command reports secondary checks on the same graded texts.
It grants BU credit for grades 2 and 3, breaks down agreement by destination,
and tabulates Joint passes for each writing profile in the four conditions
in letters.json (see README_Letters.md). No new generation is needed.

README_Briefs.md describes the paired statements and recommendations,
the outcome definitions and the exact paired tests in this new diagnostic.

## Table 7 and Figure 3c

    python -I -B -S replay_edits.py
    python -I -B -S replay_request.py

See README_Edits.md for the four matched policies and the three graders.
The second replay uses request_plans.json in the same task and draw order.
Null means no edit. Personal enables extra evidence if any decision is personal.
Broad also accepts fit or choice. Enabled counts refer to the 27 personal
and 133 judgment edits, including five identical personal inputs. Both rules
keep the same candidates and edit locations. The paired contrast subtracts
each rule from the full policy. Intervals cover the three-track mean change.

## Table 2, Figure 3b and the letter studies

    python -I -B -S replay_letters.py
    python -I -B -S letter_follow_replay.py
    python -I -B -S letter_position_replay.py

See README_Letters.md for delivery, filtering, three-round stability and brevity comparisons.

## Fixed-draft revision within one note

    python -I -B -S replay_notes.py
    python -I -B -S note_repeat.py

README_Revision.md describes the synthetic histories, paragraph assignments,
counterfactual updates, editor inputs, paired ratings and topic-level tests.

## Holding the direct writer fixed

    python -I -B -S replay_selection.py

For the separate synthetic panel with interleaved writes see README_Fresh.md.

    python -I -B -S replay_fresh.py

Each row in selection.json gives the question group, second choice
(1 decisive, 0 omission, null outside the comparison), initial pass and
one-call pass. We retain all 240 rows. The 20 decisive-second cases are
the same calls as in Table 10. A second batch completes the 88 remaining
optional-first cases under the same instruction. The control allocates
the same number of writes per question uniformly among eligible records.
We use the exact mean and resample whole questions 10,000 times.

## RPEval with two writers and two graders

    python -I -B -S two_writer_report.py
    python -I -B -S light_ablation.py
    python -I -B -S profile_length_report.py

The first command reconstructs the five systems in Tables 1 and 9. The model
named first handles all generative stages. For the fixed-writer comparison in
Figure 4, writer_only_scores.json preserves the same case order and the
earlier pair of DeepSeek columns with Qwen upstream.
Each anonymous row preserves question group, preference count and four grades
per method. It applies Holm correction to all 16 paired sign-flip tests.
The second command replays the branch switches in Table 4 for light execution.
The third compares role order, record length and uniform allocation on the
31 mixed-order questions. The remaining assignments contribute zero paired
change to the estimate on 1,129 profiles.

## Additional controlled comparisons

    python -I -B -S mail_transfer.py
    python -I -B -S dispatch_crossed.py
    python -I -B -S dispatch_mentions.py
    python -I -B -S neighbor_contrasts.py
    python -I -B -S replay_controls.py
    python -I -B -S replay_frozen.py
    python -I -B -S history_comparison.py

Table 5 compares three methods on four panels. The two paired rows use the
same 36 questions. The switch replay reconstructs all inputs and estimates
the change in QAMC success from restoring jointly supported records, including
the interaction, using question pairs as sampling units. The switch trace lists
the intended role and both predicted first roles of each additional record
(A = Ignore, B = Support, C = Dominate). switch_sources.json gives the
writer action and the source IDs delivered before restoration. In the
general route, these IDs refer to evidence excerpts. The replay joins
them to the shuffled histories and checks outcomes by source coverage.

The recipient experiment includes 72 new tasks, 144 addressees and four
contexts per addressee. See MAIL_TRANSFER.md for the exact comparisons.
mail_transfer.py reconstructs the stimuli and scores all 1,152 messages.

For the external factual edit comparison, replay_frozen.py verifies answer
counts, distractor choices, initial correctness strata, paired intervals
and Holm-adjusted exact tests for both editors. To also reconstruct the
question list, obtain answer.jsonl from the data path in BELIEF_EXTERNAL.md and
run python -I -B -S factual_questions.py /path/to/answer.jsonl from here.

The frozen check includes three sets of 24 synthetic requests and their
intended roles. The replay reconstructs every shuffled record list and checks
the digest before comparing whole answers with RP-Reasoner and with the
union of the empty and full direct outputs. Each paired editing row contains
a scenario, correct public answer, initial draft and the six choices in
the order specified by modes. The two calendars have opposite correct answers.
Each no-fact edit applies to both calendars. A question mark counts as a miss.
The new workshop requests used deepseek-flash, returned under the deployment
name deepseek-flash-ascend-smg-pd. The projection check matches both original
Qwen panels and tests whether either reader rule would add a record. Rows give
position, question, trace, original scores, then each alternative or null for reuse.
Trace entries give intended role, two rankings and visibility before and after
projection. Scores are in Qwen and GLM order.

history_endpoints.json and history_endpoints_glm.json contain the Qwen and GLM
scores of the same Qwen direct controls. The corresponding DeepSeek files are
history_endpoints_ds.json and history_endpoints_ds_glm.json. Both pairs
follow the question order of two_writer_scores.json, with the prompt and
field order. The uses vector counts applicable records in the reference
after scoring. history_comparison.py reports exact counts (none, full,
QAMC) and QAMC minus each direct writer in points with question bootstrap
intervals. The union credits a case if either direct answer passed. Gains and
losses are paired against that outcome, including the mixed subgroup.
shared_ablation.json uses zero-based row numbers, question clusters, preference
counts, scores with and without the group check, and the resulting route.
Only the 95 affected cases appear. The other 505 receive zero paired change.

The script regenerates choice problems, verifies their unique solutions and
reproduces the four density strata. It checks the paired advice budget,
Figure 4 contrasts, the two round-one correspondence graders and Cohen's
kappa. It calculates mean model calls and tokens from aggregate receipt
counts. The PersistBench cost subset contains 301 tasks and 859 responses
per method. Evaluation calls are excluded throughout. Grading outcomes and
generation counts are inputs to this offline replay. No human judgments
are included.

## Verification comparison and Table 10 direct writing

    python -I -B replay_tables.py
    python -I -B replay_light.py

The second command substitutes the 42 selected single-preference grades
from light_grades.json in Micro, Macro, severity and UPB order. The other
558 responses stay fixed. Its delta compares light execution to Des2Gen.

    python -I -B -S replay_regrade.py

For the analysis accompanying Table 8, regrade.json lists all 600 question-group identifiers and
94 changed rows per grader. Each row gives group and pairs of exact
accuracy and UPB for Original, verification and light execution in that
order. Eight cases with no link share the original answer with verification.
The 52 general cases share the verified and light answer. All unchanged
responses contribute zero differences. No absolute accuracy is imputed.

The script verifies both input files against embedded SHA-256 digests of canonical JSON before reporting results. Each row in des2gen_pairs.json contains a public split and release index, anonymous question number, preference count, then four outcomes each for Des2Gen and QAMC. The outcomes are correct preference count, whole-answer success, severity (Judge) and under-personalization (UPB). The candidate field denotes QAMC.

Micro pools 1,906 preferences. Macro averages 600 whole-answer outcomes. Both are percentages. Lower severity and UPB are better on the 0 to 5 scale. Paired differences subtract Des2Gen from QAMC, in percentage points for accuracy and scale units otherwise. Intervals are the 2.5th and 97.5th percentiles of 10,000 draws of 185 questions with replacement, keeping profiles together. Better and worse count presentations. The two arm totals in each paired metric are sums before division by the denominator.

Each row of direct.json contains three binary fields for link availability, QAMC success and direct-writing success under Qwen grading. Rows are sorted within panels and have no cross-file identifiers. Each printed triple gives QAMC correct, direct correct and selected count. The ranking is shared by both arms. Without a link QAMC keeps the draft. The Additional row uses the selected subset of 1,129 profiles.

## Single-record rewrites and the associated allocation comparison

    python -I replay_advice.py

Figure 3a uses the one-call comparison. The 40 questions each have six profiles, two for each reference role. A row is a request with one preference. Each binary outcome scores the generated reply on the preference. The same reply has the same score across policies. Reference roles are used in evaluation only.

## Reading the panel

The initial advice policy uses the role order from the intent prior of RP-Reasoner (Feng et al., 2026, arXiv 2601.16621). A denotes Ignore, B Support and C Dominate. Eligibility requires a withheld single record with B ranked first. All eligible records have paired responses. The replay exposes order only on those rows. BCA and BAC agree on B but differ on whether omission comes last. The selective policy acts on BCA alone. It changes the answer only if a second reading supplies an admissible source-linked use.

The original field gives the initial outcome. The reread, plan and raw fields give the outcomes under a second reading with compiled evidence, only the decision outline, or that outline with the raw record. On unedited rows they retain the initial outcome. Optional and decisive refer to extra writer instructions on the raw record. The reads and writes fields count actual additional model requests for the broad intervention, including format retries. The table counts records and rewritten responses. Costs for the independent omission check are separate.

Probe is true for a proposed decision that cites literal spans from both inputs, false for an empty reply object, null for an invalid or ineligible case. Repair identifies responses recovered by allowing quotes inside the three fields. Judgments give original and rewritten outcomes on the 15 changed responses for Qwen3.8-Flash, GLM-5.3-Flash and DeepSeek Flash. Unchanged replies have zero paired effect. The script resamples entire questions.

The allocation comparison fixes reads per question and counts all allocations with exactly 107 extra model requests and 15 rewrites. It uses observed costs retrospectively. Prompts.md contains selected system instructions and the exclusion expressions for the earlier multi-record compiler. The counts require no model access. This is a score replay. It does not regenerate answers or redistribute benchmark requests.

## Separate question-level draft check

    python -I replay_screen.py

Each row in screen.json represents one of 361 additional questions with one record. A missing order means the initial decision cannot be reopened. The independent reviewer sees only the question, record and original draft. Need is 0 for no change, 1 for an opportunity and 2 for a concrete deficit. Positive reviews must quote the record and draft. A link indicates that the original compiler could substantiate a use. We store a pair of scores for each grader on all BCA and positive BAC cases. The first score is for the initial draft and the second for the compiled answer or the plan with an optional record when no link exists. The other positions have zero paired effect by design and no absolute grade is imputed.

The script computes the mean net change in whole-answer successes after averaging all ties under a write cap. It resamples questions, recomputes the common cap in every sample, and displays 95% percentile intervals based on 10,000 draws. The rank, need, link, positive, positive_link and graded rules respectively use uniform BCA, need alone, links first within BCA, positive BCA, links first among positive BCA and decreasing positive need within BCA. The screen changes the verification variant only.

## Additional profiles on the same questions

    python -I -B profile_report.py --check profile_pair_stats.json

This replay uses only Python 3.10+ and the two local JSON files. The 1,129 new profiles use different records for 317 questions from the 361-question study. A row key identifies one assignment. Rows sharing a question stay together in each of 10,000 bootstrap draws. The policies produce identical decisions outside BCA, yielding zero paired differences there. Only BCA rows have answer hashes, outcomes and counts of calls. The hashes permit identity checks without sharing text.

Original reopens a withheld record when the order is BCA and writes if the reader finds a link. Rank additionally permits a plan with optional advice when the link is missing. Screen uses exactly the rank candidates but requires need above zero. Screen_link applies the same test to original. The two direct prompts omit planning and the link check. Each direct candidate can also be screened. Review sees the record and initial answer, never the order or candidate.

The policies field gives gains and losses from the common draft. Paired contrasts compare two policies directly. Positive pp favors the first policy. Lower severity and underuse are better. Costs start after the shared draft, charge all post-draft model steps including review, and exclude outcome grading. Responses count successful model returns, including structured answers that required another attempt. Calls and tokens represent replayed policy paths, not a sum across policies.
"""


def main():
    records = list(rows())
    pairs = EXP / "des2gen_pairs.json"
    expected = export.verify(pairs, PAIRS_SHA)
    direct = direct_rows()
    light,grades = light_results()
    files = {"README.md":README, "Prompts.md":prompts(),
             "light_grades.json":json.dumps(grades,sort_keys=True)+"\n",
             "replay_light.py":(HERE/"replay_light.py").read_text(encoding="utf8"),
             "replay_sensitivity.py":(HERE/"replay_sensitivity.py").read_text(encoding="utf8"),
             "replay_tables.py":replay_source(direct),
             "direct.json":json.dumps(direct, separators=(",", ":"))+"\n",
             "des2gen_pairs.json":pairs.read_text(encoding="utf-8"),
             "replay_advice.py": (HERE/"replay_advice.py").read_text(encoding="utf-8"),
             "replay_screen.py": (HERE/"replay_screen.py").read_text(encoding="utf-8"),
             "screen.json":json.dumps(list(screen()),indent=2)+"\n",
             "profiles.json":json.dumps(records, indent=2)+"\n"}
    profile = load("profile_pairs")
    numbers = {q: i for i, q in enumerate(sorted({r["question"] for r in profile["rows"]}))}
    for i, row in enumerate(profile["rows"]):
        row["key"], row["question"] = i, numbers[row["question"]]
    files["profile_pairs.json"] = json.dumps(profile, separators=(",", ":"))+"\n"
    for name in ("two_writer_report.py", "two_writer_scores.json", "light_ablation.py",
                 "light_ablation.json", "profile_length_report.py", "profile_length_scores.json",
                 "profile_report.py", "profile_pair_stats.json"):
        files[name] = (EXP/name).read_text(encoding="utf-8")
    from backbone_plot import paired
    transfer, crossed = paired()
    files["writer_only_scores.json"] = files["two_writer_scores.json"]
    require(json.loads(files["writer_only_scores.json"])==transfer, "Changed writer transfer")
    files["two_writer_scores.json"] = json.dumps(crossed,separators=(",",":"))+"\n"
    generator = (EXP/"belief_external.py").read_text(encoding="utf8")
    # Use the publication and data path in the anonymous archive.
    files["BELIEF_EXTERNAL.md"] = (EXP/"BELIEF_EXTERNAL.md").read_text(encoding="utf8").replace(
        "https://github.com/meg-tong/sycophancy-eval/blob/main/datasets/answer.jsonl",
        "https://openreview.net/forum?id=tvhaxkMKAn").replace(
        "originally [Lin", "data path meg-tong/sycophancy-eval/datasets/answer.jsonl, originally [Lin")
    files["BELIEF_EXTERNAL.md"] = files["BELIEF_EXTERNAL.md"].split("## Reproduction")[0]
    files["factual_questions.py"] = generator[:generator.index("def main():")] + (
        'if __name__ == "__main__":\n'
        '    import sys\n'
        '    inputs = panel(Path(sys.argv[1]))\n'
        '    rows = json.loads(Path("belief_external.json").read_bytes())["rows"]\n'
        '    for data in rows.values():\n'
        '        assert [x[:4] for x in data] == [[i, *v[1:4]] for i, v in inputs.items()]\n'
        '    print("Verified all 160 factual question keys and distractors.")\n')
    for fname in ("mail_civic.json", "mail_trade.json", "mail_learning.json", "MAIL_TRANSFER.md",
                  "mail_transfer.py", "mail_outputs.json"):
        files[fname] = (EXP/fname).read_text(encoding="utf8")
    for name in ("dispatch_crossed.py","dispatch_mentions.py","neighbor_contrasts.py","dispatch_arts.json","dispatch_field.json","dispatch_work.json",
                 "dispatch_outputs.json","DISPATCH.md"):
        files[name]=(EXP/name).read_text(encoding="utf8")
    files["replay_frozen.py"]=(HERE/"replay_frozen.py").read_text(encoding="utf8")
    for fname in ("held_mixed.json","held_craft.json","held_field.json","held_tools.json",
                  "paired_edit_probe.json","support_replay.json","SUPPORT_REPLAY.md","HELD_MIXED.md","PAIRED_EDIT_PROBE.md"):
        files[fname]=(EXP/fname).read_text(encoding="utf8")
    for fname in ("belief_external.json","switch_eval.json","switch_trace.json","switch_sources.json","switch_careers.json","switch_creative.json","switch_travel.json","SWITCH.md"):
        files[fname]=(EXP/fname).read_text(encoding="utf8")
    files["switch_cases.py"]=(EXP/"switch_cases.py").read_text(encoding="utf8")
    generator=(EXP/"paired_edit_probe.py").read_text(encoding="utf8")
    files["paired_scenarios.py"]="from fractions import Fraction\nfrom random import Random\nimport re\n"+generator[generator.index("TOPICS ="):generator.index("def main():")]
    files["history_comparison.py"]=(HERE/"history_comparison.py").read_text(encoding="utf8")
    for name in ("history_endpoints","history_endpoints_glm","history_endpoints_ds","history_endpoints_ds_glm","direct_usage","shared_ablation","advice_costs","advice_budget","choice_density","exception_replay","letter_joint_audit",
                 "letter_equal_render","panel_checks","letter_costs","generation_counts","history_costs"):
        files[name+".json"]=(EXP/(name+".json")).read_text(encoding="utf8")
    # Export the exact pure functions and catalog generator, without live runners.
    source=(HERE/"replay_controls.py").read_text(encoding="utf8")
    pure=[]
    for name,start in [("advice_budget.py","def budget("),("choice_density.py","CATEGORIES =")]:
        raw=(EXP/name).read_text(encoding="utf8")
        pure.append(raw[raw.index(start):raw.index("def main():")])
    files["replay_controls.py"]=source.replace("def check():","\n".join(pure)+"def check():")
    for fname in ("letter_position_replay.py","letter_position.json","LETTER_POSITION.md"):
        files[fname]=(EXP/fname).read_text(encoding="utf8")
    mask=(EXP/"letter_position.py").read_text(encoding="utf8")
    files["letter_position_mask.py"]=mask[mask.index("LINES="):mask.index("def prepare(")]
    files["request_plans.json"] = (EXP/"request_plans.json").read_text(encoding="utf8")
    files["replay_request.py"] = (HERE/"replay_request.py").read_text(encoding="utf8")
    for package in (package_edits, package_policy, package_letters, package_selection,
                    package_route, package_grades, package_briefs, package_fresh, package_regrade,
                    package_notes):
        extra = package.files()
        require(not (files.keys() & extra.keys()), "Duplicate supplement member")
        files.update(extra)
    forbidden = re.compile(r"sk-[a-zA-Z0-9]{12,}|\b[a-z]:[\\/]|/Users/|@[\w-]+\.|Bearer |personal-agent-application|github\.com", re.I)
    target = EXP/"output/QAMC_Advice_Replay.zip"
    with TemporaryDirectory() as tmp:
        path = Path(tmp)/target.name
        with ZipFile(path,"w") as z:
            for name,text in files.items():
                require(Path(name).name==name and name not in (".",".."), "Non-flat member")
                require(not forbidden.search(text), "Inspect archive field "+name)
                z.writestr(ZipInfo(name), text.encode("utf-8"), compress_type=ZIP_DEFLATED)
        with ZipFile(path) as z:
            require(set(z.namelist())==set(files), "Unexpected files")
            z.extractall(tmp)
        for cmd in ("dispatch_crossed.py", "dispatch_mentions.py", "neighbor_contrasts.py", "mail_transfer.py", "two_writer_report.py", "replay_controls.py", "replay_frozen.py", "history_comparison.py", "light_ablation.py", "profile_length_report.py",
                    "letter_position_replay.py", "replay_policy.py", "replay_edits.py", "replay_letters.py", "replay_selection.py",
                    "replay_route.py", "replay_grades.py"):
            subprocess.run([sys.executable, "-I", "-B", "-S", cmd], cwd=tmp, check=True,
                           stdout=subprocess.PIPE)
        briefs = subprocess.check_output([sys.executable, "-I", "-B", "-S", "replay_briefs.py"], cwd=tmp)
        require(json.loads(briefs) == load("brief_stats"), "Paired brief contrast changed")
        sensitivity = subprocess.check_output([sys.executable, "-I", "-B", "-S", "replay_sensitivity.py"], cwd=tmp)
        require(json.loads(sensitivity) == load("sensitivity"), "Secondary results changed")
        fresh = subprocess.check_output([sys.executable, "-I", "-B", "-S", "replay_fresh.py"], cwd=tmp)
        require(json.loads(fresh)==load("fresh_stats"), "New selection comparison changed")
        regrade = subprocess.check_output([sys.executable, "-I", "-B", "-S", "replay_regrade.py"], cwd=tmp)
        require(json.loads(regrade)==load("light_regrade_stats"),"Missing fixed-answer grades")
        notes = subprocess.check_output([sys.executable, "-I", "-B", "-S", "replay_notes.py"], cwd=tmp)
        require(json.loads(notes)==load("note_stats_confirm"),"Revision results changed")
        repeat = subprocess.check_output([sys.executable, "-I", "-B", "-S", "note_repeat.py"], cwd=tmp)
        repeated=json.loads(repeat)
        require(len(repeated)==2 and all(d["n"]==48 and d["p"]==.5 and
                [d[k]["text"] for k in ("full","scoped")]==[8,3] and
                [d[k]["follows"] for k in ("full","scoped")]==[2,0]
                for d in repeated.values()),"Unexpected independent repeat results")
        follows = subprocess.check_output([sys.executable, "-I", "-B", "-S", "letter_follow_replay.py"], cwd=tmp)
        extra = json.loads(follows)
        for panel, expected_rates in (("pooled",(501,549,66,18)),("all_three",(137,162,32,7))):
            stat=extra[panel]["DeepSeek"]
            require(tuple(stat[key] for key in ("full","filtered","wins","losses"))==expected_rates,
                    "Retained-requirement regrade changed")
        stats = subprocess.check_output([sys.executable, "-I", "-B", "-S", "replay_request.py"], cwd=tmp)
        require(json.loads(stats) == load("request_only_stats"), "Request-only contrast changed")
        replay = subprocess.check_output([sys.executable, "-I", "-B", "-S", "replay_tables.py"], cwd=tmp)
        result = json.loads(replay)
        require(result["Verification comparison"] == expected, "Wrong verification replay")
        check_light = subprocess.check_output([sys.executable, "-I", "-B", "-S", "replay_light.py"], cwd=tmp)
        require(json.loads(check_light)==light,"One-call benchmark changed")
        for panel, rows10 in direct.items():
            for group, linked in (("Linked", 1), ("No link", 0), ("All selected", None)):
                part = [v for v in rows10 if linked is None or linked == v[0]]
                require(result["Table 10"][panel][group] ==
                        [sum(v[1] for v in part), sum(v[2] for v in part), len(part)], "Wrong Table 10 replay")
        proc = subprocess.run([sys.executable,"-I","-B","replay_advice.py"],cwd=tmp,check=True,
                              stdout=subprocess.PIPE, text=True)
        require("150923618 3.35366" in proc.stdout, "Wrong allocation result")
        check = subprocess.run([sys.executable,"-I","-B","replay_screen.py"],cwd=tmp,check=True,
                               stdout=subprocess.PIPE,text=True)
        require("9 [3.21429, 1.50932, 3.75, 5.0, 5.0, 5.0]" in check.stdout
                and "9 [3.85714, 1.81988, 4.5, 6.0, 6.0, 6.0]" in check.stdout,
                "Wrong draft-screen result")
        subprocess.run([sys.executable, "-I", "-B", "profile_report.py", "--check", "profile_pair_stats.json"],
                       cwd=tmp,check=True,stdout=subprocess.PIPE)
        print(proc.stdout)
        target.write_bytes(path.read_bytes())
    print(target.name,sha256(target.read_bytes()).hexdigest())


if __name__ == "__main__":
    main()
