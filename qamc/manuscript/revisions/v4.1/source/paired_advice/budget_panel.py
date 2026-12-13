"""Offline checks for the five-slot follow-up using the same first-batch judgments."""
from pathlib import Path
import argparse
import json

import equal_budget
import paired_choices
import pools

HERE=Path(__file__).resolve().parent


def check():
    data=json.loads((HERE/'ledger.json').read_bytes())
    old=pools.read()[1]
    assert len(old)==len(data)==24
    for question,previous in zip(data,old):
        for i,p in enumerate(previous['profiles']):
            for arm in ('empty','compiled','full'):
                x=p['delivery'][arm]
                y=question['profiles'][i]['delivery'][arm]
                assert previous['scores'][x]==question['scores'][y]
    t=equal_budget.report(data)
    base=pools.evaluate(old)['graded']
    for arm in ('compiled','full'):
        for j in ('GLM','DeepSeek'):
            for k in ('S','P'):
                assert base[j][arm][k]==t[arm][j]['base'][k]
            for name in ('repeat','mix'):
                assert t['coverage']['pools'][arm][name]['slots']==120
                assert t[arm][j][name]['P']>=t[arm][j]['base']['P']
                assert t[arm][j][name]['S']>=t[arm][j]['base']['S']
    starts = [('compiled',), ('full',)]
    arms = [starts[0], *paired_choices.EXPANSIONS[:2], starts[1], *paired_choices.EXPANSIONS[2:]]
    passes = [{i for i,q in enumerate(data) if paired_choices.compare(q,k)['both']} for k in arms]
    assert (len(passes[0]-passes[1]), len(passes[1]-passes[0]))==(3,2)
    t['separate'] = [len(ids) for ids in passes]
    assert t['separate']==[5,4,8,7,7,6]
    return t


def table(t):
    decisions=iter(t['separate'])
    lines=[r'\par\smallskip\noindent\begin{minipage}{\linewidth}',
           r'\centering\small\setlength{\tabcolsep}{1.2pt}',
           r'\begin{tabular*}{\linewidth}{@{\extracolsep{\fill}}llrrrrr@{}}',
           r'\toprule',
           r'& & \multicolumn{2}{c}{GLM} & \multicolumn{2}{c}{DeepSeek} & \\',
           r'\cmidrule(lr){3-4}\cmidrule(lr){5-6}',
           r'Start & Add & $S$ & $P$ & $S$ & $P$ & Split\\']
    for a,name,b in [('compiled','Compiled','Full'),('full','Full','Compiled')]:
        lines.append(r'\midrule')
        for mode,label in [('base','None'),('repeat',name),('mix',b)]:
            vals=[f"{t[a][j][mode][k]:g}" for j in ('GLM','DeepSeek') for k in ('S','P')]
            lines.append(' & '.join([name if mode=='base' else '',label]+vals+[str(next(decisions))])+r'\\')
    lines.extend([r'\bottomrule',r'\end{tabular*}',
                  r'\captionof{table}{Each pool starts with Empty and one draft per person. Add gives each person a second draft. $S$ and $P$ score the same pool out of 48. Split counts questions out of 24 on which one pair beats all shared drafts under both graders (Eq.~\ref{eq:margin}).}',
                  r'\label{tab:expansion}',r'\end{minipage}\par\smallskip'])
    return '\n'.join(lines)+'\n'


def summarize(t):
    print(t['coverage'])
    for k in ('compiled','full'):
        for j in ('GLM','DeepSeek','mean'):
            panel=t[k][j]
            print(k,j,'base,repeat,mix',
                  [[round(panel[m][v],2) for v in ('S','P')]
                   for m in ('base','repeat','mix')],
                  'delta P',round(panel['mix_minus_repeat']['P'],2),
                  list(map(lambda v:round(v,2),panel['mix_minus_repeat']['intervals']['P'])))
            if 'transitions' in panel:
                print('base->repeat and base->mix. shared to separate / separate to shared',
                      [[panel['transitions'][k2][transition]['n']
                        for transition in ('shared_to_separate','separate_to_shared')]
                       for k2 in ('base_to_repeat','base_to_mix')])


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--table',type=Path)
    args=ap.parse_args()
    report=check()
    if args.table:
        args.table.write_bytes(table(report).encode())
    summarize(report)
