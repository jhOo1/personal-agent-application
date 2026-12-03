"""Render the executed packet states and the registered four-cell writing comparison."""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


HERE = Path(__file__).resolve().parent
REPORTS = HERE.parents[1] / "implementation/reports/qamc_contextual_match_v2_20261112"
STUDY = REPORTS / "b2_packet_state_policy_v1"
CROSS = REPORTS / "b2_static_consensus_cross_v1"


def render():
    replay = json.loads((STUDY / "GENERATOR_REPLAY.json").read_text())
    crossed = json.loads((CROSS / "RESULTS.json").read_text())
    rpe = crossed["panels"]["RPEval"]
    actions = replay["actions"].values()
    counts = {key: sum(row.get(key, 0) for row in actions)
              for key in ("EMPTY_NATIVE", "KEEP", "CLOSE", "MISSING")}
    reviewed = replay["logical_calls"]["IPE"]
    assert reviewed == replay["logical_calls"]["MLE"]
    keep_reviewed = reviewed - counts["CLOSE"] - counts["MISSING"]
    ordinary = counts["KEEP"] - keep_reviewed
    assert reviewed + ordinary + counts["EMPTY_NATIVE"] == replay["assigned"]

    ink, gray = "#172C39", "#465962"
    dynamic, fixed = "#006A66", "#9F4D26"
    plt.rcParams.update({"font.family": "DejaVu Sans", "pdf.fonttype": 42})
    fig = plt.figure(figsize=(7.05, 3.1))
    fig.text(.012, .948, "A   What reaches the writer?", fontsize=10, weight="bold", color=ink)
    fig.text(.012, .86, f"Compiled input across {replay['assigned']} assignments", fontsize=8, color=gray)
    fig.text(.53, .86, "Writer input after the policy decision", fontsize=8, color=gray)

    def row(y, left, right):
        fig.text(.015, y, left, fontsize=8.2, color=ink, va="center")
        fig.text(.53, y, right, fontsize=8.2, color=ink, va="center", linespacing=1.3)

    row(.767, f"Open Influence with visible evidence  ({reviewed})",
        f"{keep_reviewed} retain the packet. {counts['CLOSE']} keep only task and plan.\n"
        f"{counts['MISSING']} required reader response missing.")
    row(.644, f"Empty evidence, uses and current context¹  ({counts['EMPTY_NATIVE']})",
        "Query only, in the empty-persona template.")
    row(.55, f"Other compiled inputs  ({ordinary})", "Keep the packet and use the shared writer.")
    fig.text(.015,.46,"¹ This branch also requires an empty list of current facts.",fontsize=7.4,color=gray)
    fig.text(.012,.35,"B   Matched preference positions on RPEval",fontsize=10,weight="bold",color=ink)
    fig.text(.012,.266,f"Same {rpe['common']} tasks and {rpe['common_positions']} positions in all four cells",
             fontsize=8,color=gray)
    fig.text(.015,.171,"Dynamic capabilities",fontsize=8.2,weight="bold",color=dynamic)
    fig.text(.015,.065,"All capabilities",fontsize=8.2,weight="bold",color=fixed)
    for x, track, heading in ((.50,"DetailedJudge","Detailed"),(.755,"Figure14Judge","Figure 14")):
        scores = rpe["tracks"][track]["primary"]["sums"]
        fig.text(x,.266,heading,fontsize=8.3,weight="bold",color=gray)
        for y,start,end,color in ((.171,"GENERAL_ONE","CONSENSUS_EMPTY_NATIVE",dynamic),
                                  (.065,"STATIC_ALL","STATIC_CONSENSUS_EMPTY_NATIVE",fixed)):
            a,b = scores[start],scores[end]
            fig.text(x,y,f"{a} → {b}  ({b-a:+d})",fontsize=8.7,color=color)
    for y in (.833,.423):
        fig.add_artist(plt.Line2D([.012,.986],[y,y],transform=fig.transFigure,color="#B9C7CA",lw=.7))
    fig.savefig(HERE / "writer_paths.pdf", metadata={"CreationDate":None,"ModDate":None})
    plt.close(fig)


if __name__ == "__main__":
    render()
