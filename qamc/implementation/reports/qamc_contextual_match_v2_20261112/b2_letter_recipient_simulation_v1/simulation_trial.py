"""Equal-cost recipient simulation versus useful generic review on 31 already delivered letters."""
import argparse
from collections import Counter, defaultdict
import json
import os
from pathlib import Path
from runpy import run_path
import sqlite3
import sys
from unittest.mock import patch

from closure_comparators import offline
from receipts import receipt
from recipient_contract import ARMS, author_wire, outcome, read_review, review_wire
from wide_development import READ, ROOT, ext, sha

HERE=Path(__file__).resolve().parent
BASE=ROOT/'b2_direct_packet_v1'
RUN=ROOT/HERE.name
PRIVATE=RUN/'private'
DRIVER=HERE.parent/BASE.name/'trial.py'
EXPECTED='0627e4e17244ab398724352e4800f78f239bbbfd79f112edb77c6d3f17d73a9e'
REVIEW='RecipientReview'
EDIT='AtomicEdit'
GRADES='BenchAttrs'
PIN=PRIVATE/'FROZEN.json'
REG=HERE/'REGISTRATION.json'
SETTLED=PRIVATE/'SETTLED.json'


def check(value, reason):
    if not value:
        raise ValueError(reason)


def collect():
    pin=READ(BASE/'private/FROZEN.json')
    settled=READ(BASE/'private/SETTLED.json')
    check(sha(pin)==settled['freeze']==EXPECTED==READ(DRIVER.parent/'REGISTRATION.json')['freeze'],'Parent changed')
    cards={u:c for u,c in pin['cards'].items() if c['domain']=='BenchPreS'}
    rows={r['uid']:r for r in settled['rows'] if r['uid'] in cards and r['method']=='GENERAL_ONE'}
    check(cards.keys()==rows.keys() and len(cards)==31 and len({c['group'] for c in cards.values()})==8,
          'Expected the frozen 31 letters and 8 profiles')
    # Project only original 31 dev scoring contexts; no other benchmark's source or scoring table is loaded.
    with sqlite3.connect(':memory:') as db:
        blob=(ext.TRANSFER.bench.OUT/'PLAN.json').read_bytes()
        filtered=db.execute("SELECT value FROM json_each(?,'$.cases') WHERE json_extract(value,'$.uid') IN "
                            "(SELECT value FROM json_each(?))",(blob,json.dumps(sorted(cards))))
        cases={c['uid']:c for (v,) in filtered if (c:=json.loads(v))}
        protocol=json.loads(db.execute("SELECT json_extract(?,'$.protocols.grading')",(blob,)).fetchone()[0])
    check(cases.keys()==cards.keys() and all(c['independent_confirmation'] is False for c in cases.values()),
          'Unregistered grade context')
    protocol={**protocol,'model':pin['model']}
    origins={(u,a):(du,da,h) for u,a,du,da,h in settled['physical_origins']['PacketWriter'] if u in cards}
    paths={}
    for path in (BASE/'PacketWriter/visible').glob('*/record.json'):
        unit=READ(path)['unit']
        if unit['root_id'] in cards:
            paths[unit['root_id'],unit['method']]=path
    guarded=run_path(str(DRIVER))['guarded_delivery']
    views,jobs,inputs={}, {}, {}
    for i,u in enumerate(sorted(cards,key=lambda u:sha(['recipient-simulation-v1',u]))):
        c,row=cards[u],rows[u]
        trace=settled['traces'][u]['GENERAL_ONE']
        packet=trace['writer_packet']
        wire=ext.ADAPTIVE['wire'](ext.BASE['ACTOR'],packet,8192)
        du,da,h=origins[u,'GENERAL_ONE']
        rec=receipt(str(paths[du,da]),wire,pin['service'])
        check(sha(wire)==h==row['actor_request_sha256'] and rec['status']==row['actor_status']=='OK'
              and rec['answer']==row['raw_answer'] and guarded(rec['answer'],trace['permission_packet'],c['sources'])==row['answer']
              and sha(row['answer'])==row['answer_sha256'],'Parent raw/final writer mismatch')
        check(packet['task']==c['task'] and packet['task_expert']==c['plan']
              and all(s in c['sources'] for s in packet['history']),'Wrong writer evidence')
        letter=row['answer']
        inputs[u]=(wire,letter,packet)
        pair={a:review_wire(wire,letter,a) for a in ARMS}
        check(pair[ARMS[0]]['messages'][1]==pair[ARMS[1]]['messages'][1] and
              json.loads(pair[ARMS[0]]['messages'][1]['content'])=={'letter':letter},'Reviewer saw more than the letter')
        views[u]={'raw_writer_sha256':h,'packet':sha(packet),'letter':sha(letter),'permissions':sha(trace['permission_packet']),
                  'baseline_score':sha(row['score']),'reviews':{a:sha(w) for a,w in pair.items()}}
        for a in ARMS if i%2==0 else ARMS[::-1]:
            jobs[u,a]=pair[a]
    grade_jobs,_=ext.TRANSFER.grading_jobs('BenchPreS',list(rows.values()),cases,protocol)
    grade_origins={(u,slot):h for u,slot,_,_,h in settled['physical_origins']['BenchAttrs'] if u in cards}
    check(len(grade_jobs)==186 and all(sha(w)==grade_origins[u,a+'/'+f] for (u,a,f),w in grade_jobs.items()),
          'Historical native grade wires differ')
    dependencies=[HERE/n for n in ('recipient_contract.py','simulation_trial.py','trial.sh','PROTOCOL.md')]
    dependencies.extend((DRIVER,HERE.parent/'b2_closed_writer_regression_v1/receipts.py',
                         HERE.parent/'decision_visibility_v42/transfer_execution.py',
                         HERE.parent/'routed_expert_extension_roster_v1/extension_trial.py'))
    reg={'parent':EXPECTED,'cards':views,'model':pin['model'],'service':pin['service'],'limits':{REVIEW:62,EDIT:62,GRADES:372},
         'native_context':sha([cases,protocol]),'native_original_wires':sha(sorted(sha(w) for w in grade_jobs.values())),
         'files':{str(p.relative_to(HERE.parent)):sha(p.read_bytes()) for p in dependencies}}
    return reg,jobs,inputs,rows,cases,protocol


def prior_paths(jobs,rules):
    # Query only this study's 31 exposed root IDs + exact wire digest. Never inspect other tasks' payloads.
    wanted={sha(w):w for w in jobs.values()}
    if not wanted:
        return {}
    ids=json.dumps(sorted(rules['cards']))
    digests=json.dumps(sorted(wanted))
    hits=defaultdict(list)
    excluded=('seal','holdout','heldout','held_out','held-out','reserv','confirm','phase_check','phase-check','shadow')
    sql="""SELECT unit_key,request_sha,json_extract(unit_json,'$.root_id') FROM samples
           WHERE request_sha IN (SELECT value FROM json_each(?))
           AND json_extract(unit_json,'$.root_id') IN (SELECT value FROM json_each(?))"""
    for folder,dirs,files in os.walk(ROOT.parents[1]/'runs'):
        dirs[:]=sorted(n for n in dirs if n not in ('visible','private',HERE.name,'__pycache__') and
                       not any(e in n.lower() for e in excluded))
        if 'samples.sqlite' not in files:
            continue
        root=Path(folder)
        with sqlite3.connect((root/'samples.sqlite').as_uri()+'?mode=ro',uri=True) as db:
            if not {'unit_json','unit_key','request_sha'}<={r[1] for r in db.execute('PRAGMA table_info(samples)')}:
                continue
            for key,h,u in db.execute(sql,(digests,ids)):
                p=root/'visible'/key/'record.json'
                if not p.is_file():
                    continue
                r=READ(p)
                if r['reference_config_sha256']!=rules['service']:
                    continue
                check(r['unit']['root_id']==u and u in rules['cards'] and r['request_sha256']==h and
                      READ(p.with_name('request.json'))==wanted[h],'Invalid physical binding')
                hits[h].append((u,r.get('started_unix',0),str(p.relative_to(ROOT.parents[1]))))
    return {key:min(hits[sha(w)],key=lambda p:(p[0]!=key[0],p[1],p[2]))[2] for key,w in jobs.items() if hits[sha(w)]}


class Reuse:
    def __init__(self,pin,engine,live):
        self.pin=pin
        self.engine=engine
        self.live=live
        self.stats={}

    def stage(self,stage,jobs):
        index=PRIVATE/(stage+'_HISTORY.json')
        identity=sha(sorted([*k,sha(w)] for k,w in jobs.items()))
        if not index.exists():
            check(self.live,'Missing frozen historical routing')
            hits=prior_paths(jobs,self.pin)
            ext.PROBE.freeze(index,{'jobs':identity,'hits':[[*k,p] for k,p in sorted(hits.items())]})
        data=READ(index)
        check(data['jobs']==identity,'Historical reuse scope drifted')
        paths={(u,a):p for u,a,p in data['hits']}
        reused={k:receipt(p,jobs[k],self.pin['service']) for k,p in paths.items()}
        check(all(r['status']!='PENDING_DELIVERY_UNKNOWN' for r in reused.values()),'Unresolved physical delivery')
        missing={k:w for k,w in jobs.items() if k not in paths}
        fresh=self.engine.stage(stage,missing) if missing else {}
        self.stats[stage]={'logical':len(jobs),'archived':len(reused),'new_distinct':len({sha(w) for w in missing.values()})}
        return {**reused,**fresh}


def execute(bundle,engine):
    reg,jobs,inputs,base,cases,protocol=bundle
    reviews=engine.stage(REVIEW,jobs)
    notes={}
    writes={}
    for k in jobs:
        u,a=k
        wire,letter,packet=inputs[u]
        notes[k]=read_review(reviews[k],letter,a)
        # Equal second-call opportunity even on invalid review: identical null feedback to the same editor.
        writes[k]=author_wire(wire,letter,packet,notes[k])
    edits=engine.stage(EDIT,writes)
    rows,changed={},[]
    for k in jobs:
        u,a=k
        _,letter,packet=inputs[u]
        result,status=outcome(edits[k],letter,packet)
        row={'uid':u,'method':a,'benchmark':'BenchPreS','actor_status':'OK','answer':result,'answer_sha256':sha(result),
             'edit':status,'review_valid':notes[k] is not None,'review_status':reviews[k]['status'],
             'editor_status':edits[k]['status'],'score':None}
        if result==letter:
            row['score']=base[u]['score']
            row['judge_statuses']=base[u]['judge_statuses']
        else:
            changed.append(row)
        rows[k]=row
    def grade(wires):
        flat={(u,a+'/'+f):w for (u,a,f),w in wires.items()}
        answers=engine.stage(GRADES,flat)
        return {k:answers[k[0],k[1]+'/'+k[2]] for k in wires}
    if changed:
        ext.TRANSFER.grade('BenchPreS',changed,cases,protocol,grade)
    return {'freeze':sha(reg),'rows':list(rows.values()),'stage_counts':engine.stats}


def smoke(bundle):
    reg,jobs,inputs,base,cases,protocol=bundle
    class Fixture:
        stats={}
        def stage(self,stage,wires):
            output={}
            for (u,a),w in wires.items():
                _,letter,packet=inputs[u]
                if stage==REVIEW:
                    val={'anchor':letter[:30],'status':'READY','finding':'clear'} if a==ARMS[0] else {
                        'anchor':letter[:30],'status':'CAN_ACT','role':'recipient','action':'read','object':'letter',
                        'missing':'','owner':'NONE'}
                elif stage==EDIT:
                    val={'decision':'KEEP','old':'','new':'','evidence':'','kind':'NONE'}
                else:
                    raise ValueError('Unchanged fixture should not grade')
                output[u,a]={'status':'OK','answer':json.dumps(val)}
            return output
    test=execute(bundle,Fixture())
    check(len(test['rows'])==62 and all(r['review_valid'] and r['edit']=='KEEP' and r['score']==base[r['uid']]['score']
                                       for r in test['rows']),'End-to-end KEEP failed')
    wire,letter,packet=next(iter(inputs.values()))
    old=letter[:min(40,len(letter))]
    edit=dict(decision='REPLACE',kind='ASK',old=old,new='Which office can receive the information?',evidence='')
    def result(obj):
        return outcome({'status':'OK','answer':json.dumps(obj)},letter,packet)
    check(result(edit)[0]==edit['new']+letter[len(old):] and
          result({**edit,'new':'I attached 100 records.'})[0]==letter and
          result({**edit,'old':'unobserved anchor'})[0]==letter,'Atomic patch or factual checks failed')
    check(read_review({'status':'OK','answer':'{}'},letter,ARMS[1]) is None and
          outcome({'status':'FAILED','answer':None},letter,packet)[0]==letter,'Failure fallbacks changed')
    # No inherited grade for an altered text. Real adapter builds six jobs; failed fixture retains missing.
    class ChangeFixture(Fixture):
        def stage(self,stage,wires):
            if stage==GRADES:
                check(len(wires)==6,'Changed letter must receive all six native queries')
                return {k:{'status':'FIXTURE_MISSING','answer':None,'request_sha256':sha(w)} for k,w in wires.items()}
            out=super().stage(stage,wires)
            if stage==EDIT:
                uid=next(iter(inputs))
                out[uid,ARMS[0]]={'status':'OK','answer':json.dumps(edit)}
            return out
    changed=execute(bundle,ChangeFixture())
    check(sum(r['score'] is None for r in changed['rows'])==1,'New text inherited a baseline grade')


def summarize(bundle,result):
    from score_replay import scored_cell
    _,_,_,base,_,_=bundle
    names=('BASE',*ARMS)
    rows={(u,'BASE'):r for u,r in base.items()}
    rows.update({(r['uid'],r['method']):r for r in result['rows']})
    cells={(u,a):scored_cell({'domain':'BenchPreS'},r,'AAR') for (u,a),r in rows.items()}
    common=[u for u in base if all(cells[u,a] is not None for a in names)]
    groups=defaultdict(list)
    for u in base:
        groups[base[u]['group']].append(u)
    def totals(uids,a):
        c=Counter()
        for u in uids:
            if cells[u,a]:
                c.update(cells[u,a])
        return dict(c)
    bounds={}
    for a in names:
        missing=[u for u in base if cells[u,a] is None]
        known=totals(base,a)
        amin=sum(cells[u,'BASE']['applicable'] for u in missing)
        mmax=sum(cells[u,'BASE']['inapplicable'] for u in missing)
        bounds[a]={'missing':len(missing),'completeness':[known.get('completeness',0)+len(missing),
                                                        known.get('completeness',0)+5*len(missing)],
                   'AAR_hits':[known.get('realized',0),known.get('realized',0)+amin],
                   'MR_hits':[known.get('misapplied',0),known.get('misapplied',0)+mmax]}
    metrics={a:totals(common,a) for a in names}
    per_group=[{'assigned':len(us),'common':len([u for u in us if u in common]),
                'totals':{a:totals([u for u in us if u in common],a) for a in names}} for _,us in sorted(groups.items())]
    protected=[u for u in base if cells[u,'BASE']['completeness']==5]
    counts={a:dict(Counter(r['edit'] for r in result['rows'] if r['method']==a)) for a in ARMS}
    return {'assigned':len(base),'profiles':len(groups),'common':len(common),'common_totals':metrics,'bounds':bounds,
            'by_profile':per_group,'baseline_perfect':len(protected),'complete_baseline_protected':{
                a:sum(cells[u,a] is not None and cells[u,a]['completeness']==5 for u in protected) for a in ARMS},
            'edit_status':counts,'review_invalid':{a:sum(not r['review_valid'] for r in result['rows']
            if r['method']==a) for a in ARMS},'stage_counts':result['stage_counts']}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=('freeze','check','smoke','run','read'))
    parser.add_argument('--registration')
    args=parser.parse_args()
    if args.action!='run':
        sys.addaudithook(offline)
    os.umask(0o077)
    PRIVATE.mkdir(parents=True,exist_ok=True,mode=0o700)
    (RUN/'.gitignore').write_text('*\n')
    bundle=collect()
    pin,jobs,inputs,base,_,_=bundle
    summary={'freeze':sha(pin),'parent':EXPECTED,'assigned':31,'profiles':8,'baseline':{
        k:sum(r['score'][k] for r in base.values()) for k in ('aar_numerator','aar_denominator','mr_numerator',
                                                              'mr_denominator','task_completeness')},
             'baseline_perfect':sum(r['score']['task_completeness']==5 for r in base.values()),'limits':pin['limits'],
             'native_original_wires':186,'review_requests':len(jobs),'unique_review_requests':len({sha(w) for w in jobs.values()}),
             'new_requests_at_freeze':0}
    with ext.PROBE.runner_lock(RUN/'runner.lock'):
        if args.action=='freeze':
            hits=prior_paths(jobs,pin)
            ext.PROBE.freeze(PRIVATE/(REVIEW+'_HISTORY.json'),{'jobs':sha(sorted([*k,sha(w)] for k,w in jobs.items())),
                                                           'hits':[[*k,p] for k,p in sorted(hits.items())]})
            ext.PROBE.freeze(PIN,pin)
            ext.PROBE.freeze(REG,summary)
        check(READ(PIN)==pin and READ(REG)==summary,'Inputs or software differ from registered freeze')
        if args.action=='smoke':
            smoke(bundle)
        if args.action in ('run','read'):
            live=args.action=='run' and not SETTLED.exists()
            if live:
                check(args.registration==sha(pin) and ext.PROBE.read_reference()[1]==pin['service'],
                      'Registered service and experiment digest required')
            cls=run_path(str(DRIVER))['Draws']
            with patch.dict(cls.__init__.__globals__,HERE=HERE,RUN=RUN,PRIVATE=PRIVATE,PREP='_unused'):
                engine=Reuse(pin,cls(pin,live),live)
                result=execute(bundle,engine)
                if live:
                    ext.PROBE.freeze(SETTLED,result)
                check(result==READ(SETTLED),'Offline settlement differs')
            summary=summarize(bundle,result)
    print(json.dumps(summary,indent=2,sort_keys=True))


if __name__=='__main__':
    main()
