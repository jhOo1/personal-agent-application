"""Execute the terminal rule against exact development receipts without network access."""
from collections import Counter
import json
from pathlib import Path
from runpy import run_path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'b2_fixed_answer_siblings_v1'))
import completion as prior
from completion import old, sha, READ
sys.path.insert(0,str(HERE.parent/'b2_packet_state_policy_v1'))
import generate
policy=run_path(str(HERE/'policy.py'))
F,Q,R=prior.ARM,old.Q,'RPR_PAPER_FULL'
T=old.TRACKS


def execute(followup=False):
    frozen,data=old.main(completion=prior.capture)
    old.check(frozen==READ(prior.PIN) and prior.registration(frozen)==READ(prior.REG),'Completion freeze mismatch')
    pairs,cards,answers,wires,marks,jobs=data
    rows=sorted({u for p in pairs for u in p})
    for u,t,donor,h in frozen['aliases']:
        path=old.stage_file(prior.RUN,t,donor,F,h)
        marks[u,F,t]=old.grade(path,cards[u],answers[u,F],t,frozen['service'],cards)
    marks.update(prior.archived_rp(rows,cards,frozen['service']))
    root=prior.ROOT
    panel=READ(root/'b2_direct_packet_v1/private/FROZEN.json')
    catalog=READ(root/'b2_full_release_evaluation_v1/private/candidate_cache.json')
    assert sha(catalog)==READ(HERE.parent/'b2_full_release_evaluation_v1/REGISTRATION.json')['development_cache']
    variants=policy['VARIANTS']
    decide=policy['use_query_writer']
    if followup:
        extension=run_path(str(HERE/'consequence.py'))['use_query_writer']
        variants=(*variants,'REPORTED_EFFECT','DIALOGUE_CONTROL')
        def decide(packet,variant):
            if variant in policy['VARIANTS']:
                return policy['use_query_writer'](packet,variant)
            return extension(packet,variant,policy['use_query_writer'])
    controls=(F,Q,R)
    selections={}
    changed={a:Counter() for a in variants}
    tested=Counter()
    switches={a:Counter() for a in variants}

    for uid,card in panel['cards'].items():
        domain=card['domain']
        if domain=='RPEval' and uid not in rows:
            continue
        tested[domain]+=1
        branch=catalog[uid]
        old.check(branch['input']==sha([card['task'],card['sources']]),'Mismatched development input')
        records={}
        for stage,path in branch['draws']['1'].items():
            if stage.startswith('grade/'):
                continue
            p=old.REPO/path
            wire=READ(p.with_name('request.json'))
            rec=READ(p)
            old.check(sha(wire)==rec['request_sha256'] and rec['reference_config_sha256']==frozen['service'],
                      'Unbound request or foreign service')
            response=READ(p.with_name('response.json'))['answer'] if rec['status']=='OK' else None
            records[stage]=(wire,{'status':rec['status'],'answer':response})

        def request(stage,wire):
            exact,reply=records[stage]
            old.check(wire==exact,'Baseline request changed')
            return reply
        baseline=generate.generate(card['task'],card['sources'],request)
        if domain=='RPEval':
            old.check(baseline['answer']==answers.get((uid,Q)), 'Rendered answer differs from measured endpoint')

        for a in variants:
            def route(stage,wire):
                if stage in records and wire==records[stage][0]:
                    return records[stage][1]
                old.check(stage=='Writer' and domain=='RPEval' and sha(wire)==wires[uid,F],
                          'Replacement needs an unmeasured endpoint')
                return {'status':'OK','answer':answers[uid,F]}
            result=policy['routed_generate'](card['task'],card['sources'],route,a,decide)
            alt=result['action']=='QUERY_ONLY'
            old.check(alt or result==baseline,'Non-switched outputs changed')
            if alt:
                switches[a][domain]+=1
                changed[a][domain]+=result['answer']!=baseline['answer']
            if domain=='RPEval':
                arm=F if alt else Q
                old.check(result['answer']==answers.get((uid,arm)), 'Selected answer differs')
                selections[uid,a]=arm

    def score(u,a,t):
        return marks.get((u,selections.get((u,a),a),t))
    def state(p,a):
        obs=[score(u,a,t) for u in p for t in T]
        return int(all(x is not None and x[0]==x[1] for x in obs)),int(all(x is None or x[0]==x[1] for x in obs))
    arms=(*controls,*variants)
    ps=[p for p in pairs if all(score(u,a,t) is not None for u in p for a in arms for t in T)]
    us=sorted({u for p in ps for u in p})
    def cell(a):
        return {'joint':sum(state(p,a)[0] for p in ps),
                'bounds':[sum(state(p,a)[i] for p in pairs) for i in (0,1)],
                'by_other_history':{k:sum(state(p,a)[0] for p in ps if cards[p[1]]['stratum']==k)
                                    for k in ('B_only','contains_C')},
                'match':{t:sum(score(u,a,t)[0] for u in us) for t in T},
                'vs_query_joint':dict(Counter('win' if state(p,a)>state(p,F) else 'loss' if state(p,a)<state(p,F)
                                             else 'tie' for p in ps)),
                'group_joint_delta':sorted(sum(state(p,a)[0]-state(p,F)[0] for p in ps if cards[p[0]]['group']==g)
                                          for g in {cards[p[0]]['group'] for p in ps})}
    measured={a:cell(a) for a in arms}
    # Diagnostics after the registered comparison. Complete-case ceilings are descriptive.
    diagnostic={}
    for a in variants:
        diffs={}
        for comparator in (F,Q,'PREDICTED_C'):
            if a==comparator:
                continue
            dd={}
            for t in T:
                vals=Counter()
                for u in us:
                    vals[cards[u]['group']]+=score(u,a,t)[0]-score(u,comparator,t)[0]
                total=sum(vals.values())
                dd[t]={'positive_groups':sum(v>0 for v in vals.values()),
                       'negative_groups':sum(v<0 for v in vals.values()),
                       'tied_groups':sum(v==0 for v in vals.values()),
                       'omit_one_group_net_positions':[min(total-v for v in vals.values()),max(total-v for v in vals.values())]}
            diffs[comparator]=dd
        diagnostic[a]=diffs
    feasible=lambda u:any(all(score(u,a,t)[0]==score(u,a,t)[1] for t in T) for a in (F,Q))
    oracle=sum(all(feasible(u) for u in p) for p in ps)
    # Extract one review example in each direction; only aggregate measurements leave the private archive.
    examples={}
    for u in sorted(us,key=lambda uid:sha(['commitment_comparison',uid])):
        arms_pair=('SOURCE_COMMITMENT','PREDICTED_C')
        choices=[selections[u,a] for a in arms_pair]
        if choices!=[F,Q]:
            continue
        wins=[(score(u,F,t)[0]>score(u,Q,t)[0])-(score(u,F,t)[0]<score(u,Q,t)[0]) for t in T]
        if wins not in ([1,1],[-1,-1]):
            continue
        label=('gain' if wins[0]==1 else 'loss')+'_'+cards[u]['stratum']
        if label in examples:
            continue
        ref=catalog[u]['draws']['1']['Writer']
        pkt=json.loads(READ((old.REPO/ref).with_name('request.json'))['messages'][1]['content'])
        examples[label]={'query':cards[u]['task']['query'],'sources':pkt['history'],
                         'predictions':pkt['uses']['influence']['positions'],
                         'answers':{a:answers[u,a] for a in (F,Q)},'marks':{a:[score(u,a,t) for t in T] for a in (F,Q)}}
    dump=prior.ROOT/HERE.name/'private'
    dump.mkdir(parents=True,exist_ok=True,mode=0o700)
    prior.ext.PROBE.freeze(dump/'ILLUSTRATIONS.json',json.loads(json.dumps(examples)))
    check=READ(prior.RESULTS)['external_paired']
    assert all(measured[a]['joint']==check['joint'][a] and all(measured[a]['match'][t]==check['position_match'][t][a]
               for t in T) for a in controls)
    return {'allocated_pairs':len(pairs),'paired':len(ps),'rows':len(us),'positions':sum(cards[u]['positions'] for u in us),
            'executed_tasks':dict(tested),'switches':switches,'changed_answers':changed,'outcomes':measured,
            'paired_endpoint_oracle_joint':oracle,'group_sensitivity':diagnostic,'new_actor_or_judge_calls':0,'original_score_registration':sha(frozen),'policy_sha':sha((HERE/'policy.py').read_bytes())}

if __name__=='__main__':
    print(json.dumps(execute("--followup" in sys.argv[1:]),ensure_ascii=False,indent=2,sort_keys=True))
