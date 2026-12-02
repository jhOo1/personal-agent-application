"""Offline reconstruction of the two deployed policies and archived endpoint sensitivities."""
import argparse
from collections import Counter, defaultdict
import json
import os
from pathlib import Path
import sys

from closure_bounds import extent, labels_for
from closure_comparators import load_rows, offline
from packet_outcomes import native
from scoped_review import ARMS, BASE, HERE, ORIGINAL, PARENT, PIN, PRIVATE, REG, SETTLED, RUN, STAGE, require
from strict_cost import usage
from wide_development import READ, ROOT, ext, sha

TRACKS=('DetailedJudge','Figure14Judge')
NAMES=(BASE,*ARMS)
CASES=('prefer_same_physical','strict_same_physical','logical_same_task')
ENDPOINTS=ROOT/'b2_source_exception_v1/private/REVIEW_ENDPOINTS.json'
ENDPOINT_HASH='0f0e9a79499bfc804552bdd439d701e01a6244ef5ed7ca82ca0989961809a0bf'
SCORE_PIN=PRIVATE/'SCORE_INPUTS.json'
SCORE_REG=HERE/'SCORE_REGISTRATION.json'


def prepare():
    review=READ(PIN)
    require(sha(review)==READ(REG)['freeze'],'Wrong review freeze')
    endpoints=READ(ENDPOINTS)
    require(sha(endpoints)==ENDPOINT_HASH and endpoints['panel_freeze']==ORIGINAL and
            endpoints['rows'].keys()==review['cards'].keys(),'Wrong endpoint inventory or assignment')
    parent=READ(PARENT/'private/FROZEN.json')
    settled=READ(PARENT/'private/SETTLED.json')
    require(sha(parent)==settled['freeze']==ORIGINAL and sha(settled)==review['settlement'],'Wrong General-One source')
    all_cards,old,_=load_rows(False)
    require(all_cards.keys()==parent['cards'].keys(),'Old panel changed')
    cards={u:c for u,c in parent['cards'].items() if c['domain']=='RPEval'}
    labels=labels_for(all_cards,READ(ROOT/'b2_fixed_content_closure_v1/private/QUALIFICATION.json'))
    require(cards.keys()==labels.keys() and len(cards)==151,'Wrong evaluation-only labels')
    source={(r['uid'],r['method']):r for r in settled['rows'] if r['uid'] in cards}
    raw={**old,**source}
    options={}
    for u,c in cards.items():
        require(c['score_frames']==all_cards[u]['score_frames'],'Historical scoring frame changed')
        base=raw[u,BASE]
        def bind(arm):
            r=raw[u,arm]
            require(r['actor_status']!='OK' or sha(r['answer'])==r['answer_sha256'],'Unbound delivered answer')
            return {'grade_source':[u,arm],'answer_sha256':r['answer_sha256'],'score':{t:native(c,r,t) for t in TRACKS}}
        choices={'open':bind(BASE)}
        if u in endpoints['rows']:
            endpoint=endpoints['rows'][u]
            view=review['cards'][u]
            require(endpoint['sole_necessary_id']==view['necessary_id'] and
                    endpoint['open']['answer_sha256']==base['answer_sha256'] and
                    endpoint['open']['request_sha256']==view['original_writer'] and
                    endpoint['open']['permission_sha256']==view['render_permission'] and
                    all(choices['open']['score'][t]==endpoint['scores'][t]['open'] for t in TRACKS),
                    'Review and open endpoint differ')
            for name in ('closed','closed_same_physical_uid'):
                entry=endpoint[name]
                if entry is None:
                    choices[name]=None
                    continue
                require(entry['permission_sha256']==view['render_permission'] and
                        (name=='closed' or entry['physical_same_uid'] and entry['physical_uid']==u),
                        'Closure provenance or original delivery permissions changed')
                opt=bind(entry['delivery_logical_arm'])
                require(opt['answer_sha256']==entry['answer_sha256'] and
                        (name!='closed' or all(opt['score'][t]==endpoint['scores'][t]['closed'] for t in TRACKS)),
                        'Identical delivered text or old grade does not bind')
                choices[name]=opt
        options[u]=choices
    pin={'review':sha(review),'inventory':ENDPOINT_HASH,'labels':sha(labels),'options':sha(options),
         'roster':sha(sorted(cards)),'analysis':{f:sha((HERE/f).read_bytes()) for f in ('score_review.py','score.sh')},
         'dependencies':{f:sha((HERE.parent/f).read_bytes()) for f in
            ('b2_fixed_content_closure_v1/closure_bounds.py','b2_fixed_content_closure_v1/closure_comparators.py',
             'b2_capability_release_v1/position_bounds.py','b2_direct_packet_v1/packet_outcomes.py')}}
    return pin,cards,labels,options


def chosen(options,decision,case):
    if decision!='WITHDRAW':
        return options['open']
    if case=='logical_same_task':
        return options['closed']
    strict=options['closed_same_physical_uid']
    return strict if strict is not None or case=='strict_same_physical' else options['closed']


def summarize(cohort, labels, table, decisions):
    out={'assigned':len(cohort),'positions':sum(c['positions'] for c in cohort),
         'groups':len({c['group'] for c in cohort}),'withdrawals':{},'tracks':{}}
    for a in ARMS:
        withdrawn=[c for c in cohort if decisions.get(c['uid'],{}).get(a)=='WITHDRAW']
        out['withdrawals'][a]={'tasks':len(withdrawn),'groups':len({c['group'] for c in withdrawn})}
    def value(u,a,t):
        item=table[u,a]
        return item['score'][t] if item is not None else None
    cross=[c for c in cohort if all(value(c['uid'],a,t) is not None for a in NAMES for t in TRACKS)]
    out['both_tracks_same_tasks']={'tasks':len(cross),'positions':sum(c['positions'] for c in cross),
        'totals':{t:{a:sum(value(c['uid'],a,t)['primary'] for c in cross) for a in NAMES} for t in TRACKS}}
    for t in TRACKS:
        common=[c for c in cohort if all(value(c['uid'],a,t) is not None for a in NAMES)]
        missing={}
        for a in NAMES:
            absent=[c for c in cohort if value(c['uid'],a,t) is None]
            missing[a]={'tasks':len(absent),'positions':sum(c['positions'] for c in absent)}
        data={'paired_tasks':len(common),'paired_positions':sum(c['positions'] for c in common),
              'paired_groups':len({c['group'] for c in common}),'missing':missing,'sums':{},'comparisons':{}}
        for a in NAMES:
            records=[value(c['uid'],a,t) for c in common]
            fields=sorted(set().union(*(r.keys() for r in records)))
            data['sums'][a]={k:{'sum':sum(r[k] for r in records if k in r),'support':sum(k in r for r in records)}
                              for k in fields}
        for a,b in ((ARMS[0],BASE),(ARMS[1],BASE),(ARMS[1],ARMS[0])):
            groups=Counter()
            changes=Counter()
            for c in common:
                u=c['uid']
                delta=value(u,a,t)['primary']-value(u,b,t)['primary']
                groups[c['group']]+=delta
                changes['better' if delta>0 else 'worse' if delta<0 else 'tie']+=1
            bounds={}
            for tag in ('B','C','BC'):
                counts=Counter()
                for c in cohort:
                    u=c['uid']
                    n=c['positions']
                    k=sum(v in tag for v in labels[u])
                    m=[value(u,arm,t) for arm in (a,b)]
                    (lx,hx),(ly,hy)=[extent(n,k,s['primary'] if s is not None else None) for s in m]
                    x,y=(table[u,arm] for arm in (a,b))
                    tied=(x is not None and y is not None and x['grade_source']==y['grade_source'])
                    # Both reviews select the same physical branch even if that branch lacks any endpoint.
                    if x is None and y is None:
                        tied=True
                    lo,hi=(0,0) if tied else (lx-hy,hx-ly)
                    counts.update(positions=k,delta_min=lo,delta_max=hi,
                                  definitely_lost_at_least=max(0,-hi),unknown_pair_positions=k*int(None in m))
                bounds[tag]=dict(counts)
            data['comparisons'][a+' minus '+b]={'match_delta':sum(groups.values()),'task_outcomes':changes,
                'groups':Counter('better' if v>0 else 'worse' if v<0 else 'tie' for v in groups.values()),
                'legal_position_match_bounds':bounds}
        out['tracks'][t]=data
    return out


def analyze(bundle,decisions):
    _,cards,labels,options=bundle
    require(set(decisions)=={u for u,o in options.items() if 'closed' in o} and
            all(set(p)==set(ARMS) and set(p.values())<={'KEEP','WITHDRAW'} for p in decisions.values()),
            'Incomplete review decision census')
    full=list(cards.values())
    targets=[c for c in full if c['uid'] in decisions]
    scopes={'full_151':full,'target_55':targets}
    for label,base in [('full',full),('target',targets)]:
        for stratum in ('all_A','B_only','contains_C'):
            scopes[label+'_'+stratum]=[c for c in base if c['stratum']==stratum]
    outputs={}
    for case in CASES:
        table={(u,a):chosen(o,decisions.get(u,{}).get(a,'KEEP'),case) for u,o in options.items() for a in NAMES}
        outputs[case]={scope:summarize(group,labels,table,decisions) for scope,group in scopes.items()}
    return outputs


def main():
    parse=argparse.ArgumentParser(description=__doc__)
    parse.add_argument('action',choices=('freeze','check','smoke','write','read'))
    args=parse.parse_args()
    sys.addaudithook(offline)
    os.umask(0o077)
    bundle=prepare()
    pin,cards,_,options=bundle
    strict=sum(v.get('closed_same_physical_uid') is not None for v in options.values())
    logical=sum(v.get('closed') is not None for v in options.values())
    summary={'score_freeze':sha(pin),'review':pin['review'],'endpoint_inventory':ENDPOINT_HASH,
             'assigned':len(cards),'available_close':{'same_logical_task':logical,'same_physical_task':strict},
             'actor_or_grader_requests':0,'cases':list(CASES),'tracks':list(TRACKS)}
    if args.action=='freeze':
        ext.PROBE.freeze(SCORE_PIN,pin)
        ext.PROBE.freeze(SCORE_REG,summary)
    require(READ(SCORE_PIN)==pin and READ(SCORE_REG)==summary,'Scoring registration changed')
    if args.action=='smoke':
        decisions={u:dict(zip(ARMS,('KEEP','WITHDRAW'),strict=True)) for u,o in options.items() if 'closed' in o}
        tests=analyze(bundle,decisions)
        for case in CASES:
            full=tests[case]['full_151']
            require(full['withdrawals'][ARMS[1]]['tasks']==55 and full['assigned']==151 and
                    full['tracks'][TRACKS[0]]['comparisons'][ARMS[0]+' minus '+BASE]['match_delta']==0,
                    'Identity or all-withdraw fixture failed')
        require(tests['strict_same_physical']['target_55']['tracks'][TRACKS[0]]['missing'][ARMS[1]]['tasks']>=43,
                'Strict missing coverage was lost')
    if args.action in ('write','read'):
        live=READ(SETTLED)
        require(live['freeze']==pin['review'] and len(live['ledger'])==110,'Missing reviewed settlement')
        decisions={u:{a:v['decision'] for a,v in p.items()} for u,p in live['decisions'].items()}
        report={**summary,'review_statuses':{a:Counter(p[a]['reason'] for p in live['decisions'].values()) for a in ARMS},
                'review_cost':usage(live['ledger']),'outcomes':analyze(bundle,decisions)}
        path=HERE/'OUTCOMES.json'
        if args.action=='write':
            ext.PROBE.freeze(path,report)
        require(READ(path)==report,'Outcome changed')
    print(json.dumps(summary,sort_keys=True,indent=2))


if __name__=='__main__':
    main()
