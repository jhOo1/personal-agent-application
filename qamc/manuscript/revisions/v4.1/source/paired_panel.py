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


def no_history():
    import empty_effect
    scored = json.loads((PAIR/'empty.json').read_bytes())
    result = empty_effect.report(scored)
    assert len(result['events']['pareto_B']) == 12
    assert len(result['events']['pareto_B_and_pair_M']) == 5
    assert len(result['events']['pair_M']) == 8
    events=result['events']
    assert len(events['pair_E'])==0 and len(events['shared'])==11
    assert events['shared_and_pair_M']==[2,3,7,17,20]
    cols=result['contrasts']
    assert [round(v,2) for v in [cols['S_M-S_E']['Cross']['delta'],
            *cols['S_M-S_E']['Cross']['ci']]]==[10.08,7.44,12.81]
    assert result['coverage']['E']['distinct']==156
    assert result['coverage']['E']['missing']==[0,0]
    source=pools.read()[1]
    for j,g in enumerate(('GLM','DeepSeek')):
        item=cols['S_M-S_E'][g]
        assert item['delta']==2*cols['S_E-B'][g]['delta']
        assert item['wtl']==[[16,7,1],[20,4,0]][j]
        assert cols['P_M-P_E'][g]['right']-item['right']==1
        assert cols['S_C-S_F'][g]['delta']==0
        assert cols['S_C-S_Ek'][g]['delta']==[9,10.5][j]
        assert cols['S_C-S_Ek'][g]['ci']==[[5,13.5],[6.5,14.5]][j]
        assert result['k']=={1:2,2:2,3:20} and result['coverage']['Ek']['slots']==66
        assert cols['strict S_M-S_E'][g]['delta']==[13,18][j]
        for i,k,score in [(17,7,1),(22,9,1.5)]:
            base=scored[i]
            assert len(base['draws'])==k
            assert max(sum(t[j])/2 for t in base['scores'])==score
        trip=source[17]
        first,second=(q['delivery'] for q in trip['profiles'])
        full=trip['scores'][first['full']][j]
        compiled=trip['scores'][second['compiled']][j]
        assert compiled==[1,2] and full==[2,0]
        assert max(sum(t[j]) for t in trip['scores'])==3
        assert (full[0]+compiled[1])/2==2
    return result


def control_table(data):
    panels=data['contrasts']
    lines=[r'\par\medskip\noindent\begin{minipage}{\linewidth}',
           r'\centering\small\setlength{\tabcolsep}{1pt}',
           r'\begin{tabular*}{\linewidth}{@{\extracolsep{\fill}}lrr@{}}',
           r'\toprule',
           r'Shared score & GLM & DeepSeek\\',
           r'\midrule']
    for key,label in [('S_M-S_E','Pooled'),('S_C-S_E3','Compiled'),('S_F-S_E3','Full')]:
        cells=[label]
        for g in ('GLM','DeepSeek'):
            entry=panels[key][g]
            d=entry['delta']
            a,b=entry['ci']
            cells.append(f'{d:+g} $[{a:g}, {b:g}]$')
        lines.append(' & '.join(cells)+r'\\')
    lines.extend([r'\bottomrule',r'\end{tabular*}',
        r'\captionof{table}{Difference from repeated Empty in best shared score, out of 48. Pooled matches writer requests per question. Compiled and Full each use three slots including Empty. Brackets give paired 95\% intervals.}',
        r'\label{tab:nohistory}',r'\end{minipage}\par\smallskip'])
    return '\n'.join(lines)+'\n'


def figure(tables,control):
    import assignment
    panel = tables['graded']
    fixed = assignment.check()['advice']
    rows = []
    for arm, label in [('empty',r'Empty $B$'), ('full','Full'), ('prior','Prior Drive'),
                       ('records','Records'), ('compiled',r'\textbf{Compiled}')]:
        line = [label]
        for grader in ('GLM','DeepSeek'):
            t = panel[grader]
            if arm == 'empty':
                a = share = t['common']['B']
            else:
                a = t['arms'][arm]['A']
                swap = t['arms'][arm]['swapped']
                share = (a + swap)/2
                assert [share, a, swap] == [fixed[grader][arm][k] for k in ('R','A','X')]
            assert 0 <= share <= a <= 48
            line.extend([f'{share:g}', r'\stages{%d}{%d}' % (round(4*share),round(4*(a-share))),f'{a:g}'])
        rows.append(' & '.join(line) + r'\\')
    rows.append(r'\midrule')
    for arm, label in [('E',r'Repeat $S_0$'), ('S',r'Shared $S$'), ('P',r'Separate $P$')]:
        line = [label]
        for grader in ('GLM','DeepSeek'):
            v = (control['contrasts']['S_M-S_E'][grader]['right']
                 if arm=='E' else panel[grader]['common'][arm])
            line.extend(['', r'\ceilingbar{%s}{%d}' % ('graybar' if arm=='E' else 'orangebar',4*v), f'{v:g}'])
        rows.append(' & '.join(line) + r'\\')
    return r"""\begin{figure}[t]
\centering\small
\definecolor{permuted}{RGB}{104,169,193}
\definecolor{assigned}{RGB}{23,66,110}
\definecolor{orangebar}{RGB}{173,78,30}
\definecolor{graybar}{RGB}{95,108,119}
\definecolor{track}{RGB}{235,240,244}
\newcommand{\trackbar}{\rlap{\textcolor{track}{\rule{34pt}{5.5pt}}}}
\newcommand{\stages}[2]{\makebox[34pt][l]{\trackbar\textcolor{permuted}{\rule{\dimexpr 34pt*#1/192\relax}{5.5pt}}\textcolor{assigned}{\rule{\dimexpr 34pt*#2/192\relax}{5.5pt}}}}
\newcommand{\ceilingbar}[2]{\makebox[34pt][l]{\trackbar\textcolor{#1}{\rule{\dimexpr 34pt*#2/192\relax}{5.5pt}}}}
\setlength{\tabcolsep}{1pt}
\renewcommand{\arraystretch}{1.1}
\begin{tabular*}{\linewidth}{@{\extracolsep{\fill}}lrrr@{\hspace{7pt}}rrr@{}}
\toprule
 & \multicolumn{3}{c}{GLM} & \multicolumn{3}{c}{DeepSeek}\\
\cmidrule(lr){2-4}\cmidrule(lr){5-7}
Input & $R$ & & $A$ & $R$ & & $A$\\
\midrule
""" + '\n'.join(rows) + r"""
\bottomrule
\end{tabular*}
\caption{Suitability over 24 pairs, out of 48. Top, light blue gives the expectation under random sharing ($R$). Dark blue adds the gain from matching drafts to recipients, reaching actual delivery ($A$). Bottom, best scores in hindsight at matched writer budgets for repeated Empty (gray) and the four policies plus Empty (orange).}
\label{fig:paired}
\end{figure}
"""


def verify(save=False):
    t, robust, exchange = compute()
    graphic = ROOT/'figures/paired.tex'
    control=no_history()
    ref=ROOT/'figures/repeat.tex'
    if save:
        graphic.write_bytes(figure(t,control).encode())
        ref.write_bytes(control_table(control).encode())
    assert graphic.read_text(encoding='utf8') == figure(t,control)
    assert ref.read_text(encoding='utf8') == control_table(control)
    return t, robust, exchange


if __name__ == '__main__':
    t, robust, exchange = verify('--write' in sys.argv)
    print('Confirmed 26 score labels, fixed assignments, 6 no-history contrasts, paired scores and intervals.')
    print(json.dumps(robust, indent=1))
    print(json.dumps(exchange['graded']['mean'], indent=1))
