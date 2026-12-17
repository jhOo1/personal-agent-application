"""Generate the appendix checks from scored panels and verified receipt totals."""
from pathlib import Path
import json

EXP = Path(__file__).resolve().parent.parent


def report():
    audit = json.loads((EXP/"panel_checks.json").read_bytes())
    cost = json.loads((EXP/"generation_counts.json").read_bytes())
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
    for suffix,expected in (("",[6.15,1.28,11.03]),("_original",[14.36,8.97,20.00])):
        gap = [x["q"+suffix]-x["d"+suffix] for x in dual["requests"]]
        assert interval(gap,[10]*39) == expected
    s = audit["advice"]
    assert [s["Qwen"][group+"_paired_memadapter"] for group in
            ("multi_ignore","multi_use","single")] == [[48.33,36.84,59.02],[9.44,-0.64,19.39],[-1,-6.71,4.61]]
    wins = []
    for writer in ("Qwen","DS"):
        arm = s[writer]
        assert (arm["majority"]["n"],arm["majority"]["questions"]) == (8,4)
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
    return r"""\lead{Preference composition.}\label{sec:strata}
We group cases by reference roles after scoring. With Qwen generating and grading, the differences from MemAdapter are 48.33 points [36.84, 59.02] when all records call for omission, 9.44 $[-0.64,19.39]$ when at least one calls for use, and $-1.00$ $[-6.71,4.61]$ for single preferences. On the 180 cases with at least one Support or Dominate label, the counts for QAMC versus the best baseline are 102 vs.\ 85 and 98 vs.\ 83 with Qwen generation, and 115 vs.\ 93 and 111 vs.\ 97 with DeepSeek generation (Qwen then GLM grading). Only eight cases from four questions have a majority of such labels.

Under-personalization bias (UPB) measures the severity of underuse. With Qwen grading, the second pass reduces mean UPB by 0.268 over all 600 cases (Table~\ref{tab:regrade}). Final UPB is 0.48 for QAMC and 0.09 for Des2Gen with Qwen generation, and 0.70 and 0.05 with DeepSeek."""

def cost_table():
    advice = json.loads((EXP/"generation_counts.json").read_bytes())
    letters = json.loads((EXP/"letter_costs.json").read_bytes())
    lines = [r"Method&Calls&Tokens\\",r"\midrule"]
    for group,results,n in [("RPEval, DeepSeek",advice,600),("BenchPreS, Qwen",letters,1170)]:
        lines.append(r"\multicolumn{3}{@{}l}{\emph{"+group+r"}}\\")
        for method in (["RP-Reasoner","Des2Gen","MemAdapter","MemGate","QAMC"]
                       if n==600 else ["SELECTIVITY","DES2GEN","QAMC"]):
            row = results[method]
            assert row["n"]==n and row["receipts"]==row["calls"]
            if n==600:
                assert row["input"]+row["output"]==row["tokens"]
            else:
                assert row["calls"]==row.get("Selector",0)+row["Actor"]
            title={"SELECTIVITY":"Selectivity","DES2GEN":"Des2Gen"}.get(method,method)
            if title=="QAMC":
                title=r"\rowname{}"
            lines.append(f'{title}&{row["calls"]/n:.2f}&{row["tokens"]/n:,.0f}'+r"\\")
        lines.append(r"\midrule")
    return (r"\begin{tabular*}{\columnwidth}{@{\extracolsep{\fill}}lrr@{}}\toprule " +
            "\n".join(lines[:-1]) + r"\bottomrule\end{tabular*}")
