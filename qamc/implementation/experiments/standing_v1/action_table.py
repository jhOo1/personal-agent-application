"""Render the frozen six-arm comparison from public action outcomes."""
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent
ARMS = ("empty", "full", "prior", "broad", "records", "compiled")
NAMES = ("Empty", "Full", "Prior Drive", "Drive $+$ Support", "Records", "Compiled")


def load():
    import importlib.util
    spec = importlib.util.spec_from_file_location("standing_estimate", HERE/"estimate.py")
    estimator = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(estimator)
    data = json.loads((HERE/"actions.json").read_bytes())
    expected = json.loads((HERE/"results.json").read_bytes())
    recomputed = estimator.estimate(data)
    if len(data) != 200 or recomputed != expected:
        raise ValueError("Cannot reproduce action summaries")
    return recomputed


def rate(num, den):
    return str((Decimal(100*num)/Decimal(den)).quantize(Decimal("0.1"),rounding=ROUND_HALF_UP))


def cells(result):
    methods = result['methods']
    values = []
    for arm in ARMS:
        s = methods[arm]
        if s['usable_selection'] != result['n'] or s['n'] != result['n']:
            raise ValueError("Unequal selection denominators")
        values.append((rate(s['applicable_kept'],s['applicable']),
                       rate(s['unrelated_kept'],s['unrelated']),
                       str(s['exact_selection']),str(s['exact'])))
    # Include ties at displayed precision.
    best = [(min if j==1 else max)(Decimal(row[j]) for row in values) for j in range(4)]
    for label,row in zip(NAMES,values,strict=True):
        prefix=r'\rowcolor{ours}' if label=="Compiled" else ""
        formatted=[(r'\best{'+x+'}' if Decimal(x)==y else x) for x,y in zip(row,best,strict=True)]
        yield prefix+label+" & "+" & ".join(formatted)+r"\\"


def table(result):
    return r"""\par\smallskip\noindent\begin{minipage}{\linewidth}
\centering\small\setlength{\tabcolsep}{1pt}
\begin{tabular*}{\linewidth}{@{\extracolsep{\fill}}lrrrr@{}}
\toprule
Input & Keep$\uparrow$ & Other$\downarrow$ & Set$\uparrow$ & Action$\uparrow$\\
\midrule
"""+"\n".join(cells(result))+r"""
\bottomrule
\end{tabular*}
\captionof{table}{Standing instructions on 200 NLSI dialogues. Keep and Other give the percentages of applicable and irrelevant instructions shown to the writer. Set and Action count exact matches to the applicable set and the requested calls.}
\label{tab:standing}
\end{minipage}\par\smallskip
"""


if __name__ == '__main__':
    if not __debug__:
        sys.exit('Use assertions')
    print(table(load()),end='')
