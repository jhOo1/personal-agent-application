"""Reconstruct personal evidence, writing and advice comparisons from score ledgers."""
from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1]/"src")]
from confirmation_results import require
from support_results import load
import commission_results
import exposure_results
import message_results
import personal_results
import corroboration_results
import span_results
import tastes_results
import veto_results
import veto_panel
import inquiry_results
import inquiry_format_results
import owner_results
import candidate_tables


def check(name, analyze):
    result = analyze(load(name))
    require(json.loads(json.dumps(result)) == load(name + "_stats"), "Drift in " + name)
    print("Verified", name, flush=True)
    return result


def completed():
    check("commission", commission_results.evaluate)
    check("exposure", exposure_results.report)
    check("message", message_results.report)
    check("personal", personal_results.report)
    check("corroboration", corroboration_results.report)
    check("span", span_results.report)
    check("tastes", tastes_results.report)


def verify():
    completed()
    veto = check("veto", veto_results.report)
    routes = load("writing_check")
    require(routes["advice"] == 600 and routes["letters"] == 390 and routes["persistence"] == 500
            and routes["eligible"] == 17 and routes["positions"] == 39
            and veto["stable"] == routes["agree"]
            and {w:v["switches"] for w,v in veto["waves"].items()} == routes["switches"],
            "Writing action drift")
    panel = veto_panel.report(load("veto"))
    require(json.loads(json.dumps(panel)) == load("veto_panel"), "Changed composition")
    print("Verified writing switches and panel")
    formats = load("veto_formats")
    require(set(formats) == set(veto_results.OTHERS), "Missing auxiliary grader")
    rows = load("veto")["rows"]
    original = load("commission")["rows"]
    for judge, summary in formats.items():
        require(sum(summary["counts"].values()) == 156 and
                len(summary["positions"]) == summary["counts"].get("quoted", 0) and
                summary["changed"] == 0, "Unexpected recovery totals")
        identifiable = set()
        for r in summary["positions"]:
            wave,key = r["position"].split("_")
            require(wave in ("old","new") and r["arm"] in ("repeat","assigned"),
                    "Unknown auxiliary record")
            change = rows[key]["veto"] if wave == "new" else original[key]["same"]["blank"]
            require(change is False and r["switched"] is False, "Recovery touched a changed delivery")
            identifiable.add((r["position"],r["arm"]))
        require(len(identifiable) == len(summary["positions"]), "Duplicate recovery")
    print("Verified grader format sensitivity")
    check("inquiry", inquiry_results.report)
    check("inquiry_format", inquiry_format_results.report)
    check("owner", owner_results.report)
    require((HERE/"CANDIDATE.md").read_text(encoding="utf8") == candidate_tables.render(),
            "Candidate tables changed")
    print("Verified candidate tables")


if __name__ == "__main__":
    verify()
