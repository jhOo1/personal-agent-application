"""Show paired outcomes without combining repeated pairs into an independence claim."""
import json
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

here = Path(__file__).resolve().parent
report = here.parents[1]/"implementation/reports/qamc_contextual_match_v2_20261112/b2_diet_query_specialist_replay_v1/ANCHOR_HISTORY_PAIRS.json"
data = json.loads(report.read_text())
fig, ax = plt.subplots(figsize=(7, 1.9))
fig.subplots_adjust(left=.26, right=.98, bottom=.26, top=.70)
labels = [("both", "Both pass", "#779c9a"), ("candidate_only", "QAMC-P only", "#125a74"),
          ("empty_only", "Query-only alone", "#d59c47"), ("neither", "Neither passes", "#e2e5e6")]
for y, key in enumerate(("B_only","contains_C")):
    row = data[key]
    start = 0
    for k, title, color in labels:
        value = row["outcomes"].get(k, 0)
        width = value / row["assigned"] * 100
        ax.barh(y, width, left=start, height=.55, color=color, label=title if y==0 else None)
        if value:
            ax.text(start+width/2,y,str(value),ha="center",va="center",fontsize=9,color="white" if k=="candidate_only" else "black")
        start += width
ax.set_yticks([0,1],["Supporting only (28)","Includes driving (86)"])
ax.invert_yaxis()
ax.set_xlim(0,100)
ax.set_xticks([0,25,50,75,100],["0%","25%","50%","75%","100%"])
ax.legend(loc="lower left",bbox_to_anchor=(-.34,1.1),ncol=4,frameon=False,fontsize=8)
ax.tick_params(length=0)
for spine in ax.spines.values():
    spine.set_visible(False)
fig.savefig(here/"anchor_pairs.pdf",metadata={"CreationDate":None,"ModDate":None})
