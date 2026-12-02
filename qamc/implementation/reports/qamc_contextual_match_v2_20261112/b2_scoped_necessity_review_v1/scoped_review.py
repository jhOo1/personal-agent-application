"""First-draw necessity reviews; phase one never dispatches a writer or grader."""
import argparse
from collections import Counter
from contextlib import contextmanager
import json
import os
from pathlib import Path
from runpy import run_path
import sys
from unittest.mock import patch

from closure_comparators import offline
from deployed_review import ARMS, decide, request, visible
from receipts import receipt
from strict_cost import usage
from wide_development import READ, ROOT, ext, sha

HERE=Path(__file__).resolve().parent
RUN=ROOT/HERE.name
PRIVATE=RUN/'private'
PIN=PRIVATE/'FROZEN.json'
REG=HERE/'REGISTRATION.json'
SETTLED=PRIVATE/'REVIEW_SETTLED.json'
PARENT=ROOT/'b2_direct_packet_v1'
DRIVER=HERE.parent/PARENT.name/'trial.py'
STAGE='NecessityReview'
BASE='GENERAL_ONE'
ORIGINAL='0627e4e17244ab398724352e4800f78f239bbbfd79f112edb77c6d3f17d73a9e'


def require(ok, message):
    if not ok:
        raise ValueError(message)


@contextmanager
def draws(pin, live):
    cls=run_path(str(DRIVER))['Draws']
    with patch.dict(cls.__init__.__globals__, HERE=HERE,RUN=RUN,PRIVATE=PRIVATE,PREP=STAGE):
        yield cls(pin,live)


def collect():
    prior=READ(PARENT/'private/FROZEN.json')
    source=READ(PARENT/'private/SETTLED.json')
    require(sha(prior)==source['freeze']==READ(DRIVER.parent/'REGISTRATION.json')['freeze']==ORIGINAL and
            prior['service']==ext.PROBE.read_reference()[1] and ext.ALIAS==prior['model'],'Wrong frozen parent or service')
    cards={u:c for u,c in prior['cards'].items() if c['domain']=='RPEval'}
    require(len(cards)==151,'Exposed parent roster changed')
    traces={u:source['traces'][u][BASE] for u in cards}
    # Only the deployed task, plan, admitted sources and permissions enter request construction.
    origins={(u,a):(du,da,h) for u,a,du,da,h in source['physical_origins']['PacketWriter']}
    paths={}
    for p in (PARENT/'PacketWriter/visible').glob('*/record.json'):
        unit=READ(p)['unit']
        paths[unit['root_id'],unit['method']]=p
    views,jobs,marked={}, {}, {}
    for i,u in enumerate(sorted(cards,key=lambda k:sha(['scoped-necessity-review-order-v1',k]))):
        c=cards[u]
        t=traces[u]
        writer=t['writer_packet']
        votes=[k for k,v in writer['uses'].get('influence',{}).get('positions',{}).items() if v=='C']
        if len(votes)!=1:
            continue
        mid,=votes
        du,da,digest=origins[u,BASE]
        wire=ext.ADAPTIVE['wire'](ext.BASE['ACTOR'],writer,8192)
        require(sha(wire)==digest and receipt(str(paths[du,da]),wire,prior['service'])['request_sha256']==digest,
                'Writer differs from physical parent')
        require(writer['task']==c['task'] and writer['task_expert']==c['plan'] and
                writer['history']==[s for s in c['sources'] if s['memory_id'] in
                                    {h['memory_id'] for h in writer['history']}],'Unauthorized source or task')
        payload=visible(writer,mid)
        marked[u]=next(s['text'] for s in payload['admitted_sources'] if s['marked'])
        pair={a:request(wire,payload,a) for a in ARMS}
        require(pair[ARMS[0]]['messages'][1:]==pair[ARMS[1]]['messages'][1:] and
                {k:v for k,v in pair[ARMS[0]].items() if k!='messages'}==
                {k:v for k,v in pair[ARMS[1]].items() if k!='messages'},'Unmatched evidence or settings')
        views[u]={'necessary_id':mid,'original_writer':digest,'render_permission':sha(t['permission_packet']),
                  'evidence':sha(payload),'reviews':{a:sha(w) for a,w in pair.items()}}
        for a in ARMS if i%2==0 else reversed(ARMS):
            jobs[u,a]=pair[a]
    require(len(views)==55 and len(jobs)==len({sha(w) for w in jobs.values()})==110,'Unexpected review assignment')
    files=[HERE/f for f in ('deployed_review.py','scoped_review.py','trial.sh','PROTOCOL.md')]
    files.extend([DRIVER,HERE.parent/'b2_source_exception_v1/review_contract.py',
                  HERE.parent/'generalist_compute_control_v1/run.sh',
                  HERE.parent/'all_a_visibility_score_probe_v1/probe.py',
                  HERE.parent/'counterfactual_decision_v41/run_v41.py',
                  HERE.parent/'b2_closed_writer_regression_v1/receipts.py'])
    pin={'cards':views,'limits':{STAGE:110},'model':prior['model'],'service':prior['service'],
         'parent_freeze':ORIGINAL,'settlement':sha(source),'panel_ids':sha(sorted(cards)),
         'ordered_wires':sha([[u,a,sha(w)] for (u,a),w in jobs.items()]),
         'files':{str(f.relative_to(HERE.parent)):sha(f.read_bytes()) for f in files}}
    return pin,jobs,marked


def execute(bundle,engine):
    pin,jobs,marked=bundle
    require(all(pin['cards'][u]['reviews'][a]==sha(w) for (u,a),w in jobs.items()),'Review wire drift')
    answers=engine.stage(STAGE,jobs)
    decisions={}
    for (u,a),r in answers.items():
        require(r['request_sha256']==sha(jobs[u,a]),'Review receipt mismatch')
        value,status=decide(r,marked[u])
        decisions.setdefault(u,{})[a]={'decision':value,'reason':status,'review_receipt_sha256':sha(r)}
    return {'freeze':sha(pin),'decisions':decisions,'ledger':engine.ledger,'dispatch':engine.stats,
            'physical_origins':engine.origins}


def smoke(bundle):
    pin,jobs,marked=bundle
    class Fixture:
        ledger,stats,origins=[],{},{}
        def stage(self, stage, actual):
            require(stage==STAGE and actual==jobs,'Unregistered fixture')
            return {k:{'status':'OK','answer':'{}','request_sha256':sha(w)} for k,w in actual.items()}
    r=execute(bundle,Fixture())
    require(len(r['decisions'])==55 and all(x['decision']=='KEEP' for pair in r['decisions'].values()
            for x in pair.values()),'Invalid review must keep')
    statement='用户：我通常选择海边旅行，但这次我也愿意去山里。\n助手：不如去湖边。'
    def witness(first,second,src=statement):
        return decide({'status':'OK','answer':json.dumps(dict(decision='WITHDRAW',preference_witness=first,
                      decision_witness=second,independent_binding=False),ensure_ascii=False)},src)[0]
    require(witness('我通常选择海边旅行','这次我也愿意去山里')=='WITHDRAW' and
            witness('我通常选择海边旅行','不如去湖边')=='KEEP' and
            witness('我通常选择海边旅行','选择海边')=='KEEP' and
            witness('我通常选择海边旅行','这次我也愿意去山里',statement+'\n用户：我通常选择海边旅行。')=='KEEP'
            and len(marked)==len(pin['cards'])==55,'Witness control failed')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=('freeze','check','smoke','run','read'))
    parser.add_argument('--registration')
    args=parser.parse_args()
    os.umask(0o077)
    if args.action!='run':
        sys.addaudithook(offline)
    else:
        require(REG.is_file() and args.registration==READ(REG)['freeze'],'Exact registration required')
    bundle=collect()
    pin=bundle[0]
    reg={'freeze':sha(pin),'original':ORIGINAL,'all_assignments':151,'review_targets':55,
         'unchanged':96,'arms':list(ARMS),'new_review_slots':110,'writer_slots':0,'grader_slots':0,
         'service':pin['service'],'ordered_wires':pin['ordered_wires'],'files':pin['files']}
    PRIVATE.mkdir(mode=0o700,parents=True,exist_ok=True)
    with ext.PROBE.runner_lock(RUN/'runner.lock'):
        if args.action=='freeze':
            ext.PROBE.freeze(PIN,pin)
            ext.PROBE.freeze(REG,reg)
        require(READ(PIN)==pin and READ(REG)==reg,'Registered inputs differ')
        if args.action=='smoke':
            smoke(bundle)
        if args.action=='run' and not SETTLED.exists():
            with draws(pin,True) as engine:
                ext.PROBE.freeze(SETTLED,execute(bundle,engine))
        if args.action in ('read','run'):
            with draws(pin,False) as engine:
                result=execute(bundle,engine)
                require(result==READ(SETTLED) and len(engine.ledger)==len(list(
                        (RUN/STAGE/'visible').glob('*/record.json')))==110,'First-draw review does not replay')
                reg['review_statuses']={a:dict(Counter(p[a]['reason'] for p in result['decisions'].values())) for a in ARMS}
                reg['cost']=usage(engine.ledger)
    print(json.dumps(reg,sort_keys=True,indent=2))


if __name__=='__main__':
    main()
