"""Reconstruct the two decision studies from public scores without model calls."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1]/"src")]
from confirmation_results import require
from support_results import load
from verify_phase_five import check
import agreement_results
import candidate_tables
import common_results
import consent_results
import draft_bundle_results
import draft_link_results
import letter_panel_results
import letter_residual
import revision_results


def verify():
    check("letter_panel", letter_panel_results.report)
    details = load("letter_residual")
    require(letter_residual.report(details) == details["totals"], "Letter profile totals changed")
    require(candidate_tables.render() == (HERE/"CANDIDATE.md").read_text(encoding="utf8"),
            "Candidate comparison changed")
    print("Verified profiles, three rounds and three graders",flush=True)
    check("common", common_results.report)
    check("draft_link", draft_link_results.report)
    check("draft_bundle", draft_bundle_results.report)
    check("agreement", agreement_results.report)
    check("revision", revision_results.report)
    check("consent", consent_results.report)


if __name__=="__main__":
    verify()
