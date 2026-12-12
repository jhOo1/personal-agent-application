"""Question-paired contrasts for role exposure. Numpy >= 1.22."""
import json
from pathlib import Path
from itertools import product

import numpy as np

BASE = Path(__file__).resolve().parent
JUDGES = ["glm-5.3-flash", "deepseek-flash"]
ARMS = ["empty","one","full","applicable"]
rows = json.loads((BASE/"outcomes.json").read_bytes())
assert len(rows) == len(set(r["row"] for r in rows)) == 47
for r in rows:
    assert r["roles"][r["one"]] in "BC" and "A" in r["roles"]
    if sum(y in "BC" for y in r["roles"]) == 1:
        assert r["arms"]["one"] == r["arms"]["applicable"]
    for k,j in product(ARMS,JUDGES):
        b = r["arms"][k][j]
        if b is not None:
            assert set(b) <= {"0","1"} and len(b)==len(r["roles"]) and r["arms"][k]["sha256"]


def panel(js, arms):
    return [r for r in rows if all(r["arms"][k][j] for k,j in product(arms,js))]


def checks(r,k,j,roles):
    return [int((v=="1") == (y!="A")) for y,v in zip(r["roles"],r["arms"][k][j]) if y in roles]


def rates(r,k,j):
    return np.array([np.mean(checks(r,k,j,"A")),np.mean(checks(r,k,j,"BC")),
                     all(checks(r,k,j,"ABC"))])


def contrasts(sub,j,a,b):
    d = np.array([rates(r,a,j)-rates(r,b,j) for r in sub])
    mean = d.mean(0)
    rng = np.random.default_rng(421)
    rep = d[rng.integers(0,len(sub),(20000,len(sub)))].mean(1)
    lo,hi = np.quantile(rep,[.025,.975],axis=0)
    text = " | ".join(f"{100*x:+.2f} [{100*l:+.2f}, {100*h:+.2f}]" for x,l,h in zip(mean,lo,hi))
    tie = mean[1]/(mean[1]-mean[0]) if mean[0]*mean[1]<0 else None
    bound = 100*(len(sub)*mean+np.array([[-1],[1]])*(47-len(sub)))/47
    print(a,b, "all-47 bounds",bound.round(2).tolist())
    return text+" | "+(f"{tie:.4f}" if tie is not None else "none")


lines=["# Same-question profile controls", "",
       "Qwen3.8-Flash-Next wrote answers for 47 distinct explicit mixed-profile questions. "
       "The applicable-only control reuses 25 One answers. Each grader sees the original profile. "
       "A correct binary decision avoids an Ignore item or reflects a Support or Drive item. "
       "This endpoint measures presence only. Intervals resample paired questions within complete sets.", ""]
co = panel(JUDGES,ARMS)
for j in JUDGES:
    main=panel([j],ARMS[:3])
    ext=panel([j],ARMS)
    lines += [f"## {j}", "", f"Complete three-way {len(main)}/47. Complete four-way {len(ext)}/47. "
              f"Both graders four-way {len(co)}/47.", "",
              "| Arm | Graded | Ignore avoided | Support used | Drive used | No errors | Mean avoidance | Mean applicable use |",
              "|---|---:|---:|---:|---:|---:|---:|---:|"]
    for k in ARMS:
        bits = [sum([checks(r,k,j,y) for r in ext],[]) for y in "ABC"]
        bits.append([all(checks(r,k,j,"ABC")) for r in ext])
        rates_text = " | ".join(f"{sum(v)}/{len(v)} ({100*sum(v)/len(v):.1f}%)" for v in bits)
        x,y,_=np.mean([rates(r,k,j) for r in ext],axis=0)
        lines.append(f"| {k} | {len(panel([j],[k]))} | {rates_text} | {100*x:.2f}% | {100*y:.2f}% |")
    lines+=["", "| Contrast | Avoidance (pp) | Applicable use (pp) | No errors (pp) | Ignore weight at tie |",
            "|---|---:|---:|---:|---:|"]
    for label,data,a,b in [("Primary",main,"full","empty"),("Both graders",co,"full","empty"),
                           ("Secondary",ext,"applicable","full"),("Secondary",ext,"one","full")]:
        lines.append(f"| {label}, {a} minus {b} | {contrasts(data,j,a,b)} |")
    lines+=[""]
unique={}
for r,k in product(rows,ARMS):
    c=r["arms"][k]
    if all(c[j] for j in JUDGES):
        unique[r["row"],c["sha256"]]=list(zip(*(c[j] for j in JUDGES)))
pairs=sum(unique.values(),[])
agree=sum(a==b for a,b in pairs)
lines += [f"Across {len(unique)} distinct jointly rated responses the two judges agreed on "
          f"{agree}/{len(pairs)} ({100*agree/len(pairs):.2f}%) positions. "
          "Raw agreement counts each unique response once per question.", "",
          "Brackets show paired 95% percentile bootstrap intervals (20,000 replicates, seed 421). "
          "The tie weight interpolates the two question-mean rates. "
          "Role columns pool records. No errors requires every binary decision to be correct. "
          "One and applicable use gold labels for selection. See README.md for the sampling frame and protocol."]


for j in JUDGES:
    lines += ["", f"## Aggregation sensitivity for {j}", ""]
    for sub, label in [(panel([j], ARMS[:3]),"Primary"), (co,"Common")]:
        den = np.array([len(r["roles"]) for r in sub])
        yes = np.array([[sum(checks(r,k,j,"ABC")) for k in ("full","empty")] for r in sub])
        pairs = np.column_stack((yes[:,0]-yes[:,1],den))
        idx = np.random.default_rng(421).integers(0,len(sub),(20000,len(sub)))
        totals = pairs[idx].sum(1)
        ci = np.quantile(100*totals[:,0]/totals[:,1],[.025,.975])
        lines += [f"- {label} positions for Full and Empty, {yes[:,0].sum()} vs {yes[:,1].sum()} of {den.sum()}. "
                  f"Difference {100*pairs[:,0].sum()/den.sum():+.2f} pp [{ci[0]:+.2f}, {ci[1]:+.2f}]. "
                  f"One uniform check per question, {100*np.mean(pairs[:,0]/den):+.2f} pp. "
                  f"Missing-question bounds on pooled margin "
                  f"[{100*(pairs[:,0].sum()-sum(len(r['roles']) for r in rows if r not in sub))/sum(len(r['roles']) for r in rows):+.2f}, "
                  f"{100*(pairs[:,0].sum()+sum(len(r['roles']) for r in rows if r not in sub))/sum(len(r['roles']) for r in rows):+.2f}] pp."]
for role in 'ABC':
    v={(r['row'],c['sha256'],i):c[JUDGES[0]][i]==c[JUDGES[1]][i] for r in rows for c in r['arms'].values()
       if all(c[j] for j in JUDGES) for i,y in enumerate(r['roles']) if y==role}
    lines.append(f"- Agreement on {role} {sum(v.values())}/{len(v)}")

(BASE/"RESULTS.md").write_text("\n".join(lines)+"\n",encoding="utf8",newline="\n")
