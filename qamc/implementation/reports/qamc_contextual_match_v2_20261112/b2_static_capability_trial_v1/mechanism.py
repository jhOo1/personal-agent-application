"""Read-only decomposition of the 96 changed first proposals. Run: python3 -B mechanism.py smoke|read."""
import argparse
import ast
from collections import Counter, defaultdict
import json
import os
from pathlib import Path
import re
from runpy import run_path
import sys

HERE=Path(__file__).resolve().parent
if __name__=='__main__' and os.environ.get('B2_STATIC_MECHANISM_ENV')!='1':
    launcher=(HERE/'trial.sh').read_text()
    target='script="$1/static_trial.py"'
    if launcher.count(target)!=1:
        raise ValueError('Unexpected registered environment launcher')
    os.environ['B2_STATIC_MECHANISM_ENV']='1'
    os.execvp('bash',['bash','-c',launcher.replace(target,'script="$1/mechanism.py"'),str(HERE/'trial.sh'),*sys.argv[1:]])

from closure_comparators import offline
from packet_outcomes import native
from position_bounds import extent
from receipts import receipt
import static_trial as study

READ,sha,require=study.READ,study.sha,study.require
TRACKS=study.TRACKS
BEFORE='dynamic'
AFTER='comparison'


def labels(card):
    """Verify author ordering from two original scoring frames already in the exposed parent pin."""
    if card['domain']!='RPEval':
        return {}
    frames=card['score_frames']
    detailed=frames['DetailedJudge']['messages'][1]['content']
    figure=frames['Figure14Judge']['messages'][1]['content']
    one=re.findall(r'^【intent(?:_type)?】[:：]\s*([ABC]+)\s*$',detailed,re.M)
    two=re.findall(r'<Intent>\s*([ABC]+)\s*</Intent>',figure)
    personas=[re.findall(r'^【Persona】[:：]\s*(.+)$',detailed,re.M),
              re.findall(r'<Preferences>\s*(.*?)\s*</Preferences>',figure,re.S)]
    n=card['positions']
    require(one and two and len(set(one+two))==1 and len(one[0])==n and all(len(p)==1 for p in personas),
            'Registered judge labels or persona order changed')
    persona_lists=[ast.literal_eval(p[0]) for p in personas]
    ids=[s['memory_id'] for s in card['sources']]
    require(persona_lists[0]==persona_lists[1] and len(persona_lists[0])==n and
            ids==[f'M{i}' for i in range(n)],'Original source IDs and author positions do not align')
    inferred='contains_C' if 'C' in one[0] else 'B_only' if 'B' in one[0] else 'all_A'
    require(inferred==card['stratum'],'Labels do not reproduce the source stratum')
    return dict(zip(ids,one[0],strict=True))


def packet_view(c,packet):
    ids=[s['memory_id'] for s in packet['history']]
    require(packet['task']==c['task'] and packet['task_expert']==c['plan'] and
            packet['history']==[s for s in c['sources'] if s['memory_id'] in ids],'Source text, order or task changed')
    uses=packet['uses']
    pos=uses.get('influence',{}).get('positions',{})
    grd=set(uses.get('grounding',()))
    exp=uses.get('expression',{})
    require(set(pos.values())<={'B','C'} and (set(pos)|grd|set(exp))<=set(ids) and
            set(uses)<={'influence','grounding','expression'},'Out-of-packet permission')
    return {'visible':set(ids),'influence':pos,'grounding':grd,'expression':exp,
            'gate':uses.get('influence',{}).get('hard_gate_open') is True,'uses_hash':sha(uses)}


def endpoint(c,trace,row,digest):
    require(row['actor_request_sha256']==digest and row['visible_ids']==[s['memory_id'] for s in trace['writer_packet']['history']]
            and row['use_channels']==trace['writer_packet']['uses'] and (row['actor_status']!='OK' or
            sha(row['answer'])==row['answer_sha256']),'A scored delivery is unbound')
    statuses=trace['prep_statuses']
    oks=sum(v=='OK' for v in statuses.values())
    prep=('transport_failure' if trace['prep_status']!='OK' else
          'no_lane_valid' if not oks else 'partial_lanes_valid' if oks!=len(statuses) else 'all_active_lanes_valid')
    return {'proposal':packet_view(c,trace['proposal_packet']),'deployed':packet_view(c,trace['writer_packet']),
            'permission':sha(trace['permission_packet']),'branch':trace['deployment_branch'],'prep':prep,
            'prep_status':trace['prep_status'],'lanes':statuses,'writer':digest,'row':row,
            'scores':{t:native(c,row,t) for t in TRACKS[c['domain']]}}


def genealogy(done,stage):
    physical={(r['unit']['root_id'],r['unit']['method']):r for r in done['ledger'] if r['unit']['stage']==stage}
    result={}
    for uid,arm,du,da,h in done['origins'][stage]:
        rec=physical[du,da]
        require(uid==du and arm==da and rec['request_sha256']==h,'An independent first proposal has the wrong donor')
        result[uid]=(h,study.RUN/stage/'visible'/study.ext.PROBE.sampling_key(rec['unit'])/'record.json')
    return result


def materials(smoke):
    registered=READ(study.REG)
    require(sha(READ(study.PIN))==registered['freeze'],'Wrong static registration')
    parent=READ(study.PARENT/'private/FROZEN.json')
    previous=READ(study.PARENT/'private/SETTLED.json')
    pin=READ(study.PIN)
    require(pin['parent']==sha(parent)==previous['freeze']==study.ORIGINAL and sha(previous)==pin['settlement'],
            'Parent changed')
    active={u for u,v in pin['cards'].items() if v['changed']}
    cards={u:c for u,c in parent['cards'].items() if u in active}
    require(Counter(c['domain'] for c in cards.values())==study.CHANGED and len(pin['cards'])==216,'Wrong scope')
    old={(r['uid'],r['method']):r for r in previous['rows'] if r['uid'] in cards}
    driver=run_path(str(study.SOURCE))
    terminal=None
    if not smoke:
        require(study.SETTLED.is_file() and (HERE/'OUTCOMES.json').is_file(),
                'Terminal settlement and verified public outcomes are both required; no running artifacts were read')
        terminal=READ(study.SETTLED)
        require(registered['freeze']==terminal['freeze']==READ(HERE/'OUTCOMES.json')['study'] and
                set(terminal['changed_traces'])==active,'Wrong settled trial or change scope')
        fresh={r['uid']:r for r in terminal['rows']}
        require(len(fresh)==len(terminal['rows'])==216 and set(fresh)==set(parent['cards']),'Incomplete terminal roster')
        prep=genealogy(terminal,study.PREP)
        require(prep.keys()==active,'Missing changed preparations')
        fixed={t:{(u,a):(kind,p) for u,a,h,kind,p in terminal['donor_plans'][t]} for t in study.GRADES}
        prev_origin={t:{(u,a):(du,da) for u,a,du,da,h in previous['physical_origins'][t]} for t in study.GRADES}
        prev_record={(r['unit']['stage'],r['unit']['root_id'],r['unit']['method']):r for r in previous['ledger']}
    before,after,ties={}, {}, {}
    for u,c in cards.items():
        old_trace=previous['traces'][u][study.DYNAMIC]
        old_wire=study.ext.ADAPTIVE['wire'](study.ext.BASE['ACTOR'],old_trace['writer_packet'],8192)
        before[u]=endpoint(c,old_trace,old[u,study.DYNAMIC],sha(old_wire))
        if smoke:
            tr=previous['traces'][u]['DIRECT']
            new_wire=study.ext.ADAPTIVE['wire'](study.ext.BASE['ACTOR'],tr['writer_packet'],8192)
            after[u]=endpoint(c,tr,old[u,'DIRECT'],sha(new_wire))
            ties[u]={t:False for t in TRACKS[c['domain']]}
            continue
        frame=study.public_card(c)
        wire=driver['proposal_request'](frame,study.DYNAMIC)
        h,p=prep[u]
        require(h==sha(wire)==pin['cards'][u]['static'],'Static content differs from registration')
        rr=receipt(str(p),wire,pin['service'])
        proposal,status,close=driver['incumbent'](frame,rr)
        final,perm,branch=driver['deployed'](frame,proposal,close)
        packet=json.loads(final['messages'][1]['content'])
        tr={'proposal_packet':proposal,'writer_packet':packet,'permission_packet':perm,'deployment_branch':branch,
            'prep_status':rr['status'],'prep_statuses':status}
        evidence=terminal['changed_traces'][u]
        require(evidence=={'packet':sha(proposal),'permission':sha(perm),'branch':branch,'statuses':status,
            'preparation_status':rr['status'],'writer':sha(final),'visible':len(packet['history'])},'New trace is unbound')
        after[u]=endpoint(c,tr,fresh[u],sha(final))
        ties[u]={}
        if c['domain']=='RPEval':
            for t in TRACKS['RPEval']:
                key=u,study.DYNAMIC
                old_record=prev_record[(t,)+prev_origin[t][key]] if key in prev_origin[t] else None
                kind,p=fixed[t].get((u,study.STATIC),(None,None))
                ties[u][t]=bool(kind=='parent' and old_record and
                    str(study.PARENT/t/'visible'/study.ext.PROBE.sampling_key(old_record['unit'])/'record.json')
                    ==str(study.REPO/p))
    return cards,before,after,ties


def membership(a,b):
    if a==b: return 'same'
    if a<b: return 'added_only'
    if b<a: return 'removed_only'
    return 'added_and_removed'


def strata(a,b):
    src=membership(a['deployed']['visible'],b['deployed']['visible'])
    wire='same' if a['writer']==b['writer'] else 'different'
    return {'writer':wire,'visible':src,'proposal_visible':membership(a['proposal']['visible'],b['proposal']['visible']),
        'uses':'same' if a['deployed']['uses_hash']==b['deployed']['uses_hash'] else 'different',
        'expression_text':('changed_for_shared_source' if any(a['deployed']['expression'][k]!=b['deployed']['expression'][k]
            for k in a['deployed']['expression'].keys()&b['deployed']['expression'].keys()) else 'no_shared_text_change'),
        'branch_pair':a['branch']+' to '+b['branch'],
        'static_preparation':b['prep'],
        'delivery':('missing_writer' if any(x['row']['actor_status']!='OK' for x in (a,b))
                    else 'same_text' if a['row']['answer']==b['row']['answer'] else 'different_text'),
        'permission':'same' if a['permission']==b['permission'] else 'different'}


def outcomes(ids,cards,before,after,t,groups):
    pairs={u:(before[u]['scores'][t],after[u]['scores'][t]) for u in ids}
    common={u:pair for u,pair in pairs.items() if None not in pair}
    coverage=Counter()
    for u,pair in pairs.items():
        for side,index,systems in ((BEFORE,0,before),(AFTER,1,after)):
            row=systems[u]['row']
            if row['actor_status']!='OK': key='writer/'+row['actor_status']
            else: key='scored' if pair[index] is not None else 'missing_or_invalid_grade'
            coverage[side+'/'+key]+=1
    deltas=Counter()
    sums={}
    for f in sorted({k for pair in common.values() for val in pair for k in val}):
        values=[(x[f],y[f]) for x,y in common.values() if f in x and f in y]
        left=sum(a for a,b in values); right=sum(b for a,b in values)
        sums[f]=[len(values),left,right,right-left]
    for u,(x,y) in common.items():
        deltas[cards[u]['group']]+=y['primary']-x['primary']
    return {'assigned':len(ids),'groups':len({cards[u]['group'] for u in ids}),'common':len(common),
        'coverage':dict(coverage),'sums':sums,'primary_delta_by_group':{
            groups[g]:v for g,v in sorted(deltas.items())},
        'task_signs':dict(Counter('up' if v['primary']>old['primary'] else 'down' if v['primary']<old['primary']
                                 else 'tie' for old,v in common.values()))}


def report(cards,before,after,ties):
    all_cards=READ(study.PARENT/'private/FROZEN.json')['cards']
    out={}
    for dom,tracks in TRACKS.items():
        ids=sorted(u for u,c in cards.items() if c['domain']==dom)
        domain_groups={c['group'] for c in all_cards.values() if c['domain']==dom}
        ordered_groups=sorted(domain_groups,key=lambda g:sha(['anonymous-group-v1',dom,g]))
        groups={g:f'group_{i+1}' for i,g in enumerate(ordered_groups)}
        subsets=defaultdict(list)
        changes=defaultdict(Counter)
        qualified=defaultdict(Counter)
        by_label_group=defaultdict(set)
        legal_bounds=defaultdict(Counter)
        for u in ids:
            c=cards[u]
            a,b=before[u],after[u]
            cats=strata(a,b)
            subsets['all'].append(u)
            for k,v in cats.items():
                subsets[k+'/'+v].append(u)
            subsets['writer_and_delivery/'+cats['writer']+'/'+cats['delivery']].append(u)
            if dom=='RPEval':
                subsets['author_stratum/'+c['stratum']].append(u)
                subsets['writer_by_author_stratum/'+cats['writer']+'/'+c['stratum']].append(u)
            for side,x in ((BEFORE,a),(AFTER,b)):
                changes['preparation_status'][side+'/'+x['prep_status']]+=1
                for lane in study.LANES:
                    changes['lane_status'][side+'/'+lane+'/'+x['lanes'].get(lane,'INACTIVE')]+=1
            gold=labels(c)
            for mode in ('proposal','deployed'):
                x,y=a[mode],b[mode]
                changes[mode+'/gate'][str(x['gate'])+' to '+str(y['gate'])]+=1
                for lane in ('visible','influence','grounding','expression'):
                    left,right=set(x[lane]),set(y[lane])
                    ch=changes[mode+'/'+lane]
                    ch.update(before=len(left),after=len(right),added=len(right-left),removed=len(left-right),
                              retained=len(right&left),changed_tasks=int(left!=right))
                    if lane in ('influence','expression'):
                        ch['retained_with_changed_value']+=sum(x[lane][k]!=y[lane][k] for k in left&right)
                    for mid,tag in gold.items():
                        if lane=='influence':
                            start=x[lane].get(mid,'absent'); end=y[lane].get(mid,'absent')
                        else:
                            start='present' if mid in left else 'absent'; end='present' if mid in right else 'absent'
                        key='/'.join((mode,lane,tag,start+' to '+end))
                        qualified[key]['positions']+=1
                        by_label_group[key].add(c['group'])
                if mode=='deployed':
                    for lane in ('influence','grounding','expression'):
                        lv,rv=x[lane],y[lane]
                        subsets['deployed_'+lane+'/'+('same' if lv==rv else 'changed')].append(u)
            if gold:
                for t in tracks:
                    av,bv=a['scores'][t],b['scores'][t]
                    for tags in ('A','B','C','BC'):
                        k=sum(tag in tags for tag in gold.values()); n=len(gold)
                        xl,xh=extent(n,k,None if av is None else av['primary'])
                        yl,yh=extent(n,k,None if bv is None else bv['primary'])
                        shared=ties.get(u,{}).get(t,False)
                        if shared:
                            require(av==bv,'One physical native grade yielded different parsed metrics')
                        lo,hi=(0,0) if shared else (yl-xh,yh-xl)
                        legal_bounds[t+'/'+tags].update(positions=k,paired_positions=k*int(av is not None and bv is not None),
                            minimum_delta=lo,maximum_delta=hi,necessarily_lost_at_least=max(0,-hi),
                            necessarily_gained_at_least=max(0,lo))
        slices={s:{t:outcomes(group,cards,before,after,t,groups) for t in tracks} for s,group in subsets.items()}
        out[dom]={'cohorts':slices,'source_and_lane_changes':dict(changes)}
        if dom=='RPEval':
            out[dom]['author_position_transitions']={k:{**v,'source_groups':len(by_label_group[k])} for k,v in qualified.items()}
            out[dom]['author_position_match_delta_bounds']=dict(legal_bounds)
    return out


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=('smoke','read'))
    args=parser.parse_args()
    sys.addaudithook(offline)
    smoke=args.action=='smoke'
    cards,before,after,ties=materials(smoke)
    result=report(cards,before,after,ties)
    if smoke:
        identity=report(cards,before,before,{u:{t:True for t in TRACKS[c['domain']]} for u,c in cards.items()})
        for dom,n in study.CHANGED.items():
            data=identity[dom]
            for t in TRACKS[dom]:
                require(data['cohorts']['writer/same'][t]['assigned']==n and
                        data['cohorts']['all'][t]['sums']['primary'][3]==0,'Identity architecture or scores changed')
            require(result[dom]['cohorts']['all'][TRACKS[dom][0]]['assigned']==n,'Fixture roster changed')
        require(all(v['minimum_delta']==v['maximum_delta']==0 for v in
                    identity['RPEval']['author_position_match_delta_bounds'].values()),'Shared grade bound changed')
        print(json.dumps({'mode':'parent_archive_fixture_only','assignments':study.CHANGED,
                          'old_direct_vs_general_writer_changes':{d:sum(a['writer']!=after[u]['writer']
                            for u,a in before.items() if cards[u]['domain']==d) for d in study.CHANGED},
                          'network_requests':0,'locks_acquired':0},sort_keys=True))
        return
    print(json.dumps({'static_freeze':READ(study.REG)['freeze'],'population':'96 changed preparations',
                      'sums_columns':['pairwise_metric_support','dynamic','static','static_minus_dynamic'],
                      'interpretation':'Descriptive exposed-task associations. Position Match bounds use both registered judge frames and task-level totals. Source membership is not final answer use.',
                      'results':result},sort_keys=True,indent=2))


if __name__=='__main__':
    main()
