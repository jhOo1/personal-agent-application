"""Render the executed decision paths and their matched RPEval outcomes."""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

HERE = Path(__file__).resolve().parent
STUDY = HERE.parents[1] / "implementation/reports/qamc_contextual_match_v2_20261112/b2_packet_state_policy_v1"


def render():
    evidence = json.loads((STUDY / "BRANCH_EVIDENCE.json").read_text())
    replay = json.loads((STUDY / "GENERATOR_REPLAY.json").read_text())
    counts = {key: sum(cells.get(key, {}).get("assigned", 0) for cells in evidence.values())
              for key in ("EMPTY_NATIVE", "KEEP", "CLOSE", "MISSING")}
    reviewed = replay["logical_calls"]["IPE"]
    assert reviewed == replay["logical_calls"]["MLE"]
    keep_reviewed = reviewed - counts["CLOSE"] - counts["MISSING"]
    skipped = counts["KEEP"] - keep_reviewed
    assert reviewed + skipped + counts["EMPTY_NATIVE"] == replay["assigned"]

    plt.rcParams.update({"font.family": "DejaVu Sans", "pdf.fonttype": 42})
    fig = plt.figure(figsize=(7.0, 2.67))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set(xlim=(0, 100), ylim=(0, 100))
    ax.axis("off")
    ink, muted = "#182D38", "#40565F"
    native, close, neutral = "#086E68", "#934A24", "#4D6370"

    def label(x, y, value, size=8, color=ink, bold=False):
        ax.text(x, y, value, fontsize=size, color=color, fontweight="bold" if bold else "normal",
                va="center", linespacing=1.32)

    label(0.6, 95, "A   Which input reaches the writer?", 10, bold=True)
    label(0.6, 83, "After the shared evidence compiler", color=muted)
    label(45, 83, "Executed action on the development panel", color=muted)
    ax.plot([0.6, 99.5], [78, 78], color="#B4C5C8", lw=0.7)

    def band(y, height, color, title, detail):
        ax.add_patch(Rectangle((0.6, y - height / 2), 0.5, height, facecolor=color, lw=0))
        label(2, y, title, 8.1)
        label(45, y, detail, 8.1, color)

    band(71, 9, native, f"Query only; uses and evidence empty  ({counts['EMPTY_NATIVE']})",
         "Use the empty-persona writer; send only the query.")
    band(55.5, 17, close, f"Influence open with visible history  ({reviewed})",
         f"Both readers close: {counts['CLOSE']} use the plan without history.\n"
         f"At least one retains: {keep_reviewed} keep input. Missing: {counts['MISSING']}.")
    band(39, 9, neutral, f"Other compiled inputs  ({skipped})", "Keep the shared writer and compiled input.")
    ax.plot([0.6, 99.5], [32.5, 32.5], color="#B4C5C8", lw=0.7)

    label(0.6, 26, "B   RPEval change versus General-One", 10, bold=True)
    label(55.5, 26, "Detailed", 8, muted)
    label(68, 26, "Figure 14", 8, muted)
    label(81, 26, "Matched positions", 8, muted)
    for y, branch, name, color in [(16, "EMPTY_NATIVE", "Switch to the empty-persona writer", native),
                                    (6, "CLOSE", "Withdraw history and retain the plan", close)]:
        case = evidence["RPEval"][branch]
        label(2, y, name, 8.2, color)
        for x, track in [(56.5, "DetailedJudge"), (69, "Figure14Judge")]:
            scores = case["match_on_identical_support"][track]
            gain = scores["CONSENSUS_EMPTY_NATIVE"] - scores["GENERAL_ONE"]
            label(x, y, f"{gain:+d}", 9, color, bold=True)
        label(82, y, f"{case['paired_positions']} in {case['paired_tasks']} tasks", 8.1)
    fig.savefig(HERE / "writer_paths.pdf", metadata={"CreationDate": None, "ModDate": None})
    plt.close(fig)


if __name__ == "__main__":
    render()
