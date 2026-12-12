import json
from pathlib import Path
from itertools import combinations

base=Path(__file__).resolve().parents[2]/Path("reports/qamc_contextual_match_v2_20261112")
read=lambda x:json.loads((base/x).read_bytes())
f=read('rpeval_release_five_v1/ANONYMOUS.json')
q=f['rows']
for r in q: r['scores']=dict(zip(f['arms'],r['scores']))
g=read('rpeval_gpt41_five_release_v1/SCORES.json')
a=read('rpeval_qwen_release_components_v1/SCORES.json')
from statistics import mean
from math import comb


def audit(rows, name, reference):
    out = [f"### {name}", "", "| Track | System | N | Single check | Two checks | All |",
           "|---|---|---:|---:|---:|---:|"]
    margins = []
    for group in ("single", "multi"):
        data = [r for r in rows if group in r['track'] and
                all(s.get("Micro") is not None for s in r["scores"].values())]
        scores = {}
        for m in data[0]["scores"]:
            vals = []
            for r in data:
                n = r["positions"]
                c = r["scores"][m]["Micro"]
                assert 0 <= c <= n and r["scores"][m]["Macro"] == int(c == n)
                vals.append([comb(c,k)/comb(n,k) for k in (1,min(n,2),n)])
            scores[m] = [100*mean(v) for v in zip(*vals)]
            x,y,z = scores[m]
            out.append(f"| {group} | {m} | {len(data)} | {x:.2f} | {y:.2f} | {z:.2f} |")
        margins.append([x-y for x,y in zip(scores["QAMC"],scores[reference])])
    out += ["", f"QAMC minus {reference} on multiple preferences, in points"]
    out += [f"{k} = {v:+.3f}" for k,v in zip(("One","Two","All"),margins[1])]
    out += ["", "Share of multi-preference requests at a tie for One, Two and All",
            ", ".join(f"{100*x/(x-y):.2f}%" for x,y in zip(*margins)),""]
    out += ["| Form | Single | One | All | All - One | Tie (One) | Tie (All) | 30% One | 30% All |",
            "|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for mode in ["","explicit","implicit"]:
        def diffs(group):
            t=[r for r in rows if r['track'].startswith(mode) and group in r['track']
               and all(s.get('Micro') is not None for s in r['scores'].values())]
            return [100*mean((r['scores']['QAMC'][key]-r['scores'][reference][key])
                            /(r['positions'] if key=='Micro' else 1) for r in t)
                    for key in ('Micro','Macro')]
        s=diffs('single')[0]
        x,y=diffs('multi')
        out.append("| "+(mode or "pooled")+" | "+" | ".join(f"{u:.2f}" for u in
                   [s,x,y,y-x,-100*s/(x-s),-100*s/(y-s),.7*s+.3*x,.7*s+.3*y])+" |")
    return out + [""]


out = ["# Scoring fixed answers", "",
       "Each request has equal weight. For c correct decisions among n records, "
       "the chance of passing k uniformly sampled checks without replacement is C(c,k)/C(n,k). "
       "For Single the Two column checks its only record. All values are percentages. "
       "We never join anonymous rows across files. Five-method support applies to the main two panels. "
       "The third uses the separate three-condition ablation.", ""]
for panel,name,control in [(q,"Qwen","DES2GEN"),(g,"GPT-4.1","DES2GEN"),(a,"Qwen ablation","ALLOW_READER_DENIAL")]:
    out += audit(panel,name,control)

out += ["## GPT-4.1 coverage", "", "| Subset | Method | Correct positions | Correct answers |", "|---|---|---:|---:|"]
for label,sub in [("Five-way",[r for r in g if all(s.get('Micro') is not None for s in r["scores"].values())]),
                  ("Pair",[r for r in g if r["status"]["QAMC"] == "GRADED"]),("Assigned",g)]:
    for m in ("QAMC","DES2GEN"):
        scores = [sum(r["scores"][m].get(k) or 0 for r in sub) for k in ("Micro","Macro")]
        out += [f"| {label} | {m} | {scores[0]}/{sum(r['positions'] for r in sub)} | {scores[1]}/{len(sub)} |"]
pending=[r for r in g if r["status"]["QAMC"]=="PENDING_DELIVERY_UNKNOWN"]
out += ["", f"Assigned lower bound gives zero to all missing deliveries. At most {len(pending)} unknowns "
        f"can add {sum(r['positions'] for r in pending)} positions. Invalid rankings stay failures."]

out += ["", "## All ten pairs per writer", "",
        "Entries are the share of multi-preference requests at the first tie as we move from single to multiple. "
        "A dash indicates no interior tie. A tie on single requests is checked directly.",
        "", "| Writer | Pair | One | All | Positive-width disagreement |", "|---|---|---:|---:|---:|"]
for writer, panel in (("Qwen",q),("GPT-4.1",g)):
    t=[r for r in panel if all(s.get("Micro") is not None for s in r["scores"].values())]
    for m,n in combinations(t[0]["scores"],2):
        def margin(sub,k):
            return mean((r["scores"][m][k]-r["scores"][n][k])/(r["positions"] if k=="Micro" else 1)
                        for r in t if sub in r["track"])
        single=margin("single","Macro")
        x,y=(margin("multi",k) for k in ("Micro","Macro"))
        bounds=[single/(single-u) if u*single<0 else 1 for u in (x,y)]
        if not single:
            assert x*y>0
        b1,b2=[f"{100*u:.2f}" if u<1 else "-" for u in bounds]
        out.append(f"| {writer} | {m} vs {n} | {b1} | {b2} | {100*abs(bounds[0]-bounds[1]):.2f} pp |")
Path(__file__).with_name("INSPECTION.md").write_text("\n".join(out)+"\n", encoding="utf8", newline="\n")
