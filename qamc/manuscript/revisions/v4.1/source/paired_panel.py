"""Render and verify the paired advice figure from the released ratings."""
from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parent
PAIR = ROOT/'paired_advice'
sys.path.insert(0, str(PAIR))
import results as paired_results
import certificate
import cross_eval
import pools


def compute():
    rows = paired_results.anon(json.loads((PAIR/'ratings.json').read_bytes()))
    tables = paired_results.analyze(rows)
    assert tables == json.loads((PAIR/'outcomes.json').read_bytes(),
                                object_hook=lambda d: {int(k) if k.isdecimal() else k:v
                                                       for k,v in d.items()})
    assert paired_results.render(tables) == (PAIR/'RESULTS.md').read_text(encoding='utf8')
    before, scored = pools.read()
    assert before==rows
    assert tables['coverage']['missing']==[34,0]
    assert tables['graded']['GLM']['common']['P-S']==7
    assert tables['graded']['GLM']['arms']['compiled']['A']==38
    assert round(cross_eval.report(rows)['graded']['mean']['P-S'],2)==6.99
    same_slots=pools.evaluate(scored)['graded']
    report=paired_results.analyze(scored)
    assert report['coverage']['missing']==[0,0] and report['coverage']['texts']==156
    assert report['coverage']['undelivered']==dict(empty=0,full=0,prior=1,records=0,compiled=0)
    for j,judge in enumerate(['GLM','DeepSeek']):
        panel=report['graded'][judge]
        slots=same_slots[judge]
        assert [panel['common'][k] for k in ('B','S','P')]==[[24.5,39.5,46],[15.5,33.5,41]][j]
        assert [slots[a]['A'] for a in paired_results.ARMS[1:]]==[[43.5,43,39,40],[35.5,33,32,32.5]][j]
        assert slots['compiled']['assignment_gap'][0]==1
        assert slots['compiled']['expansion_gain'][0]==[5,7.5][j]
        assert slots['compiled']['actual_minus_shared']==[[4.5,1,8],[3.5,.5,7]][j]
        assert min(v['actual_minus_shared'][0] for v in slots.values())==[4.5,3.5][j]
        assert max(v['actual_minus_shared'][0] for v in slots.values())==[8,6.5][j]
        assert panel['intervals']['P-S']==[[3.5,9.5],[5,10.5]][j]
        assert panel['intervals']['compiled-full']==[[-9,1],[-8.5,2]][j]
        example=paired_results.point(scored[22],j,False)
        assert example['arms']['compiled']['A']==example['common']['S']==2
        assert example['arms']['compiled']['restricted']['S']<2
        assert scored[22]['scores'][7][j]==[2,2]
    robust = certificate.report(scored)
    exchange = cross_eval.report(scored)
    x=exchange['graded']['mean']
    assert [round(t,2) for t in [x['P-S'],*x['intervals']['P-S']]]==[7.5,4.97,10.09]
    assert [robust['graded'][k]['positive'] for k in ('P-S','compiled')]==[8,3]
    return report, robust, exchange


def figure(tables):
    panel = tables['graded']
    rows = []
    for name, label in [('empty','Empty'), ('full','Full'), ('prior','Prior Drive'),
                        ('records','Records'), ('compiled',r'\textbf{Compiled}'),
                        ('S',r'Best shared $S$'), ('P',r'Separate $P$')]:
        line = [label]
        for grader in ('GLM','DeepSeek'):
            item = panel[grader]
            a = (item['common']['B' if name=='empty' else name] if name in ('empty','S','P')
                 else item['arms'][name]['A'])
            line.append(r'\award{%s}{%s}{%g}' % (
                'sharedColor' if name in ('S','P') else 'actualColor', int(2*a), a))
        if name=='S':
            rows.append(r'\midrule')
        rows.append(' & '.join(line) + r'\\')
    return r"""\begin{figure}[t]
\centering\small
\definecolor{actualColor}{RGB}{39,96,138}
\definecolor{sharedColor}{RGB}{175,78,29}
\definecolor{endbar}{RGB}{230,237,242}
\newcommand{\award}[3]{\makebox[52pt][l]{\rlap{\textcolor{endbar}{\rule{52pt}{5pt}}}\textcolor{#1}{\rule{\dimexpr 52pt*#2/96\relax}{5pt}}}\,\makebox[18pt][r]{#3}}
\setlength{\tabcolsep}{1pt}
\renewcommand{\arraystretch}{1.14}
\begin{tabular*}{\linewidth}{@{\extracolsep{\fill}}lrr@{}}
\toprule
Writer input & GLM & DeepSeek\\
\midrule
""" + '\n'.join(rows) + r"""
\bottomrule
\end{tabular*}
\caption{Two active profiles per question. Blue shows the score of the drafts actually delivered, out of 48. Orange shows the best shared and separate choices in the same pool. Partial credit counts as one half.}
\label{fig:paired}
\end{figure}
"""


def verify(save=False):
    t, robust, exchange = compute()
    graphic = ROOT/'figures/paired.tex'
    if save:
        graphic.write_bytes(figure(t).encode())
    assert graphic.read_text(encoding='utf8') == figure(t)
    return t, robust, exchange


if __name__ == '__main__':
    t, robust, exchange = verify('--write' in sys.argv)
    print('Confirmed 14 labels, 14 bar widths, paired scores and intervals.')
    print(json.dumps(robust, indent=1))
    print(json.dumps(exchange['graded']['mean'], indent=1))
