"""Reconstruct the fixed-opening comparison and both-user decision table."""
from pathlib import Path
import json

import allocation
import analyze_grid as grid

HERE = Path(__file__).parent
FILES = ('grid.py', 'allocation.py', 'allocation_results.json', 'analyze_grid.py',
         'decisions.json', 'grid_results.json')


def table(rows, report):
    out = [r"""\begin{table*}[!t]
\centering\small
\begin{tabular*}{\textwidth}{@{\extracolsep{\fill}}lrrrrrr@{}}
\toprule
 & \multicolumn{4}{c}{Records visible to the writer} & \multicolumn{2}{c}{Correct choices}\\
\cmidrule(lr){2-5}\cmidrule(l){6-7}
Input & Required & Tie breaker & Both & Other /64 & Profiles /32 & Pairs /16\\
\midrule"""]
    for key, name in zip(grid.ARMS, grid.NAMES):
        a = report['arms'][key]
        seq = [r['arms'][key] for r in rows]
        seen = [r for r in seq if {'required', 'secondary'}.issubset(r['roles'])]
        if key == 'compiled':
            assert len(seen) == sum(r['correct'] for r in seen) == 24
            assert a['correct']-len(seen) == 4
        if key == 'deployed':
            out.append(r'\midrule')
        fields = [a['fact'], a['visible'], len(seen), a['extra'], a['correct'], a['both']]
        row = [name]+[str(x) for x in fields]
        if key in ('full','broad'):
            row[-2:] = [r'\best{'+x+'}' for x in row[-2:]]
        out.append((r'\rowcolor{ours}' if key == 'compiled' else '')+' & '.join(row)+r'\\')
    out.append(r"""\bottomrule
\end{tabular*}
\caption{Choices under a price tie. The first three counts show how many of 32 profiles expose the constraint, the tie breaker or both. Other counts records about different settings. A pair requires both users to receive the correct choice. The first seven rows share a plan and writer. Before projection and Kept records omit use instructions. Deployed runs the original \Q{} path.}
\label{tab:tie}
\end{table*}""")
    return '\n'.join(out)


def verify(folder=HERE):
    repo = folder.parents[2]/'implementation/experiments/scope_grid_v1'
    if (repo/'grid.py').exists():
        for name in FILES:
            assert (repo/name).read_text(encoding='utf8').strip() == (folder/name).read_text(encoding='utf8').strip()
    costs = json.loads((folder/'generation_calls.json').read_bytes())
    assert len(costs) == 35 and all(len(row) == 3 for row in costs)
    assert [sum(row[i]['calls'] for row in costs) for i in range(3)] == [114,105,105]
    assert [sum(row[i]['tokens'] for row in costs) for i in range(3)] == [546938,656119,919502]
    rows = grid.validate(folder/'decisions.json')
    assert len(rows) == 32
    report = grid.compare(folder/'decisions.json')
    assert report == json.loads((folder/'grid_results.json').read_bytes())
    assert report['paired']['prior'][:2] == [9,2]
    assert round(report['paired']['prior'][2],3) == .065
    assert report['correct_flips']['stripped vs before'] == [0,0]
    assert report['correct_flips']['compiled vs stripped'] == [0,1]
    assert (folder/'tie_panel.tex').read_text(encoding='utf8').strip() == table(rows,report)
    dist = allocation.report(folder)
    assert dist == json.loads((folder/'allocation_results.json').read_bytes())
    compare = dist['ABC']['compiled']
    assert [(a['observed'],round(a['mean'],2),round(100*a['fraction'],2)) for a in
            compare['suitable']] == [(54,49.67,.58),(49,43.67,.12)]
    assert [(a['observed'],round(a['mean'],2)) for a in compare['exact']] == [(24,24.67),(28,26)]
    assert all(a['total']==3**17 and a['open']==18 for a in compare['suitable'])
    assert [(a['open'],a['observed']) for a in dist['ABC']['prior']['suitable']] == [(17,53),(17,49)]
    print('Checked all access allocations, 32 profiles under eight policies and Table 8.')


if __name__ == '__main__':
    verify()
