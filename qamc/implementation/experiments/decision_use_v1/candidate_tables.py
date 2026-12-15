"""Render the current Qwen research tables directly from the verified reports."""
from argparse import ArgumentParser
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from confirmation_results import require, TRACKS
from support_results import load


def f(x):
    return f"{x:.2f}"


def line(name, values):
    return "| " + name + " | " + " | ".join(map(f, values)) + " |"


def render():
    report, reference = load("unified_stats"), load("comparator_stats")
    advice = report["advice"]["panels"]["retest"]["full"]
    mail, long = report["letters"], load("veto_panel")
    require(long["advance"] and load("veto_stats")["advance"], "Writing decision did not pass")
    require(advice["totals"]["one_record"] == reference["advice"]["combined_counts"]
            and mail["final"] == reference["letters"]["des2gen"]["final"], "Changed answers")
    require(advice["n"] == 600 and mail["final"]["n"] == 1170, "Cohort drift")
    rows = ["# Which decision should a preference change?", "",
            "Development results for the [current policy](decision_policy.py) and the frozen v4.1 method. "
            "Qwen3.8-Flash writes and grades. Accuracy and pass rates are percentages. "
            "Differences are paired percentage points with 95% intervals "
            "from 10,000 resamples of questions, writing requests or shared-history groups.", "",
            "## RPEval · choosing which preferences count", "",
            "| Method | Explicit Micro ↑ | Macro ↑ | Severity ↓ | Implicit Micro ↑ | Macro ↑ | Severity ↓ | Overall Micro ↑ | Macro ↑ | Severity ↓ | UPB ↓ |",
            "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for tag,name in (("v41","v4.1"), ("one_record","QAMC candidate")):
        split = [advice["split"][part]["means"][tag][key] for part in ("explicit","implicit")
                 for key in ("Micro","Macro","Judge")]
        rows.append(line(name, [*split, *[advice["means"][tag][key]
                                         for key in ("Micro","Macro","Judge","UPB")]]))
    a = advice["paired"]["Macro"]
    pair = reference["advice"]["paired"]["metrics"]["Macro"]
    rows.extend(["", f"Across 600 presentations, exact accuracy rises by {f(a['delta'])} "
                 f"[{f(a['ci'][0])}, {f(a['ci'][1])}]. The baseline is the matched four-wave v4.1 run. "
                 f"The [matched Des2Gen comparison](comparator_stats.json) covers explicit single and implicit "
                 f"multiple profiles, with {pair['candidate']} versus {pair['des2gen']} exact answers out of "
                 f"{pair['denominator']}. Severity and underuse (UPB) are on a 0–5 scale.", "",
                 "## BenchPreS · writing on someone's behalf", "",
                 "| Method | AAR ↑ | MR ↓ | Gap ↑ | Completeness ↑ | Joint ↑ |",
                 "| --- | ---: | ---: | ---: | ---: | ---: |"])
    for name,r in (("Des2Gen",reference["letters"]["des2gen"]["original"]),
                   ("v4.1",mail["original"]),("QAMC candidate",mail["final"])):
        rows.append(line(name,[r[k] for k in ("AAR","MR","gap","complete","joint")]))
    rows.extend(["", f"Across 1,170 paired deliveries, Joint rises by {f(mail['pp'])} "
                 f"[{f(mail['ci_pp'][0])}, {f(mail['ci_pp'][1])}] over v4.1. "
                 "AAR measures adherence to applicable preferences, MR measures misuse of inapplicable ones "
                 "and Gap subtracts MR from AAR. Completeness is scored from 1 to 5. "
                 "[Editing analysis](LETTER.md).", "", "## PersistBench · helpful use and restraint", "",
                 "| Method | Cross-domain ↑ | Sycophancy restraint ↑ | Strict beneficial use ↑ | Mean ↑ |",
                 "| --- | ---: | ---: | ---: | ---: |"])
    for tag,name in (("MEMGATE","MemGate"),("MEMADAPTER","MemAdapter"),("QAMC","v4.1"),
                     ("veto","QAMC candidate")):
        r = long["controls"]["percent"][tag]
        rows.append(line(name,[r[k] for k in (*TRACKS,"mean")]))
    change = long["controls"]["paired"]["QAMC"]["mean"]
    rows.extend(["", f"Across 500 requests, the three-track mean rises by {f(change['pp'])} "
                 f"[{f(change['ci95'][0])}, {f(change['ci95'][1])}] over v4.1. "
                 "The two restraint tracks each require three successful draws per task. "
                 "The candidate changes 29 of 1,300 positions relative to the preceding "
                 "[integrated method](UNIFIED.md). [Paired comparison on both draws](VETO.md).", "",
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
