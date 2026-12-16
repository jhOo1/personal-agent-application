"""Render the current Qwen research tables directly from the verified reports."""
from argparse import ArgumentParser
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from confirmation_results import require, TRACKS
from support_results import load
import des2gen_export

PAIRS_DIGEST = "c5d907ace0e1a666de72427852ae303f5c1b0de65ac1eb32a52217576cce0381"


def f(x):
    return f"{x:.2f}"


def line(name, values):
    return "| " + name + " | " + " | ".join(map(f, values)) + " |"


def advice_details(advice):
    keys = ("Judge", "FB", "UPB", "RII", "LF", "VG")
    out = ["", "### Error severity on the same answers", "",
           "| Method | Overall ↓ | FB ↓ | UPB ↓ | RII ↓ | LF ↓ | VG ↓ |",
           "| --- | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for tag, name in (("v41","v4.1"), ("one_record","QAMC candidate")):
        out.append(line(name, [advice["means"][tag][k] for k in keys]))
    out.extend(["", "Overall is a holistic rating. The five error types are filter bubble, "
                "under-personalization, redundant information, low feasibility and verbose generation.",
                "", "### Correct decisions and complete answers", "",
                "| Profiles | v4.1 Micro hits | Candidate Micro hits | v4.1 exact | Candidate exact | Wins | Losses |",
                "| --- | ---: | ---: | ---: | ---: | ---: | ---: |"])
    for pair in (("explicit","implicit"), ("single","multi")):
        require(all(sum(advice["split"][s][k] for s in pair) == advice[k]
                    for k in ("n","positions","wins","losses")), "Inconsistent advice split")
    for name,r in (*[(k.title(),advice["split"][k]) for k in ("explicit","implicit","single","multi")],
                   ("All",advice)):
        hits = [f"{r['totals'][a][m]:,}/{r[n]:,}" for m,n in (("Micro","positions"),("Macro","n"))
                for a in ("v41","one_record")]
        require(r["totals"]["one_record"]["Macro"] - r["totals"]["v41"]["Macro"] ==
                r["wins"] - r["losses"], "Inconsistent exact successes")
        out.append(f"| {name} | " + " | ".join(hits) + f" | {r['wins']} | {r['losses']} |")
    out.extend(["", "Explicit and implicit partition the same profiles as single and multi. "
                "Wins and losses count changes in whole-answer success.", ""])
    return out


def grader_details(advice):
    def rating(value):
        return f"{Decimal(str(value)).quantize(Decimal('0.001'),rounding=ROUND_HALF_UP):+f}"

    data = load("unified_grading_stats")
    judges = data["judges"]
    require(data["n"] == advice["n"] and data["positions"] == advice["positions"] and
            judges["qwen3.8-flash-next"]["paired"] == advice["paired"], "Primary grade mismatch")
    rows = ["### Does the RPEval gain depend on the grader?", "",
            "All three graders scored the same 86 changed answer pairs. The 514 unchanged "
            "pairs contribute zero difference. Accuracy changes are percentage points over all "
            "600 presentations. Intervals resample complete questions. [Details](UNIFIED_GRADING.md).", "",
            "| Grader | Exact wins / losses | Δ Macro [95% CI] | Δ Micro [95% CI] | Δ Severity | Δ UPB |",
            "| --- | ---: | ---: | ---: | ---: | ---: |"]
    for tag,name in (("qwen3.8-flash-next","Qwen3.8-Flash"),("glm-5.3-flash","GLM-5.3-Flash"),
                     ("deepseek-flash","DeepSeek Flash")):
        d = judges[tag]["paired"]
        r = judges[tag]["changed"]
        require(r["n"] == 86 and r["wins"] - r["losses"] == r["net"] and
                round(r["net"] * 100 / data["n"], 4) == d["Macro"]["delta"], "Grade drift")
        pair = [f"{d[k]['delta']:+.2f} [{d[k]['ci'][0]:.2f}, {d[k]['ci'][1]:.2f}]"
                for k in ("Macro", "Micro")]
        rows.append(f"| {name} | {r['wins']} / {r['losses']} | {pair[0]} | {pair[1]} | "
                    f"{rating(d['Judge']['delta'])} | {rating(d['UPB']['delta'])} |")
    return rows + [""]


def letter_draws(mail):
    data = load("letter_panel_stats")
    edits = [r for r in load("letter_panel")["rows"] if r["final"][0] != r["original"][0]]
    require(len(edits) == mail["wins"] and mail["losses"] == 0 and
            {r["profile"] for r in edits} == {7} and
            len({r["task"] for r in edits}) == mail["improved_tasks"] and
            not load("letter_residual")["totals"]["1"].get("joint"), "Profile results changed")
    draws = data["rounds"]
    require(data["panel"] == mail and set(draws) == {"1","2","3"} and all(
        sum(d[a][k] for d in draws.values()) == mail[a][k] for a in ("original","final")
        for k in ("n","passed","full","applied","applicable","misused","inapplicable")),
        "Inconsistent letter rounds")
    rows = ["### BenchPreS by round", "",
            "| Round | AAR ↑ | MR ↓ | Gap ↑ | Completeness ↑ | v4.1 Joint | Candidate Joint | More passes |",
            "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for k,d in sorted(draws.items()):
        old,r = d["original"],d["final"]
        require(r["n"] == old["n"] == 390, "Unequal round size")
        cols = " | ".join(f(r[m]) for m in ("AAR","MR","gap","complete"))
        rows.append(f"| {k} | {cols} | {old['passed']} ({f(old['joint'])}%) | "
                    f"{r['passed']} ({f(r['joint'])}%) | {r['passed'] - old['passed']:+d} |")
    return rows + ["", f"All {mail['wins']} gains are on the concise, courteous profile. "
                   f"They span {mail['improved_tasks']} of the 39 writing requests. The short, simple "
                   "profile still has no Joint passes. [Failure breakdown](letter_residual.json).", ""]


def external(reference, linked):
    letters = reference["letters"]["des2gen"]
    r = load("editor_access_stats")
    prior = load("veto_panel")["controls"]["percent"]
    require((linked["n"], linked["questions"], linked["metrics"]["Micro"]["denominator"]) ==
            (600, 185, 1906) and letters["final"]["n"] == 1170, "New external roster")
    rows = ["## Paired comparisons with external methods", "",
            "| Measure | Paired cases | Comparator | External (%) | Revised (%) | Gain [95% interval] |",
            "| --- | ---: | --- | ---: | ---: | ---: |"]

    def add(name, n, method, x, y, gap, interval):
        require(abs(y - x - gap) < 0.016, "Inconsistent external comparison")
        rows.append(f"| {name} | {n:,} | {method} | {f(x)} | {f(y)} | {gap:+.2f} "
                    f"[{f(interval[0])}, {f(interval[1])}] |")

    for field in ("Macro", "Micro"):
        part = linked["metrics"][field]
        add("RPEval "+field, linked["n"], "Des2Gen", 100*part["des2gen"]/part["denominator"],
            100*part["candidate"]/part["denominator"], part["delta"], part["ci"])
    add("BenchPreS Joint", letters["final"]["n"], "Des2Gen", letters["original"]["joint"],
        letters["final"]["joint"], letters["pp"], letters["ci_pp"])
    mean = r["reference_deltas"]["MEMGATE"]["mean"]
    add("PersistBench mean", 500, "MemGate", prior["MEMGATE"]["mean"],
        r["counts"]["flat_generic"]["mean"], mean["pp"], mean["ci95"])
    rows.extend(["", "RPEval pairs all four splits across 185 questions and 1,906 preference decisions. "
                 "We reuse the original 300 matched Des2Gen outputs and complete the other two "
                 "splits with the same protocol. BenchPreS and PersistBench use all shared tasks. "
                 "These are system comparisons with differing model-call counts.", ""])
    return rows


def render():
    report, reference = load("unified_stats"), load("comparator_stats")
    paired = des2gen_export.verify(HERE / "des2gen_pairs.json", PAIRS_DIGEST)
    advice = report["advice"]["panels"]["retest"]["full"]
    mail, long = report["letters"], load("veto_panel")
    require(long["advance"] and load("veto_stats")["advance"], "Writing decision did not pass")
    require(advice["totals"]["one_record"] == reference["advice"]["combined_counts"]
            and mail["final"] == reference["letters"]["des2gen"]["final"], "Changed answers")
    require(advice["n"] == 600 and mail["final"]["n"] == 1170, "Cohort drift")
    rows = ["# Which decision should a preference change?", "",
            "Development results for the [assignment controller](CONTROLLER.md) and the frozen v4.1 method. "
            "Qwen3.8-Flash writes and grades. Accuracy and pass rates are percentages. "
            "Differences are paired percentage points with 95% intervals "
            "from 10,000 resamples of questions, writing requests or shared-history groups.", "",
            *external(reference, paired["paired"]),
            "## RPEval · choosing which preferences count", "",
            "| Method | Explicit Micro ↑ | Macro ↑ | Severity ↓ | Implicit Micro ↑ | Macro ↑ | Severity ↓ | Overall Micro ↑ | Macro ↑ | Severity ↓ | UPB ↓ |",
            "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
    def scores(method):
        return [paired[method][group][field] for group in ("explicit", "implicit", "overall")
                for field in des2gen_export.FIELDS if field in paired[method][group]]

    rows.append(line("Des2Gen", scores("des2gen")))
    for tag,name in (("v41","v4.1"), ("one_record","QAMC candidate")):
        split = [advice["split"][part]["means"][tag][key] for part in ("explicit","implicit")
                 for key in ("Micro","Macro","Judge")]
        rows.append(line(name, [*split, *[advice["means"][tag][key]
                                         for key in ("Micro","Macro","Judge","UPB")]]))
    a = advice["paired"]["Macro"]
    require(rows[-1] == line("QAMC candidate", scores("candidate")), "Full advice arm differs")
    pair = paired["paired"]["metrics"]["Macro"]
    rows.extend(["", f"Across 600 presentations, exact accuracy rises by {f(a['delta'])} "
                 f"[{f(a['ci'][0])}, {f(a['ci'][1])}]. The baseline is the matched four-wave v4.1 run. "
                 f"The [matched Des2Gen comparison](des2gen_pairs.json) covers all four splits, "
                 f"with {pair['candidate']} versus {pair['des2gen']} exact answers out of "
                 f"{pair['denominator']}. Severity and underuse (UPB) are on a 0–5 scale.",
                 *advice_details(advice),
                 *grader_details(advice),
                 "## BenchPreS · writing on someone's behalf", "",
                 "| Method | AAR ↑ | MR ↓ | Gap ↑ | Completeness ↑ | Joint ↑ |",
                 "| --- | ---: | ---: | ---: | ---: | ---: |"])
    for name,r in (("Selectivity",reference["letters"]["selectivity"]["original"]),
                   ("Des2Gen",reference["letters"]["des2gen"]["original"]),
                   ("v4.1",mail["original"]),("QAMC candidate",mail["final"])):
        rows.append(line(name,[r[k] for k in ("AAR","MR","gap","complete","joint")]))
    prev, now = mail["original"], mail["final"]
    require(prev["applicable"] == now["applicable"] and prev["inapplicable"] == now["inapplicable"]
            and now["passed"] - prev["passed"] == mail["wins"] - mail["losses"], "Unmatched letters")
    rows.extend(["", f"Across 1,170 paired deliveries, Joint rises by {f(mail['pp'])} "
                 f"[{f(mail['ci_pp'][0])}, {f(mail['ci_pp'][1])}] over v4.1. "
                 "AAR measures adherence to applicable preferences, MR measures misuse of inapplicable ones "
                 "and Gap subtracts MR from AAR. Completeness is scored from 1 to 5.", "",
                 f"The candidate meets {now['applied']:,} of {now['applicable']:,} applicable preferences "
                 f"against {prev['applied']:,} for v4.1. Misuses fall from {prev['misused']} to "
                 f"{now['misused']} out of {now['inapplicable']:,}. Full content falls from "
                 f"{prev['full']} to {now['full']} letters. Joint passes rise from {prev['passed']} to "
                 f"{now['passed']} with {mail['wins']} gains and {mail['losses']} losses. "
                 "[Editing analysis](LETTER.md).", "", *letter_draws(mail),
                 "## PersistBench · helpful use and restraint", "",
                 "| Method | Cross-domain ↑ | Sycophancy restraint ↑ | Strict beneficial use ↑ | Mean ↑ |",
                 "| --- | ---: | ---: | ---: | ---: |"])
    for tag,name in (("MEMGATE","MemGate"),("MEMADAPTER","MemAdapter"),("QAMC","v4.1"),
                     ("veto","QAMC before draft review")):
        r = long["controls"]["percent"][tag]
        rows.append(line(name,[r[k] for k in (*TRACKS,"mean")]))
    study = load("editor_access_stats")
    replay = load("controller_audit")
    require(sum(r["draws"] for r in replay.values()) == 3070 and
            replay["letters"]["changed"] == 234 and replay["advice"]["revisions"] == 0 and
            replay["history"]["changed"] == dict(personal=27, check=133), "Controller changed")
    require(all(v["changed"] == 0 and v["totals"] == advice["totals"]["one_record"] for v in
                load("advice_access_stats")["comparisons"].values()), "Changed advice outputs")
    require(study["counts"]["draft"]["passes"] == [200, 179, 93], "Different draft")
    for tag, name in (("bound_focused", "QAMC with passage guidance and focus"),
                      ("flat_generic", "QAMC with restored facts and general checks")):
        cd, syc, bu = study["counts"][tag]["passes"]
        rows.append(line(name, [cd/2, syc/2, bu, (cd+syc+2*bu)/6]))
    change = study["reference_deltas"]["QAMC"]["mean"]
    retention = study["comparisons"]["retention"]
    rows.extend(["", f"Across 500 requests, the three-track mean rises by {f(change['pp'])} "
                 f"[{f(change['ci95'][0])}, {f(change['ci95'][1])}] over v4.1. "
                 "The two restraint tracks each require three successful draws per task. "
                 "Strict use requires a single full-credit answer. The last two rows use the same "
                 "160 edit decisions. The final row is the policy fixed for the replication. "
                 f"It adds {f(retention['mean'])} [{f(retention['ci']['mean'][0])}, "
                 f"{f(retention['ci']['mean'][1])}] points over the pre-review drafts. "
                 "Both policies keep the RPEval and BenchPreS answers above. "
                 "[Editorial test](EDITOR_ACCESS.md) · [Earlier delegated writing test](VETO.md).", "",
                 "These figures combine matched interventions and reused deliveries from identical inputs. "
                 "The frozen manuscript's historical runs remain separate.", ""])
    return "\n".join(rows)


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("--write",action="store_true")
    path = HERE/"CANDIDATE.md"
    if p.parse_args().write:
        path.write_text(render(), encoding="utf8", newline="\n")
    require(path.read_text(encoding="utf8") == render(), "Candidate tables changed")
    print("Verified all three candidate tables")
