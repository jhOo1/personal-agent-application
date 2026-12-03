"""Replay a fixed query-only dispatch against complete development outcome records."""
import json
from pathlib import Path
from collections import Counter
from routing import respond

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]/'runs'/HERE.parent.name
def read(path):
    return json.loads(path.read_bytes())

def load_panel():
    cards=read(ROOT/'b2_direct_packet_v1/private/FROZEN.json')['cards']
    scores=read(ROOT/'b2_packet_writer_cross_v1_deployment/private/SETTLED.json')['scores']
    diet=read(ROOT/'diet_habit_action_expert_v1/private/FROZEN.json')['jobs']
    old=read(HERE.parent/'b2_same_task_delivery_v1/PAIRED_ROWS.json')
    methods=['current','specialist','dispatch']
    grades={}
    families,inputs={},{}
    selected=set()
    for u,c in cards.items():
        def endpoint(t,s):
            assert t==c['task'] and s==c['sources']
            return True
        if respond(c['task'],c['sources'],specialist=endpoint,compact=lambda t,s:False):
            selected.add(u)
    assert set(diet)<=selected<=scores.keys()
    for u,r in zip(sorted(scores),old,strict=True):
        c=cards[u]
        task=json.dumps(c['task'],sort_keys=True)
        full=json.dumps([c['task'],c['sources']],sort_keys=True)
        assert (families.setdefault(task,len(families)+1),inputs.setdefault(full,len(inputs)+1),c['stratum'],c['positions'])==(r['family'],r['input_group'],r['stratum'],r['positions'])
        def values(arm):
            return [v['matched'] if (v:=scores[u][arm].get(t)) else None for t in ('DetailedJudge','Figure14Judge')]
        assert values('base')==r['scores']['CONSENSUS_EMPTY_NATIVE']
        cur=values('candidate')
        sp=r['scores']['DIET_COUNT']
        grades[u]={'current':cur,'specialist':sp,'dispatch':sp if u in selected else cur}
    common={u for u,row in grades.items() if all(None not in row[m] for m in methods)}
    return cards, grades, common, selected, diet

def main():
    cards, grades, common, selected, diet = load_panel()
    uids=sorted(grades)
    methods=list(next(iter(grades.values())))
    families={}
    for u in uids:
        families.setdefault(json.dumps(cards[u]["task"],sort_keys=True),len(families)+1)
    def summary(us):
        return {'tasks':len(us),'positions':sum(cards[u]['positions'] for u in us),
                'match':{m:[sum(grades[u][m][j] for u in us) for j in (0,1)] for m in methods}}
    def exact(u,m):
        return grades[u][m]==[cards[u]['positions']]*2
    pairs=[(u,v) for u in sorted(common) if cards[u]['stratum']=='all_A' for v in sorted(common)
           if cards[v]['stratum']!='all_A' and cards[u]['task']==cards[v]['task'] and cards[u]['sources']!=cards[v]['sources']]
    def pairtab(ps):
        return {'pairs':len(ps),'joint':{m:sum(exact(u,m) and exact(v,m) for u,v in ps) for m in methods}}
    out={'assignments':dict(Counter(c['domain'] for c in cards.values())),'selected':len(selected),
         'original_diet_edits':len(diet),'common':summary(common),'selected_common':summary(common&selected),
         'pairs':pairtab(pairs),'pair_slices':{},'new_requests':0}
    out['strata']={s:summary({u for u in common if cards[u]['stratum']==s}) for s in sorted({cards[u]['stratum'] for u in common})}
    out['task_family_delta']={}
    for u in sorted(common&selected):
        delta=out['task_family_delta'].setdefault(str(families[json.dumps(cards[u]['task'],sort_keys=True)]),[0,0])
        for j in (0,1):
            delta[j]+=grades[u]['dispatch'][j]-grades[u]['current'][j]
    out['all_assigned_delta_bounds']=[]
    for j in (0,1):
        lo=hi=0
        for u in selected:
            c,s=grades[u]['current'][j],grades[u]['specialist'][j]
            n=cards[u]['positions']
            lo+=(s if s is not None else 0)-(c if c is not None else n)
            hi+=(s if s is not None else n)-(c if c is not None else 0)
        out['all_assigned_delta_bounds'].append([lo,hi])
    for name,condition in [('diet_edit',lambda u,v:u in diet or v in diet),
                           ('diet_query_without_edit',lambda u,v:u in selected and u not in diet and v not in diet),
                           ('other_task',lambda u,v:u not in selected)]:
        out['pair_slices'][name]=pairtab([p for p in pairs if condition(*p)])
    assert sum(x['pairs'] for x in out['pair_slices'].values())==len(pairs)
    print(json.dumps(out,indent=2,sort_keys=True))
if __name__=='__main__':
    main()
