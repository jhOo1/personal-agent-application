"""Produce the four-profile control panels from response-level outcomes."""
from pathlib import Path
import json
import cross_summary as cs
import plan_analysis as pa

HERE=Path(__file__).resolve().parent
NAMES={'empty':'Empty','raw':'Full','prior':'Prior Drive','compiled':'Compiled',
       'original':'Original','records':'Records only','uses':'Uses only',
       'joint':'Joint','bare':'No uses'}


def row(cells,best=False):
    return (r'\rowcolor{ours}' if best else '')+' & '.join(map(str,cells))+r'\\'


def plan_table(data):
    header=r"""\begin{table*}[!tp]
\centering\small
\begin{tabular*}{\textwidth}{@{\extracolsep{\fill}}llrrrrrrr@{}}
\toprule
& & & \multicolumn{3}{c}{GLM-5.3-Flash} & \multicolumn{3}{c}{DeepSeek-Flash}\\
\cmidrule(lr){4-6}\cmidrule(l){7-9}
Plan & Input & Chars & Exact & Suitable & C suitable & Exact & Suitable & C suitable\\
\midrule"""
    lines=[header]
    groups=[data['judges'][j]['plans'] for j in pa.JUDGES]
    for pref,kind in (('null_','Absent'),('','Present')):
        if not pref:
            lines.append(r'\midrule')
        for i,k in enumerate(pa.KEYS):
            arms=[g['arms'][pref+k] for g in groups]
            cells=[kind if i==0 else '',NAMES[k],round(arms[0]['mean_chars'])]
            for a in arms:
                assert a['n']==80
                for e in (a['use'],a['suitable'],a['suitable']['by_role']['C']):
                    cells.append(f"{e['hits']}/{e['valid']}")
            lines.append(row(cells,k=='compiled'))
    lines.append(r"""\bottomrule
\end{tabular*}
\caption{The same writing prompt on 80 profiles with and without a task plan. Chars is mean response length in characters. Counts show successes over available judgments. C restricts suitability to the 20 profiles with one Drive and three Ignore records.}
\label{tab:plans}
\end{table*}""")
    return '\n'.join(lines)


def crossing(data):
    lines=[r"""\begin{table*}[!tp]
\centering\small
\begin{tabular*}{\textwidth}{@{\extracolsep{\fill}}llrrrrrrrrrr@{}}
\toprule
& & \multicolumn{5}{c}{GLM-5.3-Flash} & \multicolumn{5}{c}{DeepSeek-Flash}\\
\cmidrule(lr){3-7}\cmidrule(l){8-12}
Records & Uses & Extra & S & D & Exact & Suit. & Extra & S & D & Exact & Suit.\\
\midrule"""]
    groups=[cs.panel(data,j)[0] for j in cs.JUDGES]
    for k,pair in zip(cs.CONDITIONS,[('All','All'),('All','Kept'),('Kept','All'),
                                    ('Kept','Kept'),('Kept','None')]):
        cells=list(pair)
        for g in groups:
            for f in ('removed','support','drive','whole','suitable'):
                cells.append('%d/%d'%g[k][f])
        if k=='bare':
            lines.append(r'\midrule')
        lines.append(row(cells,k=='joint'))
    lines.append(r"""\bottomrule
\end{tabular*}
\caption{All 13 profiles where projection removed a source. All refers to the original proposal and Kept to its restriction. Extra counts expressions of the Ignore records targeted for withdrawal. S and D count expressed Support and Drive items. Exact and Suit.\ count whole answers under each rubric. Denominators count graded items or answers.}
\label{tab:cross}
\end{table*}""")
    return '\n'.join(lines)


def ceiling(tasks, arms):
    """Best total correct if every identical input must use one answer."""
    from collections import Counter, defaultdict
    groups = defaultdict(Counter)
    for (_, gold), a in zip(tasks, arms):
        assert a['request']
        groups[a['request']][gold['winner']] += 1
    return sum(max(counts.values()) for counts in groups.values())


def tie_table(folder):
    from menus import verify,digest
    tasks=verify()
    result=json.loads((folder/'tie_full.json').read_bytes())
    assert result['writer']=='qwen3.8-flash-next'
    rows=result['rows']
    assert len(rows)==len(tasks)==16
    assert json.loads((folder/'tie_pilot.json').read_bytes())['rows']==rows[:4]
    # Check both projection events with their original pre-selection hashes.
    # The stored proposal contains only the two source IDs used for grounding.
    changed=[]
    for ((task,sources),gold),r in zip(tasks,rows):
        if r['trigger']:
            proposal=[m for m,role in zip(sources,gold['roles'])
                      if role in ('secondary','required')]
            ids=[m['memory_id'] for m in proposal]
            assert len(proposal)==2 and r['pre']==digest((proposal,{'grounding':ids}))
            assert r['arms']['compiled']['roles']==['required']
            changed.append((r['item'],r['side'],r['arms']['compiled']['correct']))
    assert changed==[(0,0,False),(3,0,True)]
    assert sum('secondary' in r['arms']['compiled']['roles'] for r in rows if not r['trigger'])==12
    controls=('empty','full','prior','stripped','compiled','deployed')
    names=['Empty','Full','Prior Drive','Kept records alone','Compiled','Deployed']
    lines=[r"""\begin{table*}[!tp]
\centering\small
\begin{tabular*}{\textwidth}{@{\extracolsep{\fill}}lrrrrrr@{}}
\toprule
Writer & Visible /16 & Same /8 & Ceiling /16 & Correct /16 & Gap /16 & Both /8\\
\midrule"""]
    for k,name in zip(controls,names):
        if k == 'stripped':
            from paired_summary import choices
            wide = json.loads((folder/'tie_both.json').read_bytes())
            hits, pairs = choices(folder/'tie_both.json', folder/'tie_full.json')
            cap = ceiling(tasks, wide)
            assert hits == cap == 16 and pairs == 8
            lines.append(row(['Prior Drive + Support', 16, 0, cap, hits, cap-hits, pairs]))
        if k=='deployed':
            lines.append(r'\midrule')
        arms=[r['arms'][k] for r in rows]
        assert sum(bool(x['answer']) for x in arms[:4])>=3
        for (public,gold),r,a in zip(tasks,rows,arms):
            assert r['public']==digest(public)
            assert (r['item'],r['side'])==(gold['item'],gold['side'])
            assert a['correct']==(a['choice']==gold['winner'])
            assert a['violation']==bool(a['choice'] is not None and not gold['offers'][a['choice']][0])
            assert a['roles']==[gold['roles'][int(i[1:])] for i in a['visible'] or []]
        counts=result['summary']['arms'][k]
        same=both=0
        for a,b in zip(arms[::2],arms[1::2]):
            if a['request'] and a['request']==b['request']:
                assert a['answer']==b['answer'] and a['choice']==b['choice']
                same+=1
            both+=int(a['correct'] and b['correct'])
        values=[sum('secondary' in a['roles'] for a in arms),same,
                sum(a['choice'] is None for a in arms),sum(a['violation'] for a in arms),
                sum(a['correct'] for a in arms),both]
        assert values==[counts[f] for f in ('secondary_visible','same_request','invalid','violations','correct','both')]
        assert same+both<=8
        cap = ceiling(tasks, arms)
        assert cap == 16 - same and cap >= values[4]
        assert values[2] == 0 and values[3] == (6 if k=='empty' else 0)
        lines.append(row([name, values[0], same, cap, values[4], cap-values[4], both], k=='compiled'))
    lines.append(r"""\bottomrule
\end{tabular*}
\caption{Objective choices under a price tie. Visible counts profiles that expose the secondary preference. Same counts pairs with identical writer inputs. The ceiling is the maximum number correct with one answer per distinct input. Gap counts the remaining errors below that ceiling. Both requires two correct choices. All choices parsed. Only Empty violates hard constraints (six times).}
\label{tab:tie}
\end{table*}""")
    return '\n'.join(lines)


def generate(folder=HERE):
    plans=pa.analyze(folder)
    return {'plan_panel.tex':plan_table(plans),'cross_panel.tex':crossing(cs.read(folder)),
            'tie_panel.tex':tie_table(folder)}


def check(folder=HERE):
    for name,value in generate(folder).items():
        assert (folder/name).read_text(encoding='utf8').strip()==value.strip(),name
    print('Plans, source/usage crossings and objective paired choices verified.')


if __name__=='__main__':
    for name,value in generate().items():
        (HERE/name).write_text(value+'\n',encoding='utf8',newline='\n')
