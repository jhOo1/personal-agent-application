"""Generate the appendix checks from scored panels and verified receipt totals."""
from pathlib import Path
import json

EXP = Path(__file__).resolve().parent.parent


def report():
    audit = json.loads((EXP/"panel_checks.json").read_bytes())
    cost = json.loads((EXP/"generation_counts.json").read_bytes())
    rows = []
    for name in audit["methods"]:
        rec = cost[name]
        assert rec["receipts"] == rec["calls"] and rec["n"] == 600
        assert rec["tokens"] == rec["input"] + rec["output"]
        rows.append(f'{name}&{rec["calls"]/600:.2f}&{rec["input"]/600:,.0f}&'
                    f'{rec["output"]/600:,.0f}&{rec["tokens"]/600:,.0f}'+r"\\")
    s = audit["advice"]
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
We group multi-preference cases by the reference roles after scoring. On the 180 cases with at least one Support or Dominate label, the counts for QAMC versus the best baseline are 102 vs.\ 85 and 98 vs.\ 83 with Qwen generation, and 115 vs.\ 93 and 111 vs.\ 97 with DeepSeek generation (Qwen then GLM grading). Only eight cases from four questions have a majority of such labels.

The initial gate also makes omissions. With Qwen grading, QAMC reduces underuse by 0.268 relative to initial selection (Table~\ref{tab:regrade}), but its overall UPB is 0.48 versus 0.09 for Des2Gen with Qwen generation and 0.70 versus 0.05 with DeepSeek.

\lead{Generation cost.}
We replay all 3,000 DeepSeek generations and count successful model responses, including format retries, once per use even when cached. Values are means per request over 600 cases per method. Token counts cover planning through writing and exclude grading.
\begin{center}
\small
\setlength{\tabcolsep}{2pt}
\begin{tabular*}{\columnwidth}{@{\extracolsep{\fill}}lrrrr@{}}
\toprule
Method&Calls&Input&Output&Total\\
\midrule
""" + "\n".join(rows) + r"""
\bottomrule
\end{tabular*}
\end{center}"""
