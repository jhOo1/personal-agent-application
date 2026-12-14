"""Plot the two observed effects of selection on paired generated drafts.

Rates and percentage-point changes are computed from reported counts. No
model calls or synthetic uncertainty estimates are used.
"""
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch

ROOT = Path(__file__).resolve().parents[1]
plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 8,
    "pdf.fonttype": 42, "ps.fonttype": 42, "svg.fonttype": "none",
    "axes.spines.top": False, "axes.spines.right": False,
    "axes.edgecolor": "#6C7078", "axes.linewidth": .65,
    "text.color": "#21252C", "axes.labelcolor": "#21252C",
    "xtick.color": "#30343B", "ytick.color": "#30343B",
    "savefig.facecolor": "white",
})
panels = [
    {"title": "Adherence ↑", "n": 702, "counts": [555, 610],
     "limit": 113, "ticks": [0, 25, 50, 75, 100], "badge": 105},
    {"title": "Misuse ↓", "n": 1638, "counts": [198, 13],
     "limit": 18, "ticks": [0, 5, 10, 15], "badge": 16.5},
]
colors = ["#D5D9E4", "#D57D75"]
edges = ["#939DB2", "#B55D58"]
inks = ["#586781", "#743A36"]
accent = "#C96760"
fig, axes = plt.subplots(1, 2, figsize=(3.25, 2.45))

for ax, panel in zip(axes, panels):
    values = [100 * value / panel["n"] for value in panel["counts"]]
    ax.bar([0, 1], values, width=.68, color=colors,
           edgecolor=edges, linewidth=.7, zorder=3)
    for xpos, value, color in zip([0, 1], values, inks):
        inside = value > panel["limit"] * .15
        offset = panel["limit"] * (.045 if inside else .025)
        ax.text(xpos, value-offset if inside else value+offset,
                f"{value:.2f}", ha="center", va="top" if inside else "bottom",
                color=color, fontsize=8, fontweight="bold", zorder=4)
    delta = values[1] - values[0]
    ax.text(.5, panel["badge"], f"{delta:+.2f} pp", ha="center", va="center",
            color=accent, fontsize=8, fontweight="bold",
            bbox={"boxstyle": "round,pad=.22", "facecolor": "white",
                  "edgecolor": accent, "linewidth": .65}, zorder=5)
    ax.add_patch(FancyArrowPatch((.5, values[0]), (.5, values[1]),
        arrowstyle="-|>", mutation_scale=7, linewidth=.75,
        color=accent, shrinkA=0, shrinkB=0, zorder=5))
    ax.set_title(panel["title"], fontsize=8.5, pad=7)
    ax.set_ylim(0, panel["limit"])
    ax.set_xlim(-.55, 1.55)
    ax.set_yticks(panel["ticks"])
    ax.set_xticks([0, 1], ["Selectivity", "QAMC\n(Ours)"])
    ax.set_xlabel(f"$n={panel['n']:,}$", fontsize=8, labelpad=6)
    ax.set_ylabel("Rate (%)", fontsize=7.7, labelpad=3)
    ax.tick_params(axis="x", length=0, pad=4, labelsize=7.2)
    ax.tick_params(axis="y", length=2.5, width=.6, pad=2, labelsize=7)
    ax.set_axisbelow(True)
    ax.grid(axis="y", color="#E4E6EB", linewidth=.6,
            linestyle=(0, (1.5, 2)))

fig.subplots_adjust(left=.12, right=.99, bottom=.28, top=.86, wspace=.53)
for suffix in ("pdf", "svg"):
    fig.savefig(ROOT/f"figures/retained_preferences.{suffix}",
                bbox_inches="tight", pad_inches=.04)
fig.savefig(ROOT/"figures/retained_preferences.png", dpi=360,
            bbox_inches="tight", pad_inches=.04)
plt.close(fig)
