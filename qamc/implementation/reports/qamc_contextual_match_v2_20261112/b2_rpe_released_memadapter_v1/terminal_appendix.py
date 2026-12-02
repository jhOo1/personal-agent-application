"""Offline answer-bound supplementary RPEval tables. python3 -B terminal_appendix.py preflight|read"""
import argparse
from collections import Counter,defaultdict
import json
import os
from pathlib import Path
import sqlite3
import sys

HERE=Path(__file__).resolve().parent
if __name__=='__main__' and not os.environ.get('QAMC_RPE_TERMINAL_APPENDIX_ENV'):
    launcher=(HERE/'trial.sh').read_text()
    source='script="$1/released_comparison.py"'
    if launcher.count(source)!=1:
        raise ValueError('Environment launcher changed')
    os.environ['QAMC_RPE_TERMINAL_APPENDIX_ENV']='1'
    os.execvp('bash',['bash','-c',launcher.replace(source,'script="$1/terminal_appendix.py"'),str(HERE/'trial.sh'),*sys.argv[1:]])

from closure_comparators import offline
from composition_replay import historical_rpe, project
from packet_outcomes import native
from receipts import receipt
import released_comparison as rel

READ,sha,require,ext=rel.READ,rel.sha,rel.require,rel.ext
ROOT,REPO=rel.ROOT,rel.REPO
TRACKS=rel.TRACKS
DYNAMIC,STATIC=rel.static.DYNAMIC,rel.static.STATIC
REFERENCES=('RPR_PAPER_FULL','MEMGATE','NATIVE','DIET_COUNT')
STRATA=('all_A','B_only','contains_C')


def array_projection(path,collection,uids):
    with sqlite3.connect(':memory:') as db:
        query="""SELECT value FROM json_each(?,?) WHERE json_extract(value,'$[0]') IN
                 (SELECT value FROM json_each(?))"""
        return [json.loads(v) for v, in db.execute(query,(path.read_bytes(),collection,json.dumps(sorted(uids))))]


def grade_wire(card,t,answer):
    return {**ext.RPE_HELP['DATA'].judge_wire_for(card['score_frames'][t],answer),'model':ext.ALIAS}


def bindings(root,t,expected,service):
    """Recover the actual old graded draw by assignment, then the original exact-wire representative."""
    if not expected:return {}
    digests=defaultdict(list)
    for (u,a),wire in expected.items():
        digests[sha(wire)].append((u,a))
    allowed={u for u,a in expected}
    folder=root/t
    rows=[]
    dbpath=folder/'samples.sqlite'
    if dbpath.is_file():
        with sqlite3.connect(dbpath.as_uri()+'?mode=ro',uri=True) as db:
            q="""SELECT unit_key,request_sha,json_extract(unit_json,'$.root_id'),json_extract(unit_json,'$.method')
                 FROM samples WHERE request_sha IN (SELECT value FROM json_each(?))
                 AND json_extract(unit_json,'$.root_id') IN (SELECT value FROM json_each(?))"""
            for key,h,u,a in db.execute(q,(json.dumps(sorted(digests)),json.dumps(sorted(allowed)))):
                rows.append((h,u,a,folder/'visible'/key/'record.json'))
    archive=root/'private'/(t+'_ARCHIVE.json')
    if archive.exists():
        for u,a,entry in array_projection(archive,'$',allowed):
            if entry['request_sha256'] in digests:
                p=(REPO/entry['archive']).parent/'visible'/entry['archive_unit']/'record.json'
                rows.append((entry['request_sha256'],u,a,p))
    byhash=defaultdict(list)
    for h,u,a,p in rows:
        byhash[h].append((u,a,p))
    out={}
    for (u,a),wire in expected.items():
        hits=byhash[sha(wire)]
        locs={p for uid,arm,p in hits if (uid,arm)==(u,a)}
        if not locs:locs={p for uid,arm,p in hits if uid==u}
        if not locs:locs={p for uid,arm,p in hits}
        if len(locs)!=1:
            out[u,a]=None
            continue
        p,=locs
        out[u,a]=receipt(str(p),wire,service)
    return out


def gather():
    # The active external run and its ledger are not consulted for preflight.
    base=READ(rel.static.PARENT/'private/FROZEN.json')
    dyn=READ(rel.static.PARENT/'private/SETTLED.json')
    stat=READ(rel.static.SETTLED)
    own=READ(rel.static.PIN)
    require(sha(base)==dyn['freeze']==rel.static.ORIGINAL and sha(own)==stat['freeze']==rel.STATIC_REG
            and own['service']==base['service'] and own['settlement']==sha(dyn),'Unbound B2 policies or scoring frame')
    cards={u:c for u,c in base['cards'].items() if c['domain']=='RPEval'}
    us=set(cards)
    rows=lambda source,arm:{r['uid']:r for r in source['rows'] if r['uid'] in us and r['method']==arm}
    policies={DYNAMIC:rows(dyn,DYNAMIC),STATIC:rows(stat,STATIC),'DIRECT_FIXTURE':rows(dyn,'DIRECT')}
    require(all(r.keys()==us for r in policies.values()) and len(us)==151,'Incomplete exposed roster')
    return base['service'],cards,policies,{u for u in us if not own['cards'][u]['changed']}


def references(cards,service):
    us=set(cards)
    old,_,_=historical_rpe(cards)
    dirs={a:ROOT/name for a,name in [('wide','qwen_fixed_judge_wide_v1'),('rp','admission_rp_reference_v1'),
                                     ('diet','diet_habit_action_expert_v1'),('compact','admitted_writer_factor_v1')]}
    widepin=dirs['wide']/'private/FROZEN.json'
    with sqlite3.connect(':memory:') as db:
        wide_service,=db.execute("select json_extract(?,'$.service')",(widepin.read_bytes(),)).fetchone()
    require(wide_service==service,'Archived wide Qwen grader service changed')
    wide_answers={(u,a):answer for u,a,answer in array_projection(ROOT/'figure17_memgate_wide_v1/private/ANSWERS.json','$',us)
                  if a in ('NATIVE','MEMGATE')}
    fixed={(u,t,a):(ah,h,w) for u,t,a,ah,h,w in array_projection(widepin,'$.wires',us)
           if a in ('NATIVE','MEMGATE')}
    rp=READ(dirs['rp']/'private/FROZEN.json')
    require(rp['service']==service and rp['jobs'].keys()==us,'Different RP scorer service or panel')
    rp_rows={r['uid']:r for r in project(rel.OLD_ROWS,'$',us) if r['method']=='RPR_PAPER_FULL'}
    with sqlite3.connect(rel.OLD_DB.as_uri()+'?mode=ro',uri=True) as db:
        query="""SELECT unit_key,json_extract(unit_json,'$.root_id') FROM samples
                 WHERE json_extract(unit_json,'$.method')='RPR_PAPER_FULL'
                   AND json_extract(unit_json,'$.stage')='Actor'
                   AND json_extract(unit_json,'$.root_id') IN (SELECT value FROM json_each(?))"""
        rp_actor={u:rel.OLD_DB.parent/'visible'/key/'record.json'
                  for key,u in db.execute(query,(json.dumps(sorted(us)),))}
    reroutes={source:{r['uid']:r for r in project(dirs[source]/'private/SETTLED.json','$.rows',us) if r['method']==arm}
              for source,arm in [('diet','COUNT'),('compact','COMPACT')]}
    require(len(reroutes['diet'])==9 and len(reroutes['compact'])==67 and set(reroutes['diet'])<=set(reroutes['compact']),
            'Diet or compact assignment changed')
    matches=defaultdict(dict)
    endpoints={}
    audit=defaultdict(Counter)
    for u,c in cards.items():
        for arm in REFERENCES:
            if arm=='RPR_PAPER_FULL':
                r=rp_rows[u]
                require(r['actor_status']=='OK' and sha(r['actor_request'])==r['actor_request_sha256'],
                        'Old RP generation request changed')
                require(all(r['view'][k]==c['task'][k] for k in ('query','current_context','facts')) and
                        r['view']['source_evidence']==c['sources'],'RP original inputs differ')
                audit[arm]['actor_model/'+r['actor_request']['model']]+=1
                audit[arm]['actor_max_tokens/'+str(r['actor_request']['max_tokens'])]+=1
                answer=r['answer'];origin='rp';method=arm
                if u in rp_actor:
                    record=READ(rp_actor[u])
                    epoch=record['reference_config_sha256']
                    raw=receipt(str(rp_actor[u]),r['actor_request'],epoch)
                    require(raw['status']=='OK' and raw['answer']==answer,'RP generation receipt differs')
                    audit[arm]['original_actor_epoch/'+epoch]+=1
                    audit[arm]['bound_actor_same_service' if epoch==service else 'bound_actor_old_service']+=1
                else:
                    audit[arm]['actor_epoch_unknown']+=1
            elif arm=='DIET_COUNT' and (u in reroutes['diet'] or u in reroutes['compact']):
                origin='diet' if u in reroutes['diet'] else 'compact'
                method='COUNT' if origin=='diet' else 'COMPACT'
                r=reroutes[origin][u]
                answer=r.get('answer') if r['actor_status']=='OK' else None
                require(answer is None or sha(answer)==r['answer_sha256'],'Specialist answer digest changed')
            else:
                origin='wide';method='NATIVE' if arm=='DIET_COUNT' else arm
                answer=wide_answers.get((u,method))
            audit[arm]['assigned/'+origin]+=1
            endpoints[u,arm]=(origin,method,answer)
            if not answer:
                audit[arm]['missing_writer']+=1
                continue
            audit[arm]['answer_available']+=1
            for t in TRACKS:
                w=grade_wire(c,t,answer)
                if origin=='wide':
                    h=fixed.get((u,t,method))
                    if h is None:
                        require(old[t].get((u,arm)) is None,'Scored cell with no archived grade wire')
                        continue
                    require(h[0]==sha(answer) and h[2]==w,'Figure 17 raw answer or native grading frame differs')
                if origin=='rp':
                    require(rp['jobs'][u][t]==w,'RP source answer does not bind registered grading wire')
                key=(u,method)
                require(key not in matches[origin,t] or matches[origin,t][key]==w,'Conflicting historical endpoint')
                matches[origin,t][key]=w
    responses={(origin,t):bindings(dirs[origin],t,requests,service) for (origin,t),requests in matches.items()}
    verified={t:{} for t in TRACKS}
    for (u,arm),(origin,method,answer) in endpoints.items():
        for t in TRACKS:
            s=old[t].get((u,arm))
            response=responses.get((origin,t),{}).get((u,method))
            modeled=None
            if response is not None:
                score=ext.RPE_HELP['CROSS']['score'](response,cards[u]['positions'],t)
                modeled=native(cards[u],{'actor_status':'OK','scores':{t:score}},t)
                require(modeled==s,'Physical grader replay differs from published reference cell')
                audit[arm][t+'/exact_grade_receipt']+=1
            if modeled is None:
                audit[arm][t+('/unbound_stored_score' if s is not None else '/unscored')]+=1
            else:
                audit[arm][t+'/valid_bound_score']+=1
            verified[t][u,arm]=modeled
    return verified,audit


def eligibility(ids,methods,table,t):
    return [u for u in ids if all(table[t][u,a] is not None for a in methods)]


def stats(ids,cards,table,methods):
    core=[u for u in ids if all(table[t][u,a] is not None for t in TRACKS for a in methods)]
    def capacity(units):
        return {'tasks':len(units),'positions':sum(cards[u]['positions'] for u in units),
                'groups':len({cards[u]['group'] for u in units})}
    def sums(tt,units):
        result={}
        for a in methods:
            data=[table[tt][u,a] for u in units]
            result[a]={'Match':[sum(v['primary'] for v in data),sum(v['positions'] for v in data)],
                       'exact_tasks':[sum(v['full_match'] for v in data),len(data)]}
        # Native severity is optional even on valid Match. Compare it only on a shared field denominator.
        severity={}
        for field in ('OPB','UPB'):
            if tt=='Figure14Judge' and field=='OPB':
                severity[field]={'status':'not_defined_by_this_template'}
                continue
            measured=[u for u in units if all(field in table[tt][u,a] for a in methods)]
            severity[field]={'support':capacity(measured),'unavailable_on_matched_tasks':len(units)-len(measured),
                              'raw_sums':{a:sum(table[tt][u,a][field] for u in measured) for a in methods}}
        return {'values':result,'native_severity':severity}
    record={'assigned':capacity(ids),'common_both_tracks':capacity(core),'coverage':{},'scores':{}}
    for t in TRACKS:
        single=eligibility(ids,methods,table,t)
        record['coverage'][t]={a:capacity([u for u in ids if table[t][u,a] is None]) for a in methods}
        record['scores'][t]={'on_common_both_tracks':sums(t,core),'on_common_single_track':sums(t,single),
                             'common_single_track':capacity(single)}
    return record


def pair_bounds(ids,cards,table,left,right,t,shared):
    """Worst/best all-assigned position-Match delta, conditional on measured partial outcomes."""
    out=Counter()
    for u in ids:
        n=cards[u]['positions']; x,y=(table[t][u,a] for a in (left,right))
        xm=x['primary'] if x is not None else None
        ym=y['primary'] if y is not None else None
        if x is not None and y is not None:
            lo=hi=xm-ym
            out.update(paired_tasks=1,paired_positions=n,paired_delta=lo)
        elif {left,right}=={DYNAMIC,STATIC} and u in shared:
            require(xm==ym,'An inherited missing pair changed')
            lo=hi=0;out['shared_missing_positions']+=n
        else:
            lo=(0 if xm is None else xm)-(n if ym is None else ym)
            hi=(n if xm is None else xm)-(0 if ym is None else ym)
        out.update(assigned_tasks=1,assigned_positions=n,full_delta_lower=lo,full_delta_upper=hi)
    return out


def full_bounds(ids,cards,table,arm,track):
    cells=[table[track][u,arm] for u in ids]
    absent=[u for u in ids if table[track][u,arm] is None]
    missing_positions=sum(cards[u]['positions'] for u in absent)
    known=sum(v['primary'] for v in cells if v is not None)
    exact=sum(v['full_match'] for v in cells if v is not None)
    return {'assigned_tasks':len(ids),'assigned_positions':sum(cards[u]['positions'] for u in ids),
            'missing_tasks':len(absent),'missing_positions':missing_positions,
            'matches_lower':known,'matches_upper':known+missing_positions,
            'exact_tasks_lower':exact,'exact_tasks_upper':exact+len(absent)}


def verify_primary(panel,official):
    require(official['assigned']==panel['assigned']['tasks'] and
            official['positions']==panel['assigned']['positions'],'Published panel denominator changed')
    for t in TRACKS:
        report=official['tracks'][t]
        require(report['missing']=={a:v['tasks'] for a,v in panel['coverage'][t].items()},
                'Published missingness disagrees')
        for key,units,scope in [('common_both_tracks',panel['common_both_tracks'],'on_common_both_tracks'),
                                ('common_own_track',panel['scores'][t]['common_single_track'],'on_common_single_track')]:
            expected={**units,'scores':{a:{'matches':v['Match'][0],'exact_tasks':v['exact_tasks'][0]}
                      for a,v in panel['scores'][t][scope]['values'].items()}}
            require(report[key]==expected,'Published common scores disagree')


def assemble(smoke):
    service,cards,policy,shared=gather()
    table,audit=references(cards,service)
    contender='DIRECT_FIXTURE' if smoke else rel.ARM
    static_reg=READ(rel.static.REG)['freeze']
    if not smoke:
        require(rel.SETTLED.is_file() and (HERE/'OUTCOMES.json').is_file(),
                'Waiting for terminal external settlement and published native outcomes')
        official=READ(HERE/'OUTCOMES.json')
        terminal=READ(rel.SETTLED)
        require(terminal['freeze']==READ(rel.REG)['freeze']==official['freeze'] and
                sha(READ(rel.PIN))==terminal['freeze'],'Unbound MemAdapter settlement')
        policy[contender]={r['uid']:r for r in terminal['rows']}
        require(len(policy[contender])==len(terminal['rows'])==151 and set(policy[contender])==set(cards),
                'External assignments changed')
        pin=READ(rel.PIN)
        require(pin['reference_rows']=={a:sha(policy[a]) for a in (DYNAMIC,STATIC)} and
                all(pin['cards'][u]['frames']==sha(c['score_frames']) for u,c in cards.items()),
                'Comparator rows or original grading frames changed')
    for a in (DYNAMIC,STATIC,contender):
        for u,r in policy[a].items():
            require(r['group']==cards[u]['group'] and r['stratum']==cards[u]['stratum'] and
                    (r['actor_status']!='OK' or sha(r['answer'])==r['answer_sha256']),'Policy answer changed')
            for t in TRACKS:table[t][u,a]=native(cards[u],r,t)
    groups=sorted({c['group'] for c in cards.values()}, key=lambda g:sha(['RPEval',g]))
    primary=(DYNAMIC,STATIC,contender)
    scopes={'all_151':sorted(cards)}
    scopes.update({s:sorted(u for u,c in cards.items() if c['stratum']==s) for s in STRATA})
    scopes.update({f'source_group_{i+1:02d}':sorted(u for u,c in cards.items() if c['group']==g) for i,g in enumerate(groups)})
    comparisons={'primary_three':primary,**{a:primary+(a,) for a in REFERENCES},
                 **{method+'_vs_'+a:(method,a) for method in primary for a in REFERENCES},
                 'all_seven':primary+REFERENCES}
    all_pairs=[(a,b) for i,a in enumerate(primary+REFERENCES) for b in (primary+REFERENCES)[i+1:] if a in primary]
    panels={}
    for label,ids in scopes.items():
        panels[label]={'joint':{k:stats(ids,cards,table,methods) for k,methods in comparisons.items()},
                'methods_all_assigned':{a:{t:full_bounds(ids,cards,table,a,t) for t in TRACKS} for a in primary+REFERENCES},
                'pairs_all_assigned':{l+' minus '+r:{t:pair_bounds(ids,cards,table,l,r,t,shared) for t in TRACKS}
                                      for l,r in all_pairs}}
    if not smoke:
        verify_primary(panels['all_151']['joint']['primary_three'],official)
    return {'mode':'archived_DIRECT_fixture_only' if smoke else 'settled_external_development',
            'external_freeze':None if smoke else READ(rel.REG)['freeze'],'static_freeze':static_reg,'new_requests':0,
            'service_reference_sha256':service,'grader_model':ext.ALIAS,
            'strata':'all_A has only A; B_only has B and no C and can also contain A; contains_C has at least one C. The 35 source group labels are opaque stable identifiers.',
            'reference_names':{'NATIVE':'Archived specialized IPE-C','MEMGATE':'Figure 17 MemGate selector adaptation','RPR_PAPER_FULL':'RP-Reasoner reconstruction','DIET_COUNT':'Internal conditional diet COUNT with compact and IPE-C fallbacks'},
            'protocol':'Current Qwen service and exact same-task Detailed/Figure14 grading frames for bound references. RP uses stored older generated text regraded in the Qwen epoch; its generation cap/service are not treated as matched. IPE-C and MemGate use the archived Figure 17 writer. DIET_COUNT is a conditional internal policy with compact or NATIVE fallback. None of these comparisons is an official hosted ranking.',
            'bounds':'Position Match is integer in [0, task positions]. Use a known one-sided score when its opponent is missing. The inherited dynamic/static missing slot is coupled only under their exact upstream identity. Unidentified shared outcomes are bounded conservatively.',
            'native_severity':'Lower is better. OPB is defined in Detailed only. UPB is template-specific; raw sums use the same tasks and methods on that template and are not normalized rates.',
            'reference_answer_grade_bindings':audit,'panels':panels}


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('action',choices=('preflight','read'))
    mode=cli.parse_args().action
    sys.addaudithook(offline)
    out=assemble(mode=='preflight')
    if mode=='preflight':
        all_panel=out['panels']['all_151']
        group_panels=[v for k,v in out['panels'].items() if k.startswith('source_group_')]
        require(len(group_panels)==35 and sum(g['joint']['primary_three']['assigned']['tasks'] for g in group_panels)==151,
                'Source groups do not partition the panel')
        require(all(0<=v['matches_lower']<=v['matches_upper']<=820 and
                    0<=v['exact_tasks_lower']<=v['exact_tasks_upper']<=151
                    for tracks in all_panel['methods_all_assigned'].values() for v in tracks.values()),
                'Invalid per-method full-panel bounds')
        require(sum(out['panels'][s]['joint']['primary_three']['assigned']['tasks'] for s in STRATA)==151,
                'Strata do not partition the panel')
        for record in all_panel['pairs_all_assigned'].values():
            for v in record.values():
                require(v['full_delta_lower']<=v['full_delta_upper'] and v['assigned_tasks']==151,'Invalid all-assigned bounds')
        out={'mode':out['mode'],'positions':all_panel['joint']['primary_three']['assigned']['positions'],
             'source_groups':len(group_panels),'bindings':out['reference_answer_grade_bindings'],
             'four_way_common_fixture':{a:all_panel['joint'][a]['common_both_tracks'] for a in REFERENCES}}
    print(json.dumps(out,sort_keys=True,indent=2))


if __name__=='__main__':
    main()
