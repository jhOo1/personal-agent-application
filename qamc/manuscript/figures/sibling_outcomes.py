"""Draw paired whole-answer outcomes from the public same-task counts."""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch

HERE = Path(__file__).resolve().parent
RESULT = (HERE.parents[1] / "implementation/reports/qamc_contextual_match_v2_20261112"
          / "b2_same_task_delivery_v1/RESULTS.json")

DISPLAY = (("CONSENSUS_EMPTY_NATIVE", "QAMC"), ("GENERAL_ONE", "General-One"),
           ("RPR_PAPER_FULL", "RP reconstruction"), ("DIET_COUNT", "Diet specialist"))
CATEGORIES = (("both", "Both answers", "#235771", "white"),
              ("only_ignore", "Ignore side only", "#87BEB2", "#102F31"),
              ("only_applicable_history", "Applicable side only", "#E9B579", "#482F12"),
              ("neither", "Neither answer", "#DCDDDC", "#353739"))


def render():
    evidence = json.loads(RESULT.read_text())
    references = [arm for arm, _ in DISPLAY[1:]]
    paired = [evidence[ref]["coverage"] for ref in references]
    assert paired[0] == paired[1] == paired[2]
    n = paired[0]["history_pairs"]
    plt.rcParams.update({"font.family": "DejaVu Sans", "pdf.fonttype": 42, "font.size": 8.4})
    fig, axes = plt.subplots(1, 2, figsize=(7.05, 2.37), sharey=True)
    fig.subplots_adjust(left=.185, right=.985, bottom=.21, top=.67, wspace=.08)
    fig.text(.012,.955,"Same request, different histories", fontsize=11,
             ha="left", va="center", weight="bold", color="#183441")
    fig.text(.012,.846, "Which answers match every designated preference use?", fontsize=9.2,
             ha="left", va="center", color="#183441")
    for ax, track, name in zip(axes, ("DetailedJudge","Figure14Judge"), ("Detailed", "Figure 14")):
        ax.set_title(name, loc="left", fontsize=9, weight="bold", pad=4)
        ax.set_xlim(0, n)
        ax.set_ylim(3.6, -.58)
        ax.set_yticks(range(len(DISPLAY)), labels=[label for _,label in DISPLAY])
        ax.set_xticks([])
        ax.tick_params(axis="y", length=0, pad=5)
        for spine in ax.spines.values():
            spine.set_visible(False)
        for ref in references:
            assert (evidence[ref]["tracks"][track]["exact_pattern"][DISPLAY[0][0]]
                    == evidence[references[0]]["tracks"][track]["exact_pattern"][DISPLAY[0][0]])
        for j,(arm,_) in enumerate(DISPLAY):
            ref = references[0] if arm == DISPLAY[0][0] else arm
            row = evidence[ref]["tracks"][track]["exact_pattern"][arm]
            assert sum(row.values()) == n
            left = 0
            for key,_,color,ink in CATEGORIES:
                count = row[key]
                ax.barh(j, count, left=left, height=.73, color=color, edgecolor="white", linewidth=.55)
                if count >= 8:
                    ax.text(left + count/2, j, str(count), ha="center", va="center", color=ink,
                            fontsize=8, weight="bold" if key=="both" else "normal")
                left += count
        for label in ax.get_yticklabels():
            if label.get_text()=="QAMC":
                label.set_weight("bold")
    fig.legend(handles=[Patch(facecolor=c, label=l) for _,l,c,_ in CATEGORIES],
               loc="lower center", ncol=4, frameon=False, handlelength=1.0, handletextpad=.45,
               columnspacing=1.8, bbox_to_anchor=(.5,.03), fontsize=8)
    fig.savefig(HERE / "sibling_outcomes.pdf", metadata={"CreationDate":None, "ModDate":None})
    plt.close(fig)


if __name__=="__main__":
    render()
