"""Run the registered source-anchored formal-letter writing comparison."""
import argparse
import json
import os
from pathlib import Path
from runpy import run_path
import sys
from unittest.mock import patch

from closure_audit import build_cards, transfer_context
from delivery_contract import ARMS, as_notes, final_wire, preparation
from regression import guarded_delivery
from score_replay import scored_cell
from wide_development import READ, ROOT, ext, sha

HERE = Path(__file__).resolve().parent
RUN = ROOT / HERE.name
PRIVATE = RUN / 'private'
PIN = PRIVATE / 'WRITING_PIN.json'
REGISTRATION = HERE / 'WRITING_REGISTRATION.json'
SETTLED = PRIVATE / 'WRITING_SETTLED.json'
PREP = 'LetterPreparation'
WRITE = 'LetterWriter'
BENCH = 'BenchPreS'
FROZEN_FILES = ('writer_trial.py', 'trial.sh', 'delivery_contract.py', 'NEXT_WRITER.md', 'PREFLIGHT.json')


def collect():
    sources, service = build_cards()
    cards = {u:c for u,c in sources.items() if c['domain']==BENCH}
    if len(cards)!=31 or len({c['group'] for c in cards.values()})!=8:
        raise ValueError('Unexpected roster')
    context = transfer_context(cards)
    preflight = READ(HERE / 'PREFLIGHT.json')
    views = {u:dict(wire=sha(c['dynamic_wire']), permissions=sha(c['permissions']),
                    planning={a:sha(preparation(c['dynamic_wire'],a)) for a in ARMS})
             for u,c in cards.items()}
    if (sha(views)!=preflight['input_controls_sha256'] or sha(context)!=preflight['native_scoring_context_sha256']
            or service!=preflight['service_sha256']):
        raise ValueError('Writer or authorization differs from offline preflight')
    files = {f:sha((HERE/f).read_bytes()) for f in FROZEN_FILES}
    for dependency in ('../b2_direct_packet_v1/trial.py', '../b2_fixed_content_closure_v1/closure_audit.py',
                       '../b2_closed_writer_regression_v1/regression.py',
                       '../routed_expert_extension_roster_v1/extension_trial.py'):
        files[dependency] = sha((HERE/dependency).read_bytes())
    pin = {'cards': cards, 'service':service, 'model':ext.ALIAS, 'views':views, 'files':files,
           'limits':{PREP:62, WRITE:62, 'BenchAttrs':372}, 'native_context':sha(context)}
    return pin, context


def note(receipt, packet, arm):
    if receipt['status']!='OK':
        return None, receipt['status']
    try:
        return as_notes(packet, receipt, arm), 'OK'
    except (ValueError, TypeError, AttributeError, KeyError):
        return None, 'INVALID_WRITING_BRIEF'


def trial(pin, context, engine):
    cards=pin['cards']
    order=sorted(cards, key=lambda u:sha(['letter-preparation-order-v1',u]))
    pairs=[(u,a) for i,u in enumerate(order) for a in (ARMS if i%2==0 else ARMS[::-1])]
    preparation_jobs={(u,a):preparation(cards[u]['dynamic_wire'],a) for u,a in pairs}
    receipts=engine.stage(PREP,preparation_jobs)
    actions, wires={},{}
    for u,a in pairs:
        original=cards[u]['dynamic_wire']
        packet=json.loads(original['messages'][1]['content'])
        actions[u,a]=note(receipts[u,a],packet,a)
        wires[u,a]=final_wire(original,actions[u,a][0])
    delivered=engine.stage(WRITE,wires)
    rows=[]
    for u,a in pairs:
        receipt=delivered[u,a]
        c=cards[u]
        packet=json.loads(c['dynamic_wire']['messages'][1]['content'])
        text=receipt['answer']
        row=ext.SHARED['make_target'](c,a,receipt,wires[u,a],packet,a)
        final=guarded_delivery(text,c['permissions'],c['sources']) if receipt['status']=='OK' else None
        row.update(raw_answer=text,answer=final,answer_sha256=None if final is None else sha(final),
                   brief_status=actions[u,a][1],compiled_brief=actions[u,a][0])
        rows.append(row)
    with patch.object(ext.TRANSFER,'context',context.__getitem__):
        ext.score_transfer(rows,BENCH,engine)
    return {'freeze':sha(pin),'rows':rows,'ledger':engine.ledger,
            'physical_origins':engine.origins,'dispatch':engine.stats}


def print_summary(pin, settled):
    cards=pin['cards']
    rows={(r['uid'],r['method']):r for r in settled['rows']}
    paired=[]
    for u,c in cards.items():
        cells={a:scored_cell(c,rows[u,a],'AAR') for a in ARMS}
        if all(x is not None for x in cells.values()):
            paired.append((u,cells))
    out={'study':sha(pin),'allocated':len(cards),'common_letters':len(paired),
         'common_profiles':len({cards[u]['group'] for u,_ in paired}),'by_arm':{},
         'dispatch':settled['dispatch']}
    for a in ARMS:
        fields=('applicable','realized','inapplicable','misapplied','completeness')
        out['by_arm'][a]={f:sum(v[a][f] for _,v in paired) for f in fields}
    print(json.dumps(out,indent=2,sort_keys=True))


def offline(event, _):
    if event in ('socket.connect','socket.connect_ex','socket.getaddrinfo'):
        raise RuntimeError('Only the registered live action may contact the provider')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=('freeze','check','run','read'))
    parser.add_argument('--registration')
    args=parser.parse_args()
    os.umask(0o077)
    if args.action!='run':
        sys.addaudithook(offline)
    elif not REGISTRATION.is_file() or args.registration!=READ(REGISTRATION)['freeze']:
        raise ValueError('Live run requires the exact registered digest')
    pin,context=collect()
    reg={'freeze':sha(pin),'allocated':len(pin['cards']),'profiles':8,'limits':pin['limits'],
         'files':pin['files'],'model':pin['model'],'input_controls':sha(pin['views'])}
    PRIVATE.mkdir(mode=0o700,parents=True,exist_ok=True)
    with ext.PROBE.runner_lock(RUN/'writer_trial.lock'):
        if args.action=='freeze':
            ext.PROBE.freeze(PIN,pin)
            ext.PROBE.freeze(REGISTRATION,reg)
        if READ(PIN)!=pin or READ(REGISTRATION)!=reg:
            raise ValueError('Writer trial registration differs')
        if args.action in ('run','read'):
            carrier=run_path(str(HERE.parent/'b2_direct_packet_v1/trial.py'))
            draw=carrier['Draws']
            with patch.dict(draw.__init__.__globals__,dict(HERE=HERE,RUN=RUN,PRIVATE=PRIVATE,PREP=PREP)):
                if args.action=='run' and not SETTLED.exists():
                    ext.PROBE.freeze(SETTLED,trial(pin,context,draw(pin,live=True)))
                settled=trial(pin,context,draw(pin,live=False))
                if READ(SETTLED)!=settled:
                    raise ValueError('Replay does not match writer settlement')
            print_summary(pin,settled)
        else:
            print(json.dumps(reg,sort_keys=True,indent=2))


if __name__=='__main__':
    main()
