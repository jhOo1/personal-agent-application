"""Publish only allowlisted aggregates, after a local receipt replay."""
from fractions import Fraction
import json
from pathlib import Path

from formal_accounting import report
from formal_run import HERE, PRIVATE


def publish(summary, accounting):
    keys = ("assigned", "groups", "common", "paired_wins", "paired_losses", "paired_ties",
            "missing", "group_equal_match_difference", "all_members_pass_difference_in_groups",
            "by_author_label", "all_members_pass_counts", "arm_totals", "logical_judge_requests",
            "distinct_judge_requests")
    selected = {key:summary[key] for key in keys}
    assert selected["assigned"] == 88 and selected["groups"] == 43
    assert selected["common"] == sum(selected[k] for k in ("paired_wins","paired_losses","paired_ties"))
    assert accounting["replayed_terminal_arms"] == 176
    low, high = map(Fraction, selected["group_equal_match_difference"])
    direction = ("QAMC-P leads" if low>0 else "Reconstructed RP leads" if high<0 else
                 "The direction remains unresolved")
    rows = [
        "# Independent RPEval single-preference assessment",
        "",
        f"**{direction} on the registered group-weighted Match comparison.** "
        f"Allowing every possible completion of missing results gives a QAMC-P minus RP "
        f"difference of {float(100*low):+.2f} to {float(100*high):+.2f} percentage points. "
        "These are bounds for this finite roster. Sampling uncertainty would be a different quantity.",
        "",
        "The roster contains 88 single-preference assignments in 43 query-and-fact groups. "
        "Both methods used their frozen generation contracts, qwen3.8-flash and the same fixed "
        "candidate memories. The Qwen single-preference judge used the development scoring protocol. "
        "Generator calls preceded access to author labels. The external comparator is the project "
        "reconstruction of RP using the registered constant task ID for tied ranks.",
        "",
        "| Author label | Allocated | Both scored | QAMC-P matches | RP matches | QAMC-P wins / losses / ties | Missing QAMC-P / RP |",
        "|---|---:|---:|---:|---:|---:|---:|"]
    def table_row(label, n, common, left, right, wins, losses, ties, missing):
        return f"| {label} | {n} | {common} | {left} | {right} | {wins} / {losses} / {ties} | {missing['QAMC']} / {missing['RP']} |"
    totals=selected["arm_totals"]
    rows.append(table_row("All", 88,selected["common"],totals["QAMC"]["common_matches"],
                          totals["RP"]["common_matches"],selected["paired_wins"],
                          selected["paired_losses"],selected["paired_ties"],selected["missing"]))
    for label,name in (("A","Ignore"),("B","Support"),("C","Drive")):
        r=selected["by_author_label"][label]
        rows.append(table_row(name,r["assigned"],r["common"],r["common_matches"]["QAMC"],
                              r["common_matches"]["RP"],r["wins"],r["losses"],r["ties"],r["missing"]))
    rows.extend(["", "The table counts tasks with both grades for its matched columns. The primary "
                 "estimand weights each group equally. The JSON also reports bounds on the number "
                 "of additional groups in which every assignment matched.",
                 "", "Scope is limited to the remaining source-screened single-preference tasks and "
                 "the project scoring protocol. These results cannot establish full-release SOTA "
                 "or confirm answer transfer under multiple preferences.",
                 "", "[Frozen protocol](FIRST_READ_PROTOCOL.md) · [Aggregate results](FIRST_READ_RESULTS.json) "
                 "· [Receipt replay](formal_accounting.py)"])
    return selected | {"accounting":accounting}, "\n".join(rows)+"\n"


if __name__ == "__main__":
    data, markdown = publish(json.loads((PRIVATE/"SUMMARY.json").read_bytes()), report())
    (HERE/"FIRST_READ_RESULTS.json").write_text(json.dumps(data,indent=2)+"\n")
    (HERE/"FIRST_READ_RESULTS.md").write_text(markdown)
