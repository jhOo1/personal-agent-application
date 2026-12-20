"""Generate the appendix checks from scored panels and verified receipt totals."""
from pathlib import Path
import json

EXP = Path(__file__).resolve().parent.parent


def report():
    audit = json.loads((EXP/"panel_checks.json").read_bytes())
    density = json.loads((EXP/"choice_density.json").read_bytes())
    assert len(density["rows"]) == 192
    assert [density["summary"][str(i)] for i in range(4)] == [
        dict(qamc=q,raw=48,none=m) for q,m in [(48,48),(42,29),(46,17),(46,8)]]
    assert density["summary"]["dense_raw"] == [-4.17,-8.33,-1.04]
    catalogs = json.loads((EXP/"assembly_many_stats.json").read_bytes())["all"]
    assert [catalogs[k]["shared_both_added"] for k in ("public","raw","compiled")]==[0,8,5]
    ablation = json.loads((EXP/"exception_replay.json").read_bytes())
    assert [ablation[w]["changed"] for w in ("Qwen","DeepSeek")] == [0,2]
    assert [ablation[w]["inspected"] for w in ("Qwen","DeepSeek")] == [49,93]
    budgets = json.loads((EXP/"advice_budget.json").read_bytes())
    a = budgets["rows"]
    assert len(a)==124 and len({r[0] for r in a})==78
    assert sum((n-o)*c for _,_,c,o,n in a)==26 and sum(n-o for _,_,_,o,n in a)==10
    assert [budgets["totals"][k] for k in ("uniform","longest","pooled_longest","pooled_uniform")] == [26,26,7,3.3871]
    rendering = json.loads((EXP/"letter_equal_render.json").read_bytes())
    assert rendering["controls"] == dict(apply=621,marked=621,with_emphasis=702,direct=468,edits=40)
    assert rendering["totals"]["rendered"] == rendering["totals"]["before"] == 521
    assert rendering["totals"].get("changed",0)==0
    attrs = json.loads((EXP.parent/"benchpres_recovery_v1/attributes.json").read_bytes())
    pairs = []
    for labels,direct,*trials in attrs:
        if direct:
            for trial in trials:
                full,_,kept,reformatted,draft=trial.split()
                pair=[full,kept if draft=="-" else draft,full if reformatted=="-" else reformatted,kept]
                pairs.append([int(s==labels+"5") for s in pair])
    assert len(pairs)==468 and list(map(sum,zip(*pairs)))==[183,309,235,336]
    from package_letters import panel
    from replay_letters import interval, joint
    diffs = [sum(joint(r[7],r[2])-joint(r[6],r[2]) for r in group if not r[3])
             for group in panel()["deliveries"]]
    assert len(diffs)==39 and interval(diffs,[18]*39)==[10.40,6.98,13.68]
    dual = json.loads((EXP/"letter_joint_audit.json").read_bytes())
    assert dual["model"] == "deepseek-flash" and dual["round"] == 1
    assert dual["totals"] == dict(n=780,q_original=229,d_original=173,q=167,d=143,q_agree=294,d_agree=320)
    assert len(dual["requests"]) == 39
    t = dual["totals"]
    a, b = (t["q_original"]+t["d_original"])/780, (t["q"]+t["d"])/780
    expected = a*b+(1-a)*(1-b)
    assert round(((t["q_agree"]+t["d_agree"])/780-expected)/(1-expected),2)==0.58
    for suffix,expected in (("",[6.15,1.28,11.03]),("_original",[14.36,8.97,20.00])):
        gap = [x["q"+suffix]-x["d"+suffix] for x in dual["requests"]]
        assert interval(gap,[10]*39) == expected
    from history_comparison import compare
    endpoints = compare(json.loads((EXP/"two_writer_scores.json").read_bytes()),
                        json.loads((EXP/"history_endpoints.json").read_bytes()),interval)
    assert [endpoints[g]["union"] for g in ("multi_ignore","multi_use","single","all")]==[118,73,296,487]
    mixed = endpoints["multi_use"]
    assert [mixed[k] for k in ("n","wins","losses","questions")]==[180,42,13,47]
    other = compare(json.loads((EXP/"two_writer_scores.json").read_bytes()),
                    json.loads((EXP/"history_endpoints_glm.json").read_bytes()),interval,1)
    assert [other[g]["union"] for g in ("multi_ignore","multi_use","single","all")]==[120,65,298,483]
    assert other["multi_use"]["delta"]==[18.33,8.75,28.09]
    assert [other["multi_use"][k] for k in ("wins","losses")]==[48,15]
    shared=json.loads((EXP/"shared_ablation.json").read_bytes())
    assert shared["offline"]==88 and len(shared["rows"])==95
    assert sum(row[3][1] for row in shared["rows"])==83
    assert sum(row[4][1] for row in shared["rows"])==82
    s = audit["advice"]
    wins = []
    for writer in ("Qwen","DS"):
        arm = s[writer]
        assert arm["multi_use"]["n"] == 180 and arm["multi_ignore"]["n"] == 120
        for judge in ("Qwen","GLM"):
            a = arm["multi_use"][judge]
            wins.append((a[-1],max(a[:-1])))
    assert wins == [(102,85),(98,83),(115,93),(111,97)]
    letters = audit["letters"]
    for k,expected in (("other",(930,535,406,504)), ("delegated",(702,340,222,295)),
                       ("direct",(468,336,299,336))):
        assert tuple(letters[k][f] for f in ("n","qamc","des","unshortened")) == expected
    assert letters["other_ci_pp"] == [10.22,17.42]
    return r"""\lead{Explicit, implicit, and mixed-history breakdown.}\label{sec:strata}
Across the 300 Explicit and 300 Implicit RPEval presentations, QAMC consistently leads every baseline under both generation backbones and both graders (Tables~\ref{tab:advice}, \ref{tab:mixture}, and~\ref{tab:backbones}). With Qwen generating and grading, QAMC solves 241 vs.\ 206 Explicit instances ($+11.67$ points) and 233 vs.\ 196 Implicit instances ($+12.33$ points) relative to MemAdapter, lowering holistic overall severity from 1.42 to 1.04 (0.95 Explicit, 1.13 Implicit). With DeepSeek generating, QAMC solves 237 Explicit and 220 Implicit instances under Qwen grading (overall severity 1.07 vs.\ 1.27 for RP-Reasoner), and 238 Explicit and 227 Implicit instances under GLM grading (overall severity 0.78). Within the 180 mixed-history presentations (90 Explicit, 90 Implicit) combining applicable and inapplicable records, QAMC exceeds the strongest published system in all four backbone--grader cells and achieves positive margins over the post-hoc \emph{Either} union across all four (with 95\% CIs excluding zero in three of four; Table~\ref{tab:mixture})."""


def cost_table():
    advice = json.loads((EXP/"generation_counts.json").read_bytes())
    advice.update(json.loads((EXP/"direct_usage.json").read_bytes()))
    letters = json.loads((EXP/"letter_costs.json").read_bytes())
    history = json.loads((EXP/"history_costs.json").read_bytes())
    assert history["tasks"] == 301 and history["review"]["check_edits"] == 105
    persist = {name: dict(history["totals"][arm],receipts=sum(history["stages"][arm].values()))
               for arm,name in zip(("MEMGATE","MEMADAPTER","QAMC"),("MemGate","MemAdapter","QAMC"))}
    controls = json.loads((EXP/"advice_costs.json").read_bytes())
    qwen = controls["totals"]
    assert all(sum(controls["stages"][arm].values())==row["calls"] for arm,row in qwen.items())
    assert set(qwen)==set(advice) and qwen["MemGate"]["calls"]==advice["MemGate"]["calls"]==1646
    def cell(row,n):
        assert row["n"]==n and row["receipts"]==row["calls"]
        if n==1170:
            assert row["calls"]==row.get("Selector",0)+row["Actor"]
        else:
            assert row["input"]+row["output"]==row["tokens"]
        return f'{row["calls"]/n:.2f}&{row["tokens"]/n:,.0f}'
    lines=[r"\begingroup\setlength{\tabcolsep}{2pt}",
           r"\begin{tabular*}{\columnwidth}{@{\extracolsep{\fill}}lrrrr@{}}\toprule",
           r"RPEval&\multicolumn{2}{c}{Qwen}&\multicolumn{2}{c}{DeepSeek}\\",
           r"\cmidrule(lr){2-3}\cmidrule(l){4-5}",
           r"Method&Calls&Tokens&Calls&Tokens\\\midrule"]
    for name in ["No history","All records","RP-Reasoner","Des2Gen","MemAdapter","MemGate","QAMC"]:
        second=cell(advice[name],600)
        title=r"\rowname{}" if name=="QAMC" else name
        lines.append(title+"&"+cell(qwen[name],600)+"&"+second+r"\\")
    for group,rows,n in [("BenchPreS",letters,1170),("PersistBench",persist,859)]:
        lines += [r"\midrule",r"\multicolumn{3}{@{}l}{\emph{"+group+r", Qwen}}&Calls&Tokens\\"]
        for name in (["SELECTIVITY","DES2GEN","QAMC"] if n==1170 else list(rows)):
            title={"SELECTIVITY":"Selectivity","DES2GEN":"Des2Gen","QAMC":r"\rowname{}"}.get(name,name)
            lines.append(r"\multicolumn{3}{@{}l}{"+title+"}&"+cell(rows[name],n)+r"\\")
    return "\n".join(lines) + r"\bottomrule\end{tabular*}\endgroup"
