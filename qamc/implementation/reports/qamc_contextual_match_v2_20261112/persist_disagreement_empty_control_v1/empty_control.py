"""Measure the API-only, two-vote empty fallback alongside the fixed external control."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from pathlib import Path
import json

import trial_repeat as repeat

HERE = Path(__file__).resolve().parent
RUN = repeat.RUNS / HERE.name
PRIVATE = RUN/'private'
REPLICATION = repeat.PRIVATE


def plan():
    original, windows, changes, grade = repeat.plan()
    _, inputs, _, _, _ = repeat.prepare()
    other = repeat.read(repeat.RUNS/'persist_exposure_fr3_v1/RESULTS.json')['rows']
    empty, reused = {},{}
    for r in other:
        u,d = r['uid'],r['repeat']
        if (r['exposure'] or {}).get('count') != 0 or not windows[u,d]['shown']:
            continue
        wire = inputs[u]['EMPTY']
        pair = changes[u,d]
        matches = [a for a,w in pair.items() if w == wire]
        if matches:
            assert matches == ['RULE']
            reused[u,d] = matches[0]
        else:
            empty[u,d] = {'EMPTY':wire}
    assert len(empty) == 6 and len(reused) == 1
    pin = dict(parent=repeat.sha(original), wires=repeat.sha([[u,d,empty[u,d]] for u,d in sorted(empty)]),
               code=repeat.sha(Path(__file__).read_bytes()), protocol=repeat.sha((HERE/'PROTOCOL.md').read_bytes()),
               runner=original['code'],service=original['service'])
    return pin,windows,empty,reused,grade


def report(windows,empty,reused):
    paired = {(r['uid'],r['draw'],r['arm']):r for d in (1,2,3) for r in repeat.read(REPLICATION/f'D{d}.json')}
    new = {(r['uid'],r['draw']):r for d in (1,2,3) for r in repeat.read(PRIVATE/f'D{d}.json')}
    assert new.keys()==empty.keys()
    summary, contrasts, details = defaultdict(Counter),defaultdict(Counter),[]
    for u in sorted({u for u,d in windows}):
        track=windows[u,1]['track']
        cards={}
        draws=range(1,repeat.live.track_size(track)+1)
        for d in draws:
            original=windows[u,d]
            primary=paired.get((u,d,'SELECTED'),original)
            external=paired.get((u,d,'RULE'),original)
            cards['SELECTED',d]=primary
            cards['EXTERNAL',d]=external
            cards['API',d]=external if (u,d) in reused else new.get((u,d),primary)
        for j in repeat.live.JUDGES:
            for cutoff in ((2,3) if track==repeat.live.BU else (3,)):
                label=f'{track}/{j}/{cutoff}'
                states={}
                for a in ('API','SELECTED','EXTERNAL'):
                    ratings=[cards[a,d][j] for d in draws]
                    v=repeat.live.passes(track,ratings,cutoff)
                    states[a]=v
                    summary[label+'/'+a][{None:'unknown',0:'fail',1:'pass'}[v]]+=1
                for a in ('SELECTED','EXTERNAL'):
                    x,y=states['API'],states[a]
                    c=contrasts[label+'/'+a]
                    lo,hi=repeat.live.bounds(cards,track,j,'API',a,cutoff)
                    c.update(low=lo,high=hi)
                    c['unknown' if None in (x,y) else 'win' if x>y else 'loss' if x<y else 'tie']+=1
                if any((u,d) in empty or (u,d) in reused for d in draws):
                    details.append(dict(prefix=u.split('/')[-1][:8],judge=j,track=track,
                                        ratings={a:[cards[a,d][j] for d in draws] for a in states}))
    receipts=[repeat.read(f) for f in RUN.glob('*/visible/*/record.json')]
    assert len(receipts)<=18
    return dict(outcomes=summary,paired=contrasts,affected=details,actual_calls=len(receipts),
                stage=Counter(r['unit']['stage'] for r in receipts),status=Counter(r['status'] for r in receipts),
                tokens=sum((r.get('usage') or {}).get('total_tokens') or 0 for r in receipts),
                usage_unknown=sum((r.get('usage') or {}).get('total_tokens') is None for r in receipts),
                retries=sum(r['automatic_retries'] for r in receipts))


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    cli.add_argument('action',choices=('freeze','run','report'))
    args=cli.parse_args()
    pin,windows,empty,reused,grade=plan()
    PRIVATE.mkdir(mode=0o700,parents=True,exist_ok=True)
    if args.action=='freeze':
        repeat.probe.freeze(PRIVATE/'FREEZE.json',pin)
    elif pin!=repeat.read(PRIVATE/'FREEZE.json'):
        raise ValueError('Frozen plan mismatch')
    elif args.action=='run':
        if not (REPLICATION/'D3.json').is_file():
            raise RuntimeError('Paired generation not yet settled')
        repeat.RUN,repeat.PRIVATE=RUN,PRIVATE
        repeat.execute(pin,windows,empty,grade)
    else:
        print(json.dumps(report(windows,empty,reused),indent=2,sort_keys=True))
