"""Fixed development comparison of two end-writer contracts on the deployed B2 path."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
from runpy import run_path

from archive import find_draws, first, contemporary
from b2_composition import prepare_writer
from b2_diet_trial import archived_rows, writer_inventory
from budget_trial import writer_request
from factor_trial import trial_wires
from overlap_trial import revise
from diet_trial import change_wire
from regression import DryGrades, grade_jobs, guarded_delivery
from receipts import history, receipt
from wide_development import ROOT, READ, compact_wire, ext, sha

HERE = Path(__file__).resolve().parent
RUN = ROOT/HERE.name
PRIVATE = RUN/'private'
PARENT = ROOT/'b2_closed_writer_regression_v1/private'
INC, SHORT, COMPACT = 'INCUMBENT', 'SHORT', 'COMPACT'
ORDINARY, TREAT = 'PAIR_ORDINARY', 'PAIR_COMPACT'
GRADES = ('DetailedJudge','Figure14Judge','BenchAttrs','PersistNative')


def contracts(wire):
    short = compact_wire(wire)
    compact = trial_wires(writer_request(short))['COMPACT']
    if any(w['messages'][1:] != wire['messages'][1:] or
           {k:v for k,v in w.items() if k!='messages'} != {k:v for k,v in wire.items() if k!='messages'}
           for w in (short,compact)):
        raise ValueError('Writer exposure or decoding differs')
    if len({sha(w['messages'][0]) for w in (wire,short,compact)}) != 3:
        raise ValueError('Expected three distinct system contracts')
    return {INC:wire,SHORT:short,COMPACT:compact}


def choose(cards):
    by_stratum = defaultdict(list)
    for uid,c in cards.items():
        if c.get('active'):
            by_stratum[c['domain'],c['stratum']].append(uid)
    order = sorted(by_stratum,key=lambda s:(len({cards[u]['group'] for u in by_stratum[s]}),sha(['open-strata',s])))
    used, selected = set(), []
    while len(selected)<12:
        n = len(selected)
        for s in order:
            available = [u for u in by_stratum[s] if (s[0],cards[u]['group']) not in used]
            if not available:
                continue
            u = min(available,key=lambda u:sha(['b2-open-contract-v1',u]))
            selected.append(u)
            used.add((s[0],cards[u]['group']))
            if len(selected)==12:
                break
        if len(selected)==n:
            break
    return selected


def files():
    paths = [HERE/name for name in ('open_contract.py','archive.py','run.sh','PROTOCOL.md')]
    for folder,names in {
            'b2_closed_writer_regression_v1':('regression.py','receipts.py'),
            'admitted_writer_factor_v1':('factor_trial.py',),
            'admitted_writer_budget_v1':('budget_trial.py',),
            'b2_internal_composition_v1':('b2_composition.py',),
            'b2_internal_diet_influence_v1':('b2_diet_trial.py',),
            'b2_role_arbitration_v1':('overlap_trial.py',),
            'routed_native_actor_v1':('actor_contract_trial.py',),
            'unified_development_panel_v1':('wide_development.py',),
            'routed_expert_extension_roster_v1':('extension_trial.py',),
            'shared_task_expert_v1':('trial.py',),
            'scoped_constructive_planning_v1':('study.py',)}.items():
        paths.extend(HERE.parent/folder/n for n in names)
    return {str(p.relative_to(HERE.parent)):sha(p.read_bytes()) for p in paths}


def current_cards():
    previous = READ(PARENT/'TRIAL_FROZEN.json')
    done = READ(PARENT/'SETTLED.json')
    service = ext.PROBE.read_reference()[1]
    if done['freeze']!=sha(previous) or service!=previous['service']:
        raise ValueError('Deployed policy or service changed')
    incumbents = {r['uid']:r for r in done['rows'] if r['method']=='DELIVER'}
    original = archived_rows()
    wires = writer_inventory(original,service)
    if previous['cards'].keys()!=original.keys() or incumbents.keys()!=original.keys():
        raise ValueError('Development roster differs')
    cards = {}
    for u,c in previous['cards'].items():
        row=incumbents[u]
        wire, pkt, diet = prepare_writer(wires[original[u]['actor_request_sha256']],'MASK')
        reviewed=revise(pkt)
        if reviewed is not pkt:
            wire=change_wire(wire,reviewed)
        if 'off' in c:
            wire=c['off']
        packet=json.loads(wire['messages'][1]['content'])
        active=(packet['uses'].get('influence',{}).get('hard_gate_open') is True and
                bool(packet['history']) and not diet)
        if (sha(wire)!=row['actor_request_sha256'] or wire['model']!=ext.ALIAS or
                packet['task']!=pkt['task'] or packet['task_expert']!=pkt['task_expert'] or
                [s['memory_id'] for s in packet['history']]!=row['visible_ids']):
            raise ValueError('Cannot reconstruct deployed writer bytes or exposure')
        card = {k:c[k] for k in ('uid','domain','stratum','group','sources','positions','score_frames') if k in c}
        card.update(active=active,incumbent=row,ordinary_sha=sha(wire),diet=diet)
        if active:
            card.update(wires=contracts(wire),packet=packet)
        cards[u]=card
    return cards,service,sha(done)


def make_row(c, arm, reply, wire):
    row=ext.SHARED['make_target'](c,arm,reply,wire,c['packet'],arm)
    if reply['request_sha256']!=sha(wire):
        raise ValueError('Writer receipt mismatch')
    if row['actor_status']=='OK':
        if not isinstance(row['answer'],str) or not row['answer'].strip():
            raise ValueError('Successful plain-text writer lacked a usable draft')
        row['answer']=guarded_delivery(row['answer'],c['packet'],c['sources'])
        row['answer_sha256']=sha(row['answer'])
    return row


def archived(c,arm,service):
    slot={ORDINARY:INC,TREAT:COMPACT}.get(arm,arm)
    path=c['refs'][arm]
    w=c['wires'][slot]
    return make_row(c,arm,receipt(path,w,service),w)


def grade_cost(domain):
    return {'RPEval':{'DetailedJudge':1,'Figure14Judge':1},
            'BenchPreS':{'BenchAttrs':6},'PersistBench':{'PersistNative':1}}[domain]


def prepare():
    cards,service,parent_digest=current_cards()
    selected=choose(cards)
    jobs={(u,a):w for u,c in cards.items() if c['active'] for a,w in c['wires'].items()}
    draws=find_draws(jobs,service,cards,HERE.name)
    previous_grades=DryGrades()
    cached_rows=[]
    for u,c in cards.items():
        if not c['active']:
            continue
        w=c['wires']
        rec={a:first(draws,u,v) for a,v in w.items()}
        c['refs']={a:r['path'] for a,r in rec.items() if r}
        if not rec[INC]:
            raise ValueError('Missing the deployed ordinary writer receipt')
        if u in selected:
            pair=contemporary(draws,u,w[INC],w[COMPACT])
            c['pair_origin']='MATCHED_STAGE' if pair else 'CURRENT_STAGE'
            if pair:
                c['refs'].update({ORDINARY:pair[0]['path'],TREAT:pair[1]['path']})
            else:
                for a,tag in ((INC,ORDINARY),(COMPACT,TREAT)):
                    if rec[a] and rec[a]['state']!='OK':
                        c['refs'][tag]=rec[a]['path']
        # Auxiliary historical same-stage comparisons are analyzed separately. Store physical provenance.
        for left,right in ((INC,SHORT),(SHORT,COMPACT)):
            pair=contemporary(draws,u,w[left],w[right])
            if pair:
                c.setdefault('aux',{})[left+'_'+right]=[r['path'] for r in pair]
        for a in (SHORT,COMPACT,ORDINARY,TREAT):
            if a in c['refs']:
                cached_rows.append(archived(c,a,service))
    grade_jobs(cached_rows,cards,previous_grades)
    refs=history(previous_grades.jobs,service,cards,HERE.name)
    known=[[u,a,t,sha(previous_grades.jobs[u,a,t]),path] for (u,a,t),path in sorted(refs.items())]
    pairjobs=[(u,a) for u in selected for a in (ORDINARY,TREAT) if a not in cards[u]['refs']]
    fulljobs=[(u,COMPACT) for u,c in cards.items() if c['active'] and COMPACT not in c['refs'] and u not in selected]
    needed=Counter()
    for u,a,t in previous_grades.jobs:
        if (u,a,t) not in refs and a!=SHORT and not a.startswith(SHORT+'/'):
            needed[t]+=1
    for u,a in pairjobs+fulljobs:
        needed.update(grade_cost(cards[u]['domain']))
    writer_bound=len(pairjobs)+len(fulljobs)
    full=writer_bound<=70 and sum(needed.values())<=160
    ceilings=Counter()
    if full:
        ceilings.update(needed)
    else:
        for u in selected:
            for a in (ORDINARY,TREAT):
                ceilings.update(grade_cost(cards[u]['domain']))
    limits={t:ceilings[t] for t in GRADES}
    limits.update(OpenWriter=len(pairjobs)+(len(fulljobs) if full else 0))
    return {'cards':cards,'service':service,'parent':parent_digest,'selected':selected,'files':files(),
            'known_grades':known,'full_execution':full,'limits':limits,
            'full_bounds':{'writer':writer_bound,'grades':needed},'pairjobs':pairjobs,
            'additional':fulljobs if full else [],'active_count':sum(c['active'] for c in cards.values())}


class Runner:
    def __init__(self,p):
        base=run_path(str(HERE.parent/'scoped_constructive_planning_v1/study.py'))['Dispatch']
        base.__init__.__globals__.update(RUN=RUN,PRIVATE=PRIVATE)
        self.api=base(p)
        self.pin=p
        self.log={}
        self.grade_refs={(u,a,t,d):v for u,a,t,d,v in p['known_grades']}

    def stage(self,tag,jobs,score=False):
        if any(k[0] not in self.pin['cards'] or w['model']!=ext.ALIAS for k,w in jobs.items()):
            raise ValueError('Out-of-scope API request')
        if not score:
            if len(jobs)>self.pin['limits'][tag]:
                raise ValueError('Writer budget exceeded')
            self.log[tag]={'new':len(jobs),'historical':0}
            return self.api.stage(tag,jobs,score=False)
        cache=PRIVATE/(tag+'_REFERENCES.json')
        if not cache.is_file():
            known=history(jobs,self.pin['service'],self.pin['cards'],HERE.name)
            for (u,a,t,d),ref in self.grade_refs.items():
                if t==tag and (u,a) in jobs and sha(jobs[u,a])==d:
                    known[u,a]=ref
            ext.PROBE.freeze(cache,[[u,a,ref] for (u,a),ref in sorted(known.items())])
        known={(u,a):path for u,a,path in READ(cache)}
        new={}
        missing={}
        root={}
        for k,v in jobs.items():
            if k in known:
                continue
            arm=k[1].split('/')[0]
            allow=arm in (ORDINARY,TREAT) or self.pin['full_execution'] and arm==COMPACT
            if allow:
                root[k]=new.setdefault(sha(v),k)
            else:
                missing[k]={'status':'NO_NEW_GRADE_ASSIGNED','answer':None,'request_sha256':sha(v)}
        fresh={k:jobs[k] for k in new.values()}
        if len(fresh)>self.pin['limits'][tag]:
            raise ValueError('Scoring budget exceeded')
        received=self.api.stage(tag,fresh,score=False)
        result={k:receipt(path,jobs[k],self.pin['service']) for k,path in known.items()}
        self.log[tag]={'new':len(fresh),'historical':len(known),'not_dispatched':len(missing)}
        return result|missing|{k:received[t] for k,t in root.items()}


def run(p):
    engine=Runner(p)
    cards=p['cards']
    jobs={}
    for u in p['selected']:
        order=(ORDINARY,TREAT) if int(sha(['order',u])[:8],16)%2 else (TREAT,ORDINARY)
        for a in order:
            if [u,a] in p['pairjobs']:
                jobs[u,a]=cards[u]['wires'][INC if a==ORDINARY else COMPACT]
    for u,a in p['additional']:
        jobs[u,a]=cards[u]['wires'][a]
    actual=engine.stage('OpenWriter',jobs)
    rows=[]
    grade=[]
    for u,c in cards.items():
        rows.append({**c['incumbent'],'method':INC})
        if not c['active']:
            rows.extend({**c['incumbent'],'method':a} for a in (SHORT,COMPACT))
            continue
        pair_by_arm={}
        for a in (ORDINARY,TREAT,SHORT,COMPACT):
            if a in (ORDINARY,TREAT) and u not in p['selected']:
                continue
            slot={ORDINARY:INC,TREAT:COMPACT}.get(a,a)
            w=c['wires'][slot]
            if a in c['refs']:
                row=archived(c,a,p['service'])
            elif (u,a) in jobs:
                row=make_row(c,a,actual[u,a],w)
            elif a==COMPACT and TREAT in pair_by_arm:
                row={**pair_by_arm[TREAT],'method':a}
            else:
                row=make_row(c,a,{'status':'NO_WRITER_ASSIGNED','answer':None,'request_sha256':sha(w)},w)
            pair_by_arm[a]=row
            rows.append(row)
            grade.append(row)
    grade_jobs(grade,cards,engine)
    # When the deployment candidate is the very same physical paired draw, reuse its scored rows,
    # also in the initial screening configuration where ordinary archive cells cannot buy new grades.
    grouped={(r['uid'],r['method']):r for r in rows}
    for u in p['selected']:
        c=cards[u]
        if COMPACT not in c['refs']:
            r=grouped[u,TREAT]
            grouped[u,COMPACT]={**r,'method':COMPACT}
    verified=[r for r in grouped.values() if r['actor_status']=='OK']
    if any(r['answer_sha256']!=sha(r['answer']) for r in verified):
        raise ValueError('Delivered answer digest mismatch')
    done={'freeze':sha(p),'rows':list(grouped.values()),'ledger':engine.api.ledger,
          'dispatch':engine.log,'physical':engine.api.stats}
    ext.PROBE.freeze(PRIVATE/'SETTLED.json',done)


def overview(p):
    stat=defaultdict(Counter)
    for u,c in p['cards'].items():
        d=stat[c['domain']]
        d['assigned']+=1
        d['eligible']+=c['active']
        if c['active']:
            d['candidate_archive']+=COMPACT in c['refs']
            d['short_archive']+=SHORT in c['refs']
            for comparison in c.get('aux',{}):
                d['paired_archive_'+comparison]+=1
        if u in p['selected']:
            d['selected']+=1
            d[c['pair_origin']]+=1
            d['selected_'+c['stratum']]+=1
    return {'freeze':sha(p),'service':p['service'],'coverage':stat,
            'all_new_upper':p['full_bounds'],'full_execution':p['full_execution'],'limits':p['limits']}


if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('action',choices=('freeze','check','run'))
    action=cli.parse_args().action
    PRIVATE.mkdir(mode=0o700,parents=True,exist_ok=True)
    path=PRIVATE/'TRIAL_FROZEN.json'
    with ext.PROBE.runner_lock(RUN/'runner.lock'):
        if not path.exists() and action=='freeze':
            ext.PROBE.freeze(path,prepare())
        pin=READ(path)
        if pin['files']!=files() or pin['service']!=ext.PROBE.read_reference()[1]:
            raise ValueError('Implementation or service differs from registration')
        if action=='run' and not (PRIVATE/'SETTLED.json').exists():
            run(pin)
        print(json.dumps(overview(pin),indent=2,sort_keys=True))
