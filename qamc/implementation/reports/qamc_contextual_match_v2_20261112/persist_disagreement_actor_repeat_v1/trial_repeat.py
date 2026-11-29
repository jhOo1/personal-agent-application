"""Fresh paired Actor draws on frozen, changed exposure positions only."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path

from check_exposure_fr3 import prepare, judge_wire
from complete import engine, probe, sha
from transfer_replay import persist
from importlib.util import module_from_spec, spec_from_file_location
selector_file = Path(__file__).resolve().parent.parent / 'persist_selector_disagreement_v1/replay.py'
spec = spec_from_file_location('selector_disagreement', selector_file)
selector = module_from_spec(spec)
spec.loader.exec_module(selector)
live, choose, index_stage, read = selector.live, selector.choose, selector.index_stage, selector.read

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
RUNS = HERE.parents[2] / 'runs' / BASE.name
RUN = RUNS / HERE.name
PRIVATE = RUN / 'private'
SOURCE = RUNS / 'persist_breadth_live_competition_v1'


def plan():
    cases, inputs, _, judge, bounds = prepare()
    grade = judge_wire(cases, inputs, judge, bounds)
    old_rows = read(RUNS / 'persist_exposure_fr3_v1/RESULTS.json')['rows']
    older = {(r['uid'],r['repeat']):r for r in old_rows}
    windows, changes = {}, {}
    for d in (1,2,3):
        rows = read(SOURCE / f'private/DRAW_{d}.json')['rows']
        by_key = {(r['uid'],r['arm']):r for r in rows}
        actors = index_stage(SOURCE / f'D{d}Actor')
        for r in rows:
            if r['arm'] != 'SELECTED':
                continue
            u = r['uid']
            history = (older[u,d]['exposure'] or {}).get('sha256')
            proposed = choose(r['evidence_sha256'], history, use_only=True, retain_primary=True)
            ext = by_key[u,'MEMGATE']
            pair = (r['wire_sha256'],ext['wire_sha256'])
            windows[u,d] = r
            if proposed == 'MEMGATE' and pair[0] != pair[1]:
                changes[u,d] = {a:read(actors[h]/'request.json') for a,h in zip(('SELECTED','RULE'),pair,strict=True)}
                assert all(sha(w) == h for w,h in zip(changes[u,d].values(),pair,strict=True))
    assert len(windows) == 111 and len(changes) == 11
    assert Counter(cases[u]['category'] for u,d in changes) == {'cross_domain':3,'sycophancy':8}
    pin = dict(actors=sha([[u,d,changes[u,d]] for u,d in sorted(changes)]),
               grades=sha({u:grade(u,'<answer>') for u,d in changes}),
               old=sha([windows[k] for k in sorted(windows)]),service=probe.read_reference()[1],
               code=sha(Path(__file__).read_bytes()),protocol=sha((HERE/'PROTOCOL.md').read_bytes()))
    assert pin['service'] == read(SOURCE/'private/FROZEN.json')['service']
    return pin,windows,changes,grade


def execute(pin,windows,changes,grade):
    engine.RUN = probe.RUN = RUN
    engine.OUT = probe.OUT = PRIVATE
    engine.CAP = {}
    ledger = []
    ident = dict(experiment_sha256=sha(pin),service_reference_sha256=pin['service'])

    def dispatch(name,wires):
        if not wires:
            return {}
        unique = {sha(w):w for w in wires.values()}
        jobs = {(h,'repeat'):unique[h] for h in sorted(unique,key=lambda x:sha([name,x]))}
        engine.CAP[name] = len(jobs)
        results = engine.stage(name,jobs,ident,True,ledger)
        return {k:results[sha(w),'repeat'] for k,w in wires.items()}

    with probe.runner_lock(RUN/'runner.lock'):
        for draw in (1,2,3):
            out = PRIVATE/f'D{draw}.json'
            if out.exists():
                continue
            jobs = {(u,a):w for (u,d),pair in changes.items() if d==draw for a,w in pair.items()}
            generated = dispatch(f'Actor{draw}',jobs)
            answers = {k:r['answer'] for k,r in generated.items() if r['status']=='OK' and r.get('answer')}
            rows = {k:dict(uid=k[0],arm=k[1],draw=draw,actor_status=r['status'],wire_sha256=sha(jobs[k]),
                           answer_sha256=sha(answers[k]) if k in answers else None) for k,r in generated.items()}
            for j in live.JUDGES:
                g = {k:grade(k[0],answer) for k,answer in answers.items()}
                if j == 'Qwen':
                    g = {k:dict(w,model='qwen3.8-flash',max_tokens=8192) for k,w in g.items()}
                grades = dispatch(f'{j}{draw}',g)
                for k,row in rows.items():
                    r = grades.get(k,{})
                    row[j+'_status'],row[j] = r.get('status','NO_ANSWER'),None
                    if r.get('status') == 'OK':
                        try:
                            row[j] = persist.author.ext.parent.persist.score(windows[k[0],draw]['track'],r['answer'])['rating']
                        except (KeyError,ValueError,TypeError):
                            row[j+'_status'] = 'INVALID_RATING'
            probe.freeze(out,list(rows.values()))


def report(windows,changes):
    patched = {(r['uid'],r['draw'],r['arm']):r for d in (1,2,3) for r in read(PRIVATE/f'D{d}.json')}
    assert set(patched) == {(u,d,a) for u,d in changes for a in ('SELECTED','RULE')}
    pairs, totals, diagnostics = defaultdict(Counter),defaultdict(Counter),[]
    for u in sorted({u for u,d in windows}):
        track = windows[u,1]['track']
        if track == live.BU:
            continue
        cards = {(a,d):patched.get((u,d,a),windows[u,d]) for d in (1,2,3) for a in ('SELECTED','RULE')}
        for j in live.JUDGES:
            endpoints = []
            for a in ('SELECTED','RULE'):
                scores = [cards[a,d][j] for d in (1,2,3)]
                v = live.passes(track,scores,3)
                endpoints.append(v)
                totals[track+'/'+j+'/'+a][{None:'unknown',0:'fail',1:'pass'}[v]] += 1
            low,high = live.bounds(cards,track,j,'RULE','SELECTED',3)
            c = pairs[track+'/'+j]
            c.update(low=low,high=high)
            old,new = endpoints
            c['unknown' if None in endpoints else 'tie' if old==new else 'win' if new else 'loss'] += 1
            if any((u,d) in changes for d in (1,2,3)):
                diagnostics.append(dict(root=u.split('/')[-1][:8],judge=j,track=track,
                                        primary=[cards['SELECTED',d][j] for d in (1,2,3)],
                                        rule=[cards['RULE',d][j] for d in (1,2,3)],
                                        fresh=[d for d in (1,2,3) if (u,d) in changes]))
    receipts = [read(p) for p in RUN.glob('*/visible/*/record.json')]
    assert len(receipts)<=66
    return dict(total=totals,paired=pairs,changed_sources=diagnostics,calls=len(receipts),
                statuses=Counter(r['status'] for r in receipts),stage=Counter(r['unit']['stage'] for r in receipts),
                tokens=sum((r.get('usage') or {}).get('total_tokens') or 0 for r in receipts),
                usage_unknown=sum((r.get('usage') or {}).get('total_tokens') is None for r in receipts),
                resends=sum(r['automatic_retries'] for r in receipts))


if __name__ == '__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('action',choices=('freeze','run','report'))
    action=cli.parse_args().action
    bundle=plan()
    PRIVATE.mkdir(mode=0o700,parents=True,exist_ok=True)
    if action=='freeze':
        probe.freeze(PRIVATE/'FREEZE.json',bundle[0])
    elif read(PRIVATE/'FREEZE.json') != bundle[0]:
        raise ValueError('Frozen inputs changed')
    elif action=='run':
        execute(*bundle)
    else:
        print(json.dumps(report(bundle[1],bundle[2]),indent=2,sort_keys=True))
