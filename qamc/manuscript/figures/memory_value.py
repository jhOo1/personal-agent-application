"""Draw Figure 1 from the published joint four-grade counts."""
import json
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parent
DATA = HERE.parents[1] / "implementation/reports/qamc_contextual_match_v2_20261112/b2_fixed_answer_siblings_v1/COMPLETION_RESULTS.json"


def render():
    result = json.loads(DATA.read_text())["figure17_vs_qamc"]
    strata = result["by_non_A_history"]
    series = [strata[key]["common_dual"]["both"] for key in ("B_only", "contains_C")]
    pooled = result["common_dual"]["both"]
    for field in ("pairs", "fixed_joint", "qamc_joint"):
        assert sum(cell[field] for cell in series) == pooled[field]

    plt.rcParams.update({"font.family":"DejaVu Sans", "font.size":9, "pdf.fonttype":42})
    fig, ax = plt.subplots(figsize=(6.8,2.35))
    fig.subplots_adjust(left=.35, right=.96, top=.80, bottom=.23)
    for i,(field,label,color) in enumerate([("fixed_joint","Query only","#888888"),("qamc_joint","QAMC","#006B73")]):
        ys = [y + (i-.5)*.30 for y in range(3)]
        records = [*series,pooled]
        rates = [100*cell[field]/cell["pairs"] for cell in records]
        ax.barh(ys,rates,height=.26,color=color,label=label)
        for y,rate,cell in zip(ys,rates,records):
            ax.text(rate+1,y,f"{cell[field]}/{cell['pairs']}",va="center",fontsize=8)
    ax.set_yticks(range(3),["Supporting preferences only","Includes a driving preference","All pairs"])
    ax.invert_yaxis()
    ax.set_xlim(0,78)
    ax.set_xticks([0,20,40,60],["0%","20%","40%","60%"])
    ax.set_xlabel("Pairs fully correct under both grading templates",fontsize=9)
    ax.tick_params(axis="both",length=0)
    for spine in ax.spines.values():
        spine.set_visible(False)
    ax.legend(loc="lower left",bbox_to_anchor=(0,1),ncol=2,frameon=False)
    fig.savefig(HERE/"memory_value.pdf", metadata={"CreationDate":None,"ModDate":None})
    plt.close(fig)


if __name__ == "__main__":
    render()
