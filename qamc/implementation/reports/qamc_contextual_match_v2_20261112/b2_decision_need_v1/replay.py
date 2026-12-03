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
    league={}
    if followup:
        projected=READ(HERE.parent/'b2_same_task_delivery_v1/PAIRED_ROWS.json')
        task_ids, input_ids = {}, {}
        for (u,c),row in zip(sorted(cards.items()),projected,strict=True):
            family=task_ids.setdefault(sha(c['task']),len(task_ids)+1)
            input_group=input_ids.setdefault(sha([c['task'],c['sources']]),len(input_ids)+1)
            assert (family,input_group,c['stratum'],c['positions'])==(row['family'],row['input_group'],row['stratum'],row['positions'])
            for a in (Q,R,'DIET_COUNT','RELEASED_MEMADAPTER'):
                for t,val in zip(T,row['scores'][a],strict=True):
                    if u not in rows:
                        continue
                    value=(val,c['positions']) if val is not None else None
                    if a in (Q,R):
                        assert marks.get((u,a,t))==value
                    else:
                        marks[u,a,t]=value
        methods=(*arms,'DIET_COUNT','RELEASED_MEMADAPTER')
        cohort=[p for p in pairs if all(score(u,a,t) is not None for u in p for a in methods for t in T)]
        unique=sorted({u for p in cohort for u in p})
        diet='diet_habit_action_expert_v1'
        diet_pin=READ(root/diet/'private/FROZEN.json')
        assert sha(diet_pin)==READ(HERE.parent/diet/'REGISTRATION.json')['registration_sha256']
        samples=READ(root/diet/'private/SETTLED.json')['rows']
        diet_rows={(r['uid'],r['method']):r for r in samples}
        for u in unique:
            for t in T:
                base=marks[u,'DIET_COUNT',t]
                if u in diet_pin['jobs']:
                    for arm in ('COUNT','BASE'):
                        row=diet_rows[u,arm]
                        assert (sha(diet_pin['jobs'][u][arm])==row['actor_request_sha256'] and
                                sha(row['answer'])==row['answer_sha256'])
                        raw=old.SCORE({'positions':cards[u]['positions'],'archive':{t:row['scores'][t]}},'archive',t)
                        value=None if raw is None else (raw['matched'],cards[u]['positions'])
                        if arm=='COUNT':
                            assert value==marks[u,'DIET_COUNT',t]
                        else:
                            base=value
                marks[u,'DIET_BASE',t]=base
        outside=[p for p in cohort if state(p,'DIET_COUNT')[0] and not all(feasible(u) for u in p)]
        inherited=[p for p in outside if not any(u in diet_pin['jobs'] for u in p)]
        diet_audit={'pairs_outside_ceiling':len(outside),'entire_pair_outside_deletion_trigger':len(inherited),
                    'groups_fully_outside_trigger':len({cards[p[0]]['group'] for p in inherited}),
                    'passes_with_no_deletion_on_same_pairs':sum(state(p,'DIET_BASE')[0] for p in outside),
                    'bounds_for_no_deletion_passes_on_outside_pairs':[sum(state(p,'DIET_BASE')[i] for p in outside) for i in (0,1)],
                    'no_deletion_joint_bounds_on_common_cohort':[sum(state(p,'DIET_BASE')[i] for p in cohort) for i in (0,1)]}
        factor=READ(root/'admitted_writer_factor_v1/private/SETTLED.json')
        compact={r['uid']:r for r in factor['rows'] if r['method']=='COMPACT'}
        blocking={u for p in outside for u in p if not feasible(u)}
        active=[u for u in blocking if u in compact]
        for u in active:
            row=compact[u]
            assert sha(row['answer'])==row['answer_sha256'] and u not in diet_pin['jobs']
            for t in T:
                raw=old.SCORE({'positions':cards[u]['positions'],'archive':{t:row['scores'][t]}},'archive',t)
                assert raw and raw['matched']==marks[u,'DIET_COUNT',t][0]
        diet_audit.update(distinct_rows_blocking_either_endpoint=len(blocking),
                         blocking_rows_in_nonempty_compact_archive=len(active),
                         blocking_rows_with_archived_compact_text_different_from_both=
                             sum(compact[u]['answer'] not in (answers[u,Q],answers[u,F]) for u in active))
        config=READ(root/'admitted_writer_factor_v1/private/FROZEN.json')
        assert config['service']==frozen['service']
        arms_factor={(r['uid'],r['method']):r for r in factor['rows']}
        writer_counts=Counter()
        for u in active:
            w=config['jobs'][u]['COMPACT']
            original=READ((old.REPO/catalog[u]['draws']['1']['Writer']).with_name('request.json'))
            writer_counts['same_user_message_as_qamc']+=w['messages'][1]==original['messages'][1]
            writer_counts['same_system_as_qamc']+=w['messages'][0]==original['messages'][0]
            for arm in ('REPEAT','SCOPE','COMPACT'):
                trial=config['jobs'][u][arm]
                row=arms_factor[u,arm]
                assert row['actor_request_sha256']==sha(trial) and row['answer_sha256']==sha(row['answer'])
                assert trial['messages'][1]==w['messages'][1]
                assert {k:v for k,v in trial.items() if k!='messages'}=={k:v for k,v in w.items() if k!='messages'}
                result=[old.SCORE({'positions':cards[u]['positions'],'archive':{t:row['scores'][t]}},'archive',t) for t in T]
                writer_counts[arm+'_both_graded']+=all(x is not None for x in result)
                writer_counts[arm+'_both_perfect']+=all(x is not None and x['matched']==cards[u]['positions'] for x in result)
        diet_audit['blocking_row_writer_controls']=writer_counts
        league={'diet_decomposition':diet_audit,'pairs':len(cohort),'rows':len(unique),'positions':sum(cards[u]['positions'] for u in unique),
                'groups':len({cards[u]['group'] for u in unique}),
                'two_endpoint_joint_ceiling':sum(all(feasible(u) for u in p) for p in cohort),
                'diet_success_outside_ceiling':sum(state(p,'DIET_COUNT')[0] and not all(feasible(u) for u in p) for p in cohort),
                'groups_with_diet_success_outside_ceiling':len({cards[p[0]]['group'] for p in cohort
                              if state(p,'DIET_COUNT')[0] and not all(feasible(u) for u in p)}),
                'outcomes':{a:{'joint':sum(state(p,a)[0] for p in cohort),
                               'match':{t:sum(score(u,a,t)[0] for u in unique) for t in T}}
                            for a in methods}}
    return {'secondary_league':league,'allocated_pairs':len(pairs),'paired':len(ps),'rows':len(us),'positions':sum(cards[u]['positions'] for u in us),
            'executed_tasks':dict(tested),'switches':switches,'changed_answers':changed,'outcomes':measured,
            'paired_endpoint_oracle_joint':oracle,'group_sensitivity':diagnostic,'new_actor_or_judge_calls':0,'original_score_registration':sha(frozen),'policy_sha':sha((HERE/'policy.py').read_bytes())}

if __name__=='__main__':
    print(json.dumps(execute("--followup" in sys.argv[1:]),ensure_ascii=False,indent=2,sort_keys=True))
