"""Render Figure A from the released-opponent comparison's public matched counts."""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

HERE = Path(__file__).resolve().parent
SOURCE = (HERE.parents[1] / "implementation/reports/qamc_contextual_match_v2_20261112"
          / "b2_rpe_released_memadapter_v1/TERMINAL_APPENDIX.json")
STRATA = (("all_A", "All A"), ("B_only", "B present, no C"), ("contains_C", "C present"))
REFERENCES = (("RELEASED_MEMADAPTER", "MemAdapter"), ("RPR_PAPER_FULL", "RP reconstruction"),
              ("MEMGATE", "MemGate adaptation"), ("NATIVE", "IPE-C specialist"),
              ("DIET_COUNT", "Diet count specialist"), ("STATIC_ALL", "Static B2"))
TRACKS = (("DetailedJudge", -0.10, "o", "#176587"), ("Figure14Judge", 0.10, "s", "#a84c1e"))


def render():
    panels = json.loads(SOURCE.read_text())["panels"]
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 8, "pdf.fonttype": 42})
    fig, axes = plt.subplots(1, 3, figsize=(7.05, 2.65), sharey=True, sharex=True)
    for ax, (key, title) in zip(axes, STRATA):
        panel = panels[key]["joint"]["all_seven"]
        support = panel["common_both_tracks"]
        ax.set_title(f"{title}\n{support['tasks']} tasks · {support['positions']} positions", fontsize=8.5)
        ax.axvline(0, linewidth=1, color="#414141")
        for track, offset, marker, color in TRACKS:
            cells = panel["scores"][track]["on_common_both_tracks"]["values"]
            score, denominator = cells["GENERAL_ONE"]["Match"]
            for y, (arm, _) in enumerate(REFERENCES):
                value, other_n = cells[arm]["Match"]
                if other_n != denominator or denominator != support["positions"]:
                    raise ValueError("Unmatched score denominators")
                ax.plot(100 * (score - value) / denominator, y + offset, marker=marker,
                        markersize=4, linestyle="none", color=color)
        ax.set_xlim(-19, 58)
        ax.set_xticks([-15, 0, 20, 40])
        ax.grid(axis="y", color="#e2e2e2", linewidth=0.6)
        ax.set_axisbelow(True)
        ax.tick_params(axis="both", length=0, pad=3)
        ax.spines[["top", "right", "left"]].set_visible(False)
    axes[0].set_yticks(range(len(REFERENCES)), [s for _, s in REFERENCES])
    axes[0].set_ylim(len(REFERENCES)-0.5, -0.5)
    fig.subplots_adjust(left=0.18, right=0.99, bottom=0.25, top=0.82, wspace=0.12)
    fig.text(0.57, 0.11, "General-One minus comparison method (Match percentage points)", ha="center")
    handles = [Line2D([], [], color=c, marker=m, linestyle="none", markersize=4)
               for _, _, m, c in TRACKS]
    fig.legend(handles, ["Detailed", "Figure 14"], loc="lower center", ncol=2, frameon=False,
               bbox_to_anchor=(0.57, -0.025))
    fig.savefig(HERE / "rpe_strata.pdf", metadata={"CreationDate": None, "ModDate": None})
    plt.close(fig)


if __name__ == "__main__":
    render()
