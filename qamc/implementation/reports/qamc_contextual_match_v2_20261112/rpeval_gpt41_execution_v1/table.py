"""Render public aggregate results as a standalone, editable manuscript table."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
METRICS = ("Micro", "Macro", "Judge", "FB", "UPB", "RII", "LF", "VG")
ACC = ("Micro", "Macro")


def render(result):
    lines = [r"""\documentclass[10pt]{article}
\usepackage[T1]{fontenc}
\usepackage{lmodern,booktabs,array}
\usepackage[table]{xcolor}
\usepackage[paperwidth=185mm,paperheight=74mm,margin=6mm]{geometry}
\pagestyle{empty}
\setlength{\parindent}{0pt}
\definecolor{Head}{HTML}{F2F2F2}
\definecolor{Ours}{HTML}{F1F6FD}
\begin{document}
\small
\textbf{RPEval performance across execution backbones.}
The judge is fixed to Qwen3.8-Flash. Micro and Macro are accuracies (\%).
Severity is the mean score per task (0--5). Bold marks the better value within each backbone, including ties.
\par\vspace{4pt}
\renewcommand{\arraystretch}{1.06}
\setlength{\tabcolsep}{3.2pt}
\begin{tabular*}{\linewidth}{@{\extracolsep{\fill}}llrrrrrrrr@{}}
\toprule
\rowcolor{Head}\textbf{Execution backbone} & \textbf{Method} & \multicolumn{2}{c}{\textbf{Accuracy $\uparrow$}} & \multicolumn{6}{c}{\textbf{Severity $\downarrow$}} \\
\cmidrule(lr){3-4}\cmidrule(lr){5-10}
\rowcolor{Head} & & Micro & Macro & Overall & FB & UPB & RII & LF & VG \\
\midrule"""]
    for model, label in (("qwen3.8-flash","Qwen3.8-Flash"),("gpt-4.1","GPT-4.1")):
        if model == "gpt-4.1":
            lines.append(r"\midrule")
        for arm in ("RP","QAMC"):
            cells = [label, "RP-Reasoner"] if arm == "RP" else [r"\rowcolor{Ours}", r"\textbf{QAMC}"]
            for metric in METRICS:
                row = result["metrics"][metric]
                totals = row["by_model"][model]["totals"]
                if row["denominator"] == 0:
                    cells.append("--")
                    continue
                value = totals[arm] / row["denominator"]
                text = f"{100*value:.1f}" if metric in ACC else f"{value:.2f}"
                best = (max if metric in ACC else min)(totals.values())
                cells.append(r"\textbf{" + text + "}" if totals[arm] == best else text)
            lines.append(" & ".join(cells) + r" \\")
    lines += [r"\bottomrule\end{tabular*}\par\vspace{4pt}\footnotesize",
              "Development panel: 34 sources, 170 allocated preference positions. Paired support by metric: " +
              ", ".join(f"{m} {result['metrics'][m]['denominator']}" for m in METRICS) + ".",
              "RP-Reasoner is the local reconstruction. The Qwen execution block reuses archived first draws.",
              r"\end{document}"]
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    (HERE/"table.tex").write_text(render(json.loads((HERE/"RESULTS.json").read_bytes())))
