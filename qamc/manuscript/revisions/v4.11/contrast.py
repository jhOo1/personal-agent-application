"""Generate the two panels for the fixed writer from the original per-profile flags."""
from pathlib import Path
import prior_counts as pc

def panel():
    rows=pc.read()
    labels=[('raw','Full'),('gate','Access only'),('compiled','Compiled'),('empty','Empty'),('prior','Prior Drive')]
    left=[]
    right=[]
    for arm,name in labels:
        bars=[]
        cells=[]
        for j in pc.JUDGES:
            groups=[pc.total(rows,arm,j,s) for s in ('AB','C','ABC')]
            ab,c,abc=groups
            assert ab['n']==40 and c['n']==20 and c['C_n']==20 and c['A_n']==60
            assert ab['whole']+c['whole']==abc['whole']
            bars.append(r'\parts{%d}{%d}{%d}'%(ab['whole'],c['whole'],abc['whole']))
            cells.extend([str(c['C']),str(c['A_n']-c['A']),f"{abc['suitable']}/{abc['valid']}"])
        style=r'\rowcolor{ours}' if arm=='compiled' else (r'\midrule ' if arm=='empty' else '')
        left.append(style+name+' & '+' & '.join(bars)+r'\\')
        right.append(style+name+' & '+' & '.join(cells)+r'\\')
    return r"""\begin{figure*}[!t]
\centering\small
\definecolor{none}{RGB}{45,78,112}
\definecolor{some}{RGB}{4,118,106}
\newcommand{\stripe}[2]{\colorbox{#1}{\makebox[\dimexpr 1.35pt*#2\relax][c]{\color{white}\scriptsize\bfseries\strut #2}}}
\newcommand{\parts}[3]{\makebox[69pt][l]{\stripe{none}{#1}\stripe{some}{#2}\,\textbf{#3}}}
\setlength{\fboxsep}{0pt}
\renewcommand{\arraystretch}{1.12}
\begin{minipage}[t]{.49\textwidth}
\centering
\textbf{(a) Exact use on 60 profiles}\\[2pt]
\textcolor{none}{\rule{6pt}{6pt} No Drive (40)}\quad\textcolor{some}{\rule{6pt}{6pt} One Drive (20)}\\[3pt]
\begin{tabular*}{\linewidth}{@{\extracolsep{\fill}}lcc@{}}
\toprule
Input & GLM & DeepSeek\\
\midrule
"""+'\n'.join(left)+r"""
\bottomrule
\end{tabular*}
\end{minipage}\hfill
\begin{minipage}[t]{.49\textwidth}
\centering
\textbf{(b) Which requirements were met?}\\[2pt]
\setlength{\tabcolsep}{1pt}
\begin{tabular*}{\linewidth}{@{\extracolsep{\fill}}lrrrrrr@{}}
& \multicolumn{3}{c}{GLM} & \multicolumn{3}{c}{DeepSeek}\\
\cmidrule(lr){2-4}\cmidrule(l){5-7}
Input & Drive & Extra & Suit. & Drive & Extra & Suit.\\
\midrule
"""+'\n'.join(right)+r"""
\bottomrule
\end{tabular*}
\end{minipage}
\caption{One plan and writer per question. (a) The two segments count exact answers on profiles without and with a decisive preference. (b) On the latter profiles, Drive counts decisive items expressed (of 20) and Extra counts distractions expressed (of 60). Suitability uses all profiles with a valid suitability grade.}
\label{fig:trade}
\end{figure*}
"""

if __name__=='__main__':
    Path(__file__).with_name('trade.tex').write_text(panel(),encoding='utf8',newline='\n')
