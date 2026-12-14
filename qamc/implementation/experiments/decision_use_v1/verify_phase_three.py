"""Recompute the third set of paired analyses from anonymous ledgers, offline."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from confirmation_results import require
from support_results import load
import context_results
import exception_cost
import exception_development
import exception_results
import focus_results
import frontier_results
import mandate_results
import referent_results
import referent_recovery_results
import target_exposure
import assembly_results
import assembly_many_results
import profile_completion_results
import profile_roles
import priority_results
import priority_check


def check(name, analyze):
    report = analyze(load(name))
    require(report == load(name + "_stats"), "Changed analysis for " + name)
    print("Verified", name, flush=True)
    return report


def verify():
    check("mandate", mandate_results.report)
    check("frontier", frontier_results.report)
    check("context", context_results.report)
    check("exception_development", exception_development.report)
    check("referent", referent_results.report)
    check("referent_recovery", referent_recovery_results.report)
    check("target_exposure", target_exposure.report)
    check("assembly", assembly_results.report)
    check("assembly_many", assembly_many_results.report)
    pilot = check("focus_pilot", focus_results.report)
    if pilot["screen"]:
        extension = check("focus_extension", focus_results.report)
        require(extension["panel"] == "extension", "Repeated letter pilot")
    else:
        require(not (HERE / "focus_extension.json").exists(), "Unexpected continuation")
    check("exception", exception_results.report)
    check("exception_cost", lambda costs: exception_cost.report(load("exception"), costs))
    check("profile_completion", profile_completion_results.report)
    profile_roles.verify(profile_completion_results.reconstruct(load("profile_completion")), load("profile_roles"))
    print("Verified profile role margins")
    check("priority", priority_results.report)
    priority_check.verify(load("priority_check"))
    print("Verified read and rewrite quotas and role margins")


if __name__ == "__main__":
    verify()
