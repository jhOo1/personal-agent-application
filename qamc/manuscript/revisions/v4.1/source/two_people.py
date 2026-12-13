"""Rebuild the personal-gain figure and verify recipient comparisons offline."""
import json
from itertools import product
from pathlib import Path
from math import isclose
import runpy

import benefit
import score as menus

ROOT = Path(__file__).resolve().parent


def beat_shared(base, first, second):
    """The fixed allocation must beat sharing each draft, including Empty."""
    own = first[0] + second[1]
    return own - max(map(sum, (base, first, second)))


def rule():
    for a, b, c, d, e, f in product(range(3), repeat=6):
        margin = beat_shared((e,f), (a,b), (c,d))
        assert margin == min(a-c,d-b,a+d-e-f)
        if margin > 0:
            assert a+d > b+c
    for state, records in menus.load():
        fixed = shared = improves = both = own = base_total = 0
        for r in records:
            def score(y):
                return tuple(int(y==t) for t in r['gold'])
            base = score(r['choices']['empty'][0])
            left, right = (score(t) for t in r['choices']['compiled'])
            base_total += sum(base)
            own += left[0]+right[1]
            shared += max(map(sum,(base,left,right)))
            fixed += beat_shared(base,left,right)>0
            both += any(min(x-y for x,y in zip(t,base))>0 for t in (left,right))
            improves += any('benefit' in benefit._events([base]*2,[t]*2) for t in (left,right))
        assert (base_total, own, shared, improves, both) == {
            'unique':(18,31,32,7,7),'tied':(9,28,15,6,0)}[state]
        yield state, fixed


def blocks():
    original = benefit.original()
    one = original['three_slots']
    paired = original['physical']
    assert paired['repeat_requests_including_empty'] == paired['compiled_requests_including_empty'] == 66
    assert one['compiled_vs_repeat'] == paired['compiled_vs_repeat']
    x = one['compiled_vs_repeat']
    assert (x['wins'],x['losses'],x['ties']) == (10,0,14)
    assert isclose(x['p'],.001953125) and x['ci95']==[5,15]
    c = one['arms']['compiled']
    assert [c['drafts'][s] for s in ('gain','benefit','harm','dispute','both')]==[23,14,3,6,0]
    assert [c['questions'][s] for s in ('benefit','no_zero','beat_swap','beat_shared')]==[11,7,16,5]
    assert len(set(c['indices']['benefit']) & set(c['indices']['beat_shared'])) == 3
    import pools
    gains = [0, 0]
    for row in pools.read()[1]:
        for i, p in enumerate(row['profiles']):
            base = row['scores'][p['delivery']['empty']]
            answer = row['scores'][p['delivery']['compiled']]
            for k, target in enumerate((i, 1-i)):
                gains[k] += all(a[target] > b[target] for a,b in zip(answer, base))
    assert gains == [23,0]
    return one


def two_requests():
    from pools import read
    old = read()[1]
    labels = [
        (12, "Hangzhou", ["Lawn at Tianmuli", "Lakeside boardwalk", "Atrium at Tianmuli"]),
        (14, "Wedding", ["A range of gifts", "In-stock cookware", "Engraved cups"]),
    ]
    rows = []
    anchors = []
    for k, (q, name, titles) in enumerate(labels):
        if k:
            rows.append(r'\midrule')
        a,b = [p['delivery'] for p in old[q]['profiles']]
        assert a['empty']==b['empty']
        for i, t in enumerate([a['empty'],a['compiled'],b['compiled']]):
            first, second = old[q]['scores'][t]
            assert first == second
            anchors.append(tuple(first))
            row = [name if not i else '', f'$d_{i}$', titles[i]]
            for person, value in enumerate(first, 1):
                mark = ('0', '0.5', '1')[value]
                if not k and i==2:
                    mark = r'\textcolor{common}{\textbf{' + mark + '}}'
                if k and i==person:
                    mark = r'\textcolor{separate}{\textbf{' + mark + '}}'
                row.append(mark)
            rows.append(" & ".join(row) + r'\\')
    assert anchors == [(2,0),(2,0),(2,2),(1,1),(2,1),(1,2)]
    return rows


def figure(columns):
    header = r"""\begin{figure*}[t]
\centering\small
\definecolor{common}{RGB}{28,95,139}
\definecolor{separate}{RGB}{167,71,26}
\definecolor{swap}{RGB}{76,83,97}
\definecolor{back}{RGB}{230,236,241}
\newcommand{\freq}[2]{\makebox[15pt][l]{\rlap{\textcolor{back}{\rule{15pt}{5.5pt}}}\textcolor{#1}{\rule{\dimexpr 15pt*#2/24\relax}{5.5pt}}}\,\makebox[10pt][r]{#2}}
\setlength{\tabcolsep}{1pt}
\begin{minipage}[t]{.46\textwidth}
\textbf{(a) Who can use a draft?}\par\smallskip
\renewcommand{\arraystretch}{1.07}
\begin{tabular*}{\linewidth}{@{\extracolsep{\fill}}lllr@{\hspace{6pt}}r@{}}
\toprule
Task & Draft & Draft detail & User 1 & User 2\\
\midrule"""
    separator = r"""\bottomrule
\end{tabular*}
\end{minipage}\hfill
\begin{minipage}[t]{.52\textwidth}
\textbf{(b) How often does each test pass?}\par\smallskip
\renewcommand{\arraystretch}{1.19}"""
    lines = [header, *two_requests(), separator,
             r'\begin{tabular*}{\linewidth}{@{\extracolsep{\fill}}l' + 'rrr'*len(columns) + '@{}}',
             r'\toprule', ' & '+' & '.join(r'\multicolumn{3}{c}{'+name+'}' for name in columns)+r'\\',
             ''.join(r'\cmidrule(lr){'+str(k*3+2)+'-'+str(k*3+4)+'}' for k in range(len(columns))),
             'Input'+r' & \textcolor{common}{Gain} & \textcolor{swap}{Swap} & \textcolor{separate}{Split}'*len(columns)+r'\\',
             r'\midrule']
    for arm,label in [('repeat','Repeat'),('full','Full'),('prior','Prior Drive'),
                      ('records','Records'),('compiled',r'\textbf{Compiled}')]:
        cells = [label]
        for block in columns.values():
            result=block['arms'][arm]['questions']
            cells.append(r'\freq{common}{%d}' % result['benefit'])
            cells.append(r'\freq{swap}{%d}' % result['beat_swap'] if arm!='repeat'
                         else r'\multicolumn{1}{c}{\textemdash}')
            cells.append(r'\freq{separate}{%d}' % result['beat_shared'] if arm!='repeat'
                         else r'\multicolumn{1}{c}{\textemdash}')
        lines.append(' & '.join(cells)+r'\\')
    lines += [r'\bottomrule',r'\end{tabular*}',r'\end{minipage}',
              r"""\caption{One answer or two? (a) Both graders give these scores to the complete drafts. $d_0$ uses no history and $d_i$ uses Compiled for person $i$. (b) Counts out of 24 questions per study. \textcolor{common}{Gain} credits a draft that helps one person without lowering the other's score relative to $d_0$. The intended pair must beat the exchanged drafts for \textcolor{swap}{Swap} and every shared choice for \textcolor{separate}{Split}. Both graders must agree. Repeat has no assigned recipients.}""",
              r'\label{fig:personal}',r'\end{figure*}']
    return '\n'.join(lines)+'\n'


def replication():
    d = ROOT / 'paired_confirm'
    sample = json.loads((d/'sample.json').read_bytes())
    original = json.loads((ROOT/'paired_advice/MANIFEST.json').read_bytes())
    assert sample['preceding_block'] == original['digest']
    assert len(set(sample['ids']) | set(original['ids'])) == 48
    verify_results = runpy.run_path(str(d/'results.py'))['verify']
    results = verify_results(d/'grades.json')
    assert results == json.loads((d/'results.json').read_bytes())
    assert results['grading']['texts'] == 203
    bound = runpy.run_path(str(d/'bounds.py'))['summarize']
    assert bound(json.loads((d/'grades.json').read_bytes())) == json.loads((d/'bounds.json').read_bytes())
    return results


def verify(write=False):
    assert dict(rule()) == dict(tied=13, unique=0)
    early, new = blocks(), replication()
    plot = figure({'First study':early, 'Replication':new})
    target = ROOT / 'figures/personal.tex'
    if write:
        target.write_bytes(plot.encode())
    assert target.read_text(encoding='utf8') == plot
    return new


if __name__ == '__main__':
    import argparse
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--write', action='store_true', help='Rebuild figures/personal.tex')
    res = verify(cli.parse_args().write)
    print('Primary prespecified contrast', res['primary'])
