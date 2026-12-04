"""Plot the archived system comparison separately from the fixed-writer intervention."""
from pathlib import Path
import json
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

here = Path(__file__).resolve().parent
folder = here.parents[1] / "implementation/reports/qamc_contextual_match_v2_20261112/b2_diet_query_specialist_replay_v1"
report = json.loads((folder / "QWEN_WRITER_CORRECTION.json").read_bytes())
fig, axes = plt.subplots(1, 2, figsize=(7.2, 2.95), sharex=True)
for ax, (stratum, label) in zip(axes, (("contains_C","Driving history"),("B_only","Supporting history only"))):
    assigned=report["strata"][stratum]["pairs"]
    rows=report["rows"]
    pairs=[(a,b) for a in rows if a["stratum"]=="all_A" for b in rows
           if b["stratum"]==stratum and b["task"]==a["task"] and b["task_history"]!=a["task_history"]]
    assert len(pairs)==assigned
    empty=[]
    for pair in pairs:
        values=[(v,r["positions"]) for r in pair for v in r["scores"]["empty"]]
        empty.append((int(all(v==n for v,n in values)),int(all(v is None or v==n for v,n in values))))
    bounds=report["strata"][stratum]["passes"]
    rows=[bounds["old"],list(map(sum,zip(*empty))),bounds["KEEP"],bounds["EMPTY"]]
    for y,((low,high),color) in enumerate(zip(rows,("#31617e","#91adbb","#236950","#a2c4b7"))):
        pct=low/assigned*100
        ax.barh(y,pct,height=.54,color=color)
        if high>low:
            ax.barh(y,(high-low)/assigned*100,left=pct,height=.54,color="white",hatch="//",edgecolor=color)
        text=(str(low) if low==high else f"{low}–{high}")+f"/{assigned}"
        ax.text(high/assigned*100+1.8,y,text,va="center",fontsize=8)
    ax.axhline(1.5,color="#bbbbbb",linewidth=.6)
    ax.set_title(label,fontsize=10)
    ax.set_yticks(range(4),["Archived QAMC-P","Archived query-only","Fresh KEEP","Fresh EMPTY"],fontsize=8)
    ax.set_ylim(3.6,-.6)
    ax.set_xlim(0,100); ax.set_xticks((0,50,100),("0%","50%","100%"),fontsize=8)
    ax.spines[["top","right","left"]].set_visible(False)
    ax.tick_params(axis="y",length=0)
fig.subplots_adjust(left=.17,right=.985,wspace=.64,top=.90,bottom=.40)
# Both candidates face the same joint criterion; each pair occupies one cell.
directions = json.loads((folder / "TRANSFER_DIRECTIONS.json").read_bytes())
cells = directions["forward_reverse"]
groups = [
    ("Driving only", cells["pass/fail"]),
    ("Ignore only", cells["fail/pass"]),
    ("Both", cells["pass/pass"]),
    ("Neither", cells["fail/fail"]),
    ("Unresolved", sum(n for key, n in cells.items() if "unknown" in key)),
]
assert sum(n for _, n in groups) == directions["pairs"]
fig.text(.5, .235, f"Which original answer satisfies both histories?   ({directions['pairs']} driving-history pairs)",
         ha="center", fontsize=10)
for index, (label, count) in enumerate(groups):
    x = .12 + .19 * index
    fig.text(x, .12, str(count), ha="center", fontsize=12, fontweight="bold")
    fig.text(x, .045, label, ha="center", fontsize=8)
fig.savefig(here/"fixed_history_pairs.pdf",metadata={"CreationDate":None,"ModDate":None})
