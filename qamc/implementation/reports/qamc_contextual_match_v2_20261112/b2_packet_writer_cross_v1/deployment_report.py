"""Public aggregates for the deployed candidate, with all no-change tasks kept paired."""
import json
from collections import Counter
from pathlib import Path

HERE=Path(__file__).resolve().parent
root=HERE.parents[2]/'runs'/HERE.parent.name
run=root/(HERE.name+'_deployment')
read=lambda p:json.loads(p.read_bytes())
cards=read(root/'b2_direct_packet_v1/private/FROZEN.json')['cards']
settled=read(run/'private/SETTLED.json')
scores=settled['scores']
assert len(scores)==151 and settled['freeze']==read(HERE/'DEPLOYMENT_REGISTRATION.json')['freeze']
tracks=('DetailedJudge','Figure14Judge')
arms=('base','candidate')
def score(u,a,t):
    return scores[u][a].get(t)
both=[u for u in scores if all(score(u,a,t) is not None for a in arms for t in tracks)]
def tab(us):
    out={'rows':len(us),'positions':sum(cards[u]['positions'] for u in us),'arms':{}}
    for a in arms:
        out['arms'][a]={'both_exact':sum(all(score(u,a,t)['exact'] for t in tracks) for u in us)}
        for t in tracks:
            sums={'match':sum(score(u,a,t)['matched'] for u in us),'exact':sum(score(u,a,t)['exact'] for u in us)}
            for m in ('FM','OPB','UPB','LF','VG'):
                paired=[u for u in us if all(m in score(u,b,t)['metrics'] for b in arms)]
                if paired:
                    sums[m]=[sum(score(u,a,t)['metrics'][m] for u in paired),len(paired)]
            out['arms'][a][t]=sums
    return out
out={'overall':tab(both),'strata':{v:tab([u for u in both if cards[u]['stratum']==v])
                                   for v in sorted({cards[u]['stratum'] for u in scores})}}
out['per_template']={}
changed=set(settled['changed_text'])
for t in tracks:
    us=[u for u in scores if all(score(u,a,t) is not None for a in arms)]
    votes=Counter()
    groups=Counter()
    lo=hi=0
    for u in scores:
        if u in us:
            d=score(u,'candidate',t)['matched']-score(u,'base',t)['matched']
            votes['win' if d>0 else 'loss' if d<0 else 'tie']+=1
            groups[cards[u]['group']]+=d
            lo+=d
            hi+=d
        elif u in changed:
            bound=lambda a:(score(u,a,t)['matched'],)*2 if score(u,a,t) else (0,cards[u]['positions'])
            ca,ba=bound('candidate'),bound('base')
            lo+=ca[0]-ba[1]; hi+=ca[1]-ba[0]
    net=sum(groups.values())
    out['per_template'][t]={'rows':len(us),'positions':sum(cards[u]['positions'] for u in us),
         'position_match':{a:sum(score(u,a,t)['matched'] for u in us) for a in arms},
         'wins_losses_ties':votes,'all_assigned_net_bounds':[lo,hi],
         'omit_one_group_range':[min(net-v for v in groups.values()),max(net-v for v in groups.values())]}
out['changed_text']=len(changed)
out['new_requests']={}
for stage in ('Writer',*tracks):
    states=Counter()
    tokens=0
    unknown=0
    for p in (run/stage/'visible').glob('*/record.json'):
        r=read(p); states[r['status']]+=1
        value=(r.get('usage') or {}).get('total_tokens')
        if value is None: unknown+=1
        else: tokens+=value
    out['new_requests'][stage]={'states':states,'tokens':tokens,'unknown_usage':unknown}
# Match all historical references by the validated sorted family and full-input grouping.
ref=read(HERE.parent/'b2_same_task_delivery_v1/PAIRED_ROWS.json')
families,inputs,records={},{},{}
for (u,c),r in zip(sorted((u,cards[u]) for u in scores),ref,strict=True):
    task=json.dumps(c['task'],sort_keys=True); full=json.dumps([c['task'],c['sources']],sort_keys=True)
    assert (families.setdefault(task,len(families)+1),inputs.setdefault(full,len(inputs)+1),c['stratum'],c['positions'])==(r['family'],r['input_group'],r['stratum'],r['positions'])
    for i,t in enumerate(tracks):
        v=score(u,'base',t)
        assert (v['matched'] if v else None)==r['scores']['CONSENSUS_EMPTY_NATIVE'][i]
    records[u]=r['scores']
baselines=('RPR_PAPER_FULL','RELEASED_MEMADAPTER','DIET_COUNT')
joint=[u for u in both if all(None not in records[u][a] for a in baselines)]
out['league']={'rows':len(joint),'positions':sum(cards[u]['positions'] for u in joint),
              'deployed':tab(joint),'references':{a:[sum(records[u][a][i] for u in joint) for i in range(2)] for a in baselines}}
pairs=[(u,v) for u in scores for v in scores if cards[u]['stratum']=='all_A'
       and cards[v]['stratum']!='all_A' and cards[u]['task']==cards[v]['task']
       and cards[u]['sources']!=cards[v]['sources']]
assert len(pairs)==114
def pair_report(ps):
    return {'pairs':len(ps),'groups':len({cards[u]['group'] for u,v in ps}),
            'joint':{a:sum(all(score(u,a,t)['exact'] for u in p for t in tracks) for p in ps) for a in arms}}
paired=[p for p in pairs if all(u in both for u in p)]
out['same_task_different_history']={'all_assigned':len(pairs),'common':pair_report(paired),
    'by_second_history':{k:pair_report([p for p in paired if cards[p[1]]['stratum']==k])
                         for k in ('B_only','contains_C')}}
changes={}
for p in paired:
    before,after=[tuple(all(score(u,a,t)['exact'] for t in tracks) for u in p) for a in arms]
    if all(before)==all(after):
        continue
    key='win' if all(after) else 'loss'
    changes.setdefault(key,[]).append((p,before,after))
out['pair_transitions']={k:{'pairs':len(v),'distinct_positive_rows':len({p[1] for p,b,c in v}),
    'groups':len({cards[p[0]]['group'] for p,b,c in v}),'all_A_side_changed':sum(b[0]!=c[0] for p,b,c in v)}
    for k,v in changes.items()}
print(json.dumps(out,indent=2,ensure_ascii=False))
