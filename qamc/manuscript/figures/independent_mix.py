"""Plot the effect of reweighting roles, using only public single-preference aggregates."""
import json
from fractions import Fraction
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter

HERE = Path(__file__).resolve().parent
DATA = HERE.parents[1] / "implementation/reports/qamc_contextual_match_v2_20261112/formal_inventory_metadata_v1/STRATUM_ROBUSTNESS.json"


def calculate():
    strata = json.loads(DATA.read_bytes())
    bounds = {k: list(map(Fraction, v["group_equal_bounds"])) for k,v in strata.items()}
    n = {k:v["groups"] for k,v in strata.items()}
    p = Fraction(n["A"], sum(n.values()))
    rates = [(bounds["A"][i], sum(n[k]*bounds[k][i] for k in ("B","C"))/(n["B"]+n["C"])) for i in (0,1)]
    roots = sorted(-legit/(ignore-legit) for ignore,legit in rates)
    effect = lambda weight: [weight*ignore+(1-weight)*legit for ignore,legit in rates]
    assert effect(roots[0])[1] == effect(roots[1])[0] == 0
    assert effect(p) == [Fraction(-2,43),Fraction(3,86)]
    return p,roots,effect


if __name__=="__main__":
    p, roots, effect = calculate()
    x = [Fraction(i,200) for i in range(201)]
    lo, hi = zip(*(effect(i) for i in x))
    fig,ax=plt.subplots(figsize=(3.38,2.18),layout="constrained")
    ax.fill_between(list(map(float,x)), list(map(float,lo)), list(map(float,hi)),color="#a7c8dc",edgecolor="#245878",linewidth=.9)
    ax.axhline(0,color="#303030",linewidth=.8)
    ax.axvline(float(p),color="#983f21",linestyle="--",linewidth=1)
    ax.text(float(p)+.025,-.36,"Registered mix",color="#80351b",fontsize=8)
    ax.set(xlim=(0,1),ylim=(-.51,.71),xlabel="Weight on ignore groups",ylabel="Match difference (pp)")
    ax.xaxis.set_major_formatter(PercentFormatter(xmax=1,decimals=0))
    ax.set_yticks([-.4,-.2,0,.2,.4,.6],labels=["−40","−20","0","20","40","60"])
    ax.spines[["right","top"]].set_visible(False)
    ax.tick_params(labelsize=8)
    fig.savefig(HERE/"independent_mix.pdf")
    print("Ignore weight:",p,"break-even bounds:",roots, [round(100*float(r),2) for r in roots])
