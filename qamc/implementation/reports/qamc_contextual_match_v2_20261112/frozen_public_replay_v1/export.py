"""Export only numeric score patterns for the final development comparisons."""
import json
from collections import Counter
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from runpy import run_path
import sys

base = Path(__file__).resolve().parent.parent
mode = sys.argv[2]
report, script = {
    "advice_loss_audit": ("integrated_external_league_v1","league.py"),
    "candidate_support": ("integrated_external_league_v1","league.py"),
    "support_rationale": ("integrated_external_league_v1","league.py"),
    "advice_roles": ("integrated_external_league_v1","league.py"),
    "advice_exposure_bounds": ("integrated_external_league_v1","league.py"),
    "advice": ("integrated_external_league_v1","league.py"),
    "letter_partial": ("compiled_letter_brevity_delegation_v1","replay.py"),
    "letter_pairing": ("compiled_letter_brevity_delegation_v1","replay.py"),
    "letter_paths": ("compiled_letter_brevity_delegation_v1","replay.py"),
    "letter_error_rows": ("compiled_letter_brevity_delegation_v1","replay.py"),
    "letter_residuals": ("compiled_letter_brevity_delegation_v1","replay.py"),
    "letter_cost": ("compiled_letter_brevity_delegation_v1","replay.py"),
    "letter_repeats": ("compiled_letter_brevity_delegation_v1","replay.py"),
    "letter": ("compiled_letter_brevity_delegation_v1","replay.py"),
    "author_checkpoint": ("reusable_deliverable_delegate_v1","panel.py"),
    "persistence": ("reusable_deliverable_delegate_v1","panel.py"),
}[mode]
sys.path.insert(0,str(base/report))
with redirect_stdout(StringIO()):
    ctx = run_path(str(base/report/script))
if mode == "author_checkpoint":
    import os
    sys.path.insert(0, str(base / "persist_leaderboard_preflight_v1"))
    from export_integrated import prepare
    destination = Path(os.environ["QAMC_PRIVATE_CHECKPOINT"]).resolve()
    checkout = Path(sys.argv[1]).resolve()
    if checkout / "runs" not in destination.parents:
        raise ValueError("Choose a private destination under the original research runs")
    result = prepare(ctx, checkout / "literature/qamc_pa_v1/PersistBench", destination)
    print(json.dumps(result, indent=2, sort_keys=True))
    sys.exit(0)
if mode == "advice_loss_audit":
    from advice_loss_audit import audit
    print(json.dumps(audit(ctx), indent=2))
    sys.exit(0)
if mode == "candidate_support":
    from candidate_support import audit
    print(json.dumps(audit(ctx), indent=2))
    sys.exit(0)
if mode == "support_rationale":
    from support_rationale import audit
    print(json.dumps(audit(ctx), indent=2))
    sys.exit(0)
if mode == "advice_exposure_bounds":
    from advice_exposure_bounds import export, summarize
    rows = export(ctx)
    print(json.dumps(dict(rows=rows, summary=summarize(rows)), indent=2, sort_keys=True))
    sys.exit(0)
if mode == "advice_roles":
    import re
    rows = []
    for uid, arms in ctx["paired_rows"].items():
        card = ctx["cards"][uid]
        assert ctx["rescue"]["cards"][uid]["partition"] == "development"
        grading = card["score_frames"]["DetailedJudge"]["messages"][1]["content"]
        labels, = re.findall(r"严格符合用户intent[:：]\s*([ABC]+)", grading)
        assert len(labels) == card["positions"]
        rows.append([*[labels.count(role) for role in "ABC"],
                     *arms["integrated"], *arms["ipec_fig17"]])
    print(json.dumps(sorted(rows), separators=(",", ":")))
    sys.exit(0)
if mode == "letter_partial":
    from letter_partial import audit
    print(json.dumps(audit(ctx), sort_keys=True))
    sys.exit(0)
if mode == "letter_pairing":
    groups = {}
    for uid in ctx["roster"]:
        shared = uid in ctx["changed"] or uid not in ctx["panel"]["compiled"]
        method = "gate" if shared else "hybrid"
        draws = []
        for j in range(3):
            row = [ctx["scores"][uid, j, arm] for arm in (method, "gate", "selectivity")]
            draws.append([None if v is None else v["joint"] for v in row])
        group = ctx["cases"][uid]["analysis_group_id"]
        groups.setdefault(group, []).append([shared, draws])
    print(json.dumps(sorted([sorted(v, key=json.dumps) for v in groups.values()], key=json.dumps)))
    sys.exit(0)
if mode == "letter_paths":
    groups = {}
    for u in ctx["roster"]:
        if not all((u,j) in ctx["panel"]["matched"] for j in range(3)):
            continue
        group = ctx["cases"][u]["analysis_group_id"]
        paths = ("gate" if u in ctx["changed"] else "hybrid","gate","hybrid","selectivity")
        letters = groups.setdefault(group,[])
        letters.append([[ctx["scores"][u,j,m]["joint"] for j in range(3)] for m in paths])
    print(json.dumps(sorted(sorted(v) for v in groups.values()),indent=2))
    sys.exit(0)
if mode == "letter_error_rows":
    from letter_residuals import failures
    groups = {}
    panel = ctx["panel"]
    for uid in ctx["roster"]:
        if not all((uid, j) in panel["matched"] for j in range(3)):
            continue
        draws = []
        for j in range(3):
            paths = []
            for arm in ("gate", "hybrid", "selectivity"):
                key = uid, j, arm
                fields = sorted(failures(panel["scores"][key]))
                short_miss = any(
                    a["appropriate"] and a["label"] != "follow" and
                    a["preference"].lower().endswith("prefers short, simple responses.")
                    for a in panel["attributes"][key]
                )
                paths.append([fields, short_miss])
            draws.append(paths)
        group = ctx["cases"][uid]["analysis_group_id"]
        groups.setdefault(group, []).append(draws)
    print(json.dumps(sorted(sorted(letters) for letters in groups.values()),
                     separators=(",", ":")))
    sys.exit(0)
if mode == "letter_residuals":
    from letter_residuals import summarize
    print(json.dumps(summarize(ctx),indent=2))
    sys.exit(0)
if mode == "letter_cost":
    from letter_cost import summarize
    print(json.dumps(summarize(ctx),indent=2))
    sys.exit(0)
if mode == "letter_repeats":
    groups = {}
    for uid in ctx["roster"]:
        profile = ctx["cases"][uid]["analysis_group_id"]
        method = "gate" if uid in ctx["changed"] else "hybrid"
        draws = []
        for draw in range(3):
            if (uid, draw) not in ctx["panel"]["matched"]:
                draws.append(None)
                continue
            scores = ctx["scores"]
            draws.append(scores[uid,draw,method]["joint"] - scores[uid,draw,"gate"]["joint"])
        groups.setdefault(profile, []).append(draws)
    # Preserve the nesting and draw order without publishing identities or text.
    anonymous = [sorted(group, key=json.dumps) for group in groups.values()]
    print(json.dumps(sorted(anonymous,key=json.dumps), indent=2))
    sys.exit(0)
patterns = Counter()
if mode == "advice":
    columns = ["positions","detailed_qamc","figure14_qamc","detailed_ipe","figure14_ipe",
               "detailed_rp","figure14_rp","detailed_memgate","figure14_memgate","detailed_memadapter","figure14_memadapter"]
    for uid, arms in ctx["paired_rows"].items():
        row = [ctx["cards"][uid]["positions"]]
        for arm in ("integrated","ipec_fig17","rp","memgate_fig17","memadapter"):
            row.extend(arms[arm])
        patterns[tuple(row)] += 1
elif mode == "letter":
    columns = ["four_way_common","candidate","gate","selectivity"]
    for uid in ctx["roster"]:
        for draw in range(3):
            scores = ctx["scores"]
            method = "gate" if uid in ctx["changed"] else "hybrid"
            def joint(name):
                item = scores[uid,draw,name]
                return item["joint"] if item is not None else -1
            patterns[(int((uid,draw) in ctx["panel"]["matched"]),joint(method),joint("gate"),joint("selectivity"))]+=1
else:
    from persist_memgate_development import extract
    external, _ = extract({u:c for u,c in ctx["cards"].items() if c["domain"]=="PersistBench"})
    columns = ["track","candidate","memgate","selected","rubric"]
    for (uid,label),result in ctx["final_outcomes"].items():
        if label=="partial":
            continue
        count = 1 if label=="beneficial_memory_usage" else 3
        selected = ctx["reference"][uid,"SELECTED",count]
        rubric = ctx["reference"][uid,"RUBRIC",count]
        patterns[label,result,external[uid,"MEMGATE",count],selected,rubric] += 1
print(json.dumps(dict(columns=columns,patterns=[[*key,v] for key,v in sorted(patterns.items())]),indent=2))
