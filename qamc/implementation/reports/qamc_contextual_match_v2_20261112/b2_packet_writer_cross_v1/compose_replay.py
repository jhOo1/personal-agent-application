"""Verify composed requests and reuse exact, history-specific development scores."""
from collections import Counter
from pathlib import Path
import json
import sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'b2_fixed_answer_siblings_v1'))
import completion as prior
old=prior.old
sys.path.insert(0,str(HERE.parent/'b2_packet_state_policy_v1'))
from composed_terminal import generate_composed
from compact_terminal import generate_candidate
from wide_development import ROOT,READ,sha


def replay():
    frozen,data=old.main(completion=prior.capture)
    assert frozen==READ(prior.PIN)
    pairs,cards,answers,wires,marks,_=data
    F,Q=prior.ARM,old.Q
    for u,t,donor,h in frozen['aliases']:
        marks[u,F,t]=old.grade(old.stage_file(prior.RUN,t,donor,F,h),cards[u],answers[u,F],t,frozen['service'],cards)
    deploy=ROOT/(HERE.name+'_deployment')
    pin=READ(deploy/'private/FROZEN.json')
    done=READ(deploy/'private/SETTLED.json')
    assert sha(pin)==done['freeze']==READ(HERE/'DEPLOYMENT_REGISTRATION.json')['freeze']
    altered={u:h for u,a,h in pin['grid']}
    panel=READ(ROOT/'b2_direct_packet_v1/private/FROZEN.json')['cards']
    cache=READ(ROOT/'b2_full_release_evaluation_v1/private/candidate_cache.json')
    assert sha(cache)==READ(HERE.parent/'b2_full_release_evaluation_v1/REGISTRATION.json')['development_cache']
    cutoff={}
    verified=Counter()
    targets={u for p in pairs for u in p}
    for u,card in panel.items():
        if card['domain']=='RPEval' and u not in targets:
            continue
        records={}
        for tag,path in cache[u]['draws']['1'].items():
            if tag.startswith('grade/'):
                continue
            p=old.REPO/path
            wire=READ(p.with_name('request.json'))
            r=READ(p)
            assert sha(wire)==r['request_sha256'] and r['reference_config_sha256']==pin['service']
            records[tag]=(wire,{'status':r['status'],'answer':READ(p.with_name('response.json'))['answer'] if r['status']=='OK' else None})
        # Callbacks enforce equality of the full physical request even on closed paths.
        def callback(stage,w):
            h=sha(w)
            if stage in records and w==records[stage][0]:
                return records[stage][1]
            if stage=='Writer' and u in altered and h==altered[u]:
                p=(old.REPO/pin['refs'][h] if h in pin['refs'] else old.stage_file(deploy,'Writer',u,'DEPLOY',h))
                status,raw=old.receipt(p,w,pin['service'],panel)
                return {'status':status,'answer':raw}
            assert stage=='Writer' and u in targets and h==wires[u,F]
            return {'status':'OK','answer':answers[u,F]}
        compact=generate_candidate(card['task'],card['sources'],callback)
        joined=generate_composed(card['task'],card['sources'],callback)
        verified[card['domain']]+=1
        if joined['action']=='QUERY_ONLY':
            assert u in targets and joined['answer']==answers[u,F]
            cutoff[u]=True
        else:
            assert compact==joined
            if u in targets:
                cutoff[u]=False
        if u not in targets:
            assert u not in altered
    ref=READ(HERE.parent/'b2_same_task_delivery_v1/PAIRED_ROWS.json')
    families,inputs={},{}
    for (u,c),r in zip(sorted(cards.items()),ref,strict=True):
        assert (families.setdefault(sha(c['task']),len(families)+1),inputs.setdefault(sha([c['task'],c['sources']]),len(inputs)+1),
                c['stratum'],c['positions'])==(r['family'],r['input_group'],r['stratum'],r['positions'])
        if u not in targets:
            continue
        for i,t in enumerate(old.TRACKS):
            for a in ('RPR_PAPER_FULL','RELEASED_MEMADAPTER','DIET_COUNT'):
                val=r['scores'][a][i]
                marks[u,a,t]=(val,c['positions']) if val is not None else None
            val=done['scores'][u]['candidate'].get(t)
            marks[u,'COMPACT',t]=(val['matched'],c['positions']) if val else None
            marks[u,'C_FIRST',t]=marks.get((u,F if cutoff[u] else Q,t))
            marks[u,'COMPOSED',t]=marks.get((u,F if cutoff[u] else 'COMPACT',t))
    def report(arms):
        valid=[p for p in pairs if all(marks.get((u,a,t)) is not None for u in p for a in arms for t in old.TRACKS)]
        rows={u for p in valid for u in p}
        def joint(p,a,missing=False):
            tests=[marks.get((u,a,t)) for u in p for t in old.TRACKS]
            return all(missing if x is None else x[0]==x[1] for x in tests)
        return {'pairs':len(valid),'rows':len(rows),'positions':sum(cards[u]['positions'] for u in rows),
                'groups':len({cards[u]['group'] for u in rows}),
                'n_by_history':dict(Counter(cards[v]['stratum'] for _,v in valid)),
                'outcomes':{a:{'joint':sum(joint(p,a) for p in valid),'whole_allocated_bounds':[sum(joint(p,a,m) for p in pairs) for m in (False,True)],
                      'match':[sum(marks[u,a,t][0] for u in rows) for t in old.TRACKS],
                      'by_history':{k:sum(joint(p,a) for p in valid if cards[p[1]]['stratum']==k) for k in ('B_only','contains_C')}}
                     for a in arms}}
    arms=(Q,F,'C_FIRST','COMPACT','COMPOSED')
    return {'registration':sha((HERE/'COMPOSITION_PROTOCOL.md').read_bytes()),'normal_entry_verified':dict(verified),'new_requests':0,
            'pair_allocations':len(pairs),'query_only_decisions':sum(cutoff.values()),
            'primary':report(arms),'league':report((*arms,'RPR_PAPER_FULL','RELEASED_MEMADAPTER','DIET_COUNT'))}

if __name__=='__main__':
    print(json.dumps(replay(),indent=2,ensure_ascii=False))
