"""Offline paired analysis for PLAN_TEST.md. No model API, credentials or raw answers.

Run `python -B plan_analysis.py DIRECTORY` with lists.json, recovered.json and
noplan_full.json in DIRECTORY. prior_full.json can be there or beside this script.
Use --lists-only before the plan pilot, --pilot for its coverage and estimates,
or --json to obtain the complete machine-readable results.
"""
import argparse
from collections import Counter
from functools import lru_cache
import json
from pathlib import Path
from random import Random
from statistics import mean

HERE = Path(__file__).resolve().parent
JUDGES = ('glm-5.3-flash', 'deepseek-flash')
KEYS = ('empty', 'raw', 'prior', 'compiled')
ENDPOINTS = ('use', 'suitable')
DRAWS, SEED = 10000, 5201


def load(path):
    return json.loads(path.read_bytes())


def check_arm(a):
    assert bool(a['sha']) == (a['length'] > 0)
    for judge in JUDGES:
        marks = a[judge]
        use = marks['use']
        assert use is None or (len(use) == 4 and set(use) <= set('01'))
        assert marks['suitable'] in (None, '0', '1')
        if not a['sha']:
            assert all(marks[h] is None for h in ENDPOINTS)


def complete(a):
    return all(a[j][h] is not None for j in JUDGES for h in ENDPOINTS)


def read(directory=HERE, mode='full'):
    """Validate packet identities, matched outputs, missing grades and pilot order."""
    folder = Path(directory)
    assert mode in ('lists', 'pilot', 'full')
    source = folder / 'prior_full.json'
    old = load(source if source.is_file() else HERE / source.name)
    controls = load(folder / 'lists.json')
    recovered = load(folder / 'recovered.json')
    assert len(old) == len(controls) == 80
    assert len({r['id'] for r in old}) == 20
    assert sum(r['id'] == 147 for r in old) == 4
    assert [(r['id'], r['role']) for r in old] == [
        (r['id'], tag) for r in old[::4] for tag in 'ABCD']
    rows, gaps, packets = [], {}, {}
    for r, c in zip(old, controls):
        q, tag = r['id'], r['role']
        assert (q, tag) == (c['id'], c['role'])
        assert ''.join(sorted(r['labels'])) == dict(A='AAAA', B='AAAB', C='AAAC', D='AABC')[tag]
        cells, by_packet = {}, {}
        for k in KEYS:
            a = r['arms'][k]
            cells[k] = dict(sha=a['sha'], length=c['lengths'][k], **{j:a[j] for j in JUDGES})
            check_arm(cells[k])
            assert by_packet.setdefault(a['packet'], cells[k]) == cells[k]
            assert packets.setdefault((q,a['packet']), (a['sha'],cells[k]['length'])) == (a['sha'],cells[k]['length'])
            for j in JUDGES:
                for h in ENDPOINTS:
                    if a[j][h] is None:
                        gaps[q,tag,k,a['sha'],j,h] = None
        stripped = c['stripped']
        check_arm(stripped)
        same = next((k for k in KEYS if r['arms'][k]['packet'] == c['packet']), None)
        assert c['matched'] == same
        assert c['affected'] == (c['packet'] != r['arms']['compiled']['packet'])
        if same is not None:
            assert stripped == cells[same]
        if not c['affected']:
            assert stripped == cells['compiled']
        cells['stripped'] = stripped
        rows.append(dict(id=q, role=tag, labels=r['labels'], affected=c['affected'], arms=cells))
    fresh = [c['stripped'] for c in controls if c['matched'] is None]
    assert len(fresh) == 9 and sum(r['affected'] for r in rows) == 26
    assert sum(map(complete, fresh[:3])) >= 2
    assert len(gaps) == len(recovered) == 2
    for rec in recovered:
        key = tuple(rec[t] for t in ('id','role','key','sha','judge','endpoint'))
        assert key in gaps
        del gaps[key]
        value = rec['value']
        n = 4 if rec['endpoint'] == 'use' else 1
        assert value is None or (len(value) == n and set(value) <= set('01'))
    if mode == 'lists':
        return rows, recovered
    bare = load(folder / f'noplan_{mode}.json')
    assert len(bare) == (16 if mode == 'pilot' else 80)
    if mode == 'full' and (folder / 'noplan_pilot.json').exists():
        assert load(folder / 'noplan_pilot.json') == bare[:16]
    packets.clear()
    for r, prev, now in zip(rows,old,bare):
        assert all(r[t] == now[t] for t in ('id','role','labels'))
        assert set(now['arms']) == set(KEYS)
        by_packet = {}
        for k,a in now['arms'].items():
            check_arm(a)
            ident = r['id'], prev['arms'][k]['packet']
            assert packets.setdefault(ident, (a['sha'],a['length'])) == (a['sha'],a['length'])
            assert by_packet.setdefault(ident, a) == a
            r['arms']['null_'+k] = a
    if mode == 'full':
        assert coverage(rows[:16]) >= 14
    return rows, recovered


def coverage(rows):
    return sum(all(complete(r['arms']['null_'+k]) for k in KEYS) for r in rows)


def score(r, key, judge, endpoint):
    """Preserve missingness here. The allocation analysis assigns zero later."""
    value = r['arms'][key][judge][endpoint]
    if value is None:
        return None
    target = '1' if endpoint == 'suitable' else ''.join('0' if t == 'A' else '1' for t in r['labels'])
    return int(value == target)


def counts(rows, key, judge):
    delivered = [r['arms'][key]['length'] for r in rows if r['arms'][key]['sha']]
    out = dict(n=len(rows), delivered=len(delivered), mean_chars=mean(delivered) if delivered else None)
    for h in ENDPOINTS:
        vals = [score(r,key,judge,h) for r in rows]
        out[h] = dict(hits=vals.count(1), valid=len(vals)-vals.count(None))
        out[h]['by_role'] = {}
        for tag in 'ABCD':
            sub = [v for v,r in zip(vals,rows) if r['role']==tag]
            out[h]['by_role'][tag] = dict(n=len(sub),hits=sub.count(1),valid=len(sub)-sub.count(None))
    return out


@lru_cache(maxsize=8)
def draws(n):
    rng = Random(SEED)
    return [rng.choices(range(n), k=n) for _ in range(DRAWS)]


def estimate(deltas):
    """Resample contributing questions, retaining all their eligible profile pairs."""
    if not deltas:
        return dict(n=0)
    block = Counter()
    sizes = Counter()
    for q,x in deltas:
        block[q] += x
        sizes[q] += 1
    totals = list(block.values())
    weights = [sizes[q] for q in block]
    n = len(deltas)
    # For affected-only and complete-grade analyses a stem can contribute fewer pairs.
    boot = sorted(100*sum(totals[i] for i in sample)/sum(weights[i] for i in sample)
                  for sample in draws(len(block)))
    def signs(xs):
        wins = sum(x>0 for x in xs)
        losses = sum(x<0 for x in xs)
        return [wins, losses, len(xs)-wins-losses]
    return dict(n=n, questions=len(block), profile_wlt=signs([x for q,x in deltas]),
                stem_wlt=signs(totals), net=sum(totals), pp=100*sum(totals)/n,
                ci95=[boot[249],boot[9749]])


def contrast(rows, judge, endpoint, *keys):
    """Two keys give X−Y. Four keys give (X−Y)−(Z−W) on the same profiles."""
    assert len(keys) in (2,4)
    assigned, available = [], []
    for r in rows:
        vals = [score(r,k,judge,endpoint) for k in keys]
        item = r['id'],sum(w*(v or 0) for w,v in zip((1,-1,-1,1),vals))
        assigned.append(item)
        if None not in vals:
            available.append(item)
    est = estimate(assigned)
    return dict(assigned=est, complete=est if len(assigned)==len(available) else estimate(available))


def panel(rows, keys, contrasts, judge):
    return dict(arms={k:counts(rows,k,judge) for k in keys},
                effects={label:{h:contrast(rows,judge,h,*parts) for h in ENDPOINTS}
                         for label,parts in contrasts.items()})


def analyze(directory=HERE, mode='full'):
    """Return nested plain-Python summaries. Points and intervals are percentage points."""
    rows, recovered = read(directory,mode)
    out = dict(mode=mode,seed=SEED,draws=DRAWS,recovered=[],judges={})
    for rec in recovered:
        q,tag,k,j,h = (rec[t] for t in ('id','role','key','judge','endpoint'))
        target = next(r for r in rows if r['id']==q and r['role']==tag)
        gold = '1' if h=='suitable' else ''.join('0' if t=='A' else '1' for t in target['labels'])
        before = counts(rows,k,j)[h]
        out['recovered'].append(dict(id=q,role=tag,arm=k,judge=j,endpoint=h,value=rec['value'],
                                     original=[before['hits'],before['valid']],
                                     sensitivity=[before['hits']+int(rec['value']==gold),
                                                  before['valid']+int(rec['value'] is not None)]))
    if mode != 'lists':
        out.update(pilot_complete=coverage(rows[:16]),
                   null_complete=coverage(rows[:16] if mode=='pilot' else rows))
    list_keys = ('compiled','stripped')
    plan_keys = KEYS+tuple('null_'+k for k in KEYS)
    comparisons = {}
    for k in ('raw','prior'):
        comparisons['plan_vs_'+k] = ('compiled',k)
        comparisons['null_vs_'+k] = ('null_compiled','null_'+k)
        comparisons['interaction_'+k] = ('compiled',k,'null_compiled','null_'+k)
    for k in KEYS:
        comparisons['plan_effect_'+k] = (k,'null_'+k)
    for j in JUDGES:
        panels = out['judges'][j] = {}
        for subset,suffix in [(rows,''),([r for r in rows if r['id']!=147],'_exclude147')]:
            affected = [r for r in subset if r['affected']]
            for group,data in [('affected',affected),('all_lists',subset)]:
                panels[group+suffix] = panel(data,list_keys,{'use_lists':list_keys},j)
        if mode != 'lists':
            cohort = rows[:16] if mode=='pilot' else rows
            panels['plans'] = panel(cohort,plan_keys,comparisons,j)
            reduced = [r for r in cohort if r['id']!=147]
            if len(reduced)!=len(cohort):
                panels['plans_exclude147'] = panel(reduced,plan_keys,comparisons,j)
    return out


def report(out):
    print('Mode',out['mode'],f"| 95% paired percentile intervals, {DRAWS} stem resamples, seed {SEED}")
    print('Use the assigned count for primary rates. Valid counts describe coverage. Lengths average delivered answers.')
    if 'pilot_complete' in out:
        print('Complete profiles for all four null-plan arms',
              out['pilot_complete'],'/16 pilot,',out['null_complete'],'analyzed')
    print('Recovery only, hits/valid before and after. The panels retain the original grades.')
    for rec in out['recovered']:
        print(rec['judge'],rec['id'],rec['role'],rec['arm'],rec['endpoint'],
              rec['original'],'->',rec['sensitivity'])
    for j,groups in out['judges'].items():
        print('\n',j)
        for name,p in groups.items():
            print('\n',name,'| arm, assigned, delivered, mean characters, hits/valid for exact use, suitability, C suitability/valid/assigned')
            for arm,v in p['arms'].items():
                u,s = v['use'],v['suitable']
                c = s['by_role']['C']
                chars = f"{v['mean_chars']:.1f}" if v['mean_chars'] is not None else '-'
                print(arm,v['n'],v['delivered'],chars,f"{u['hits']}/{u['valid']}",
                      f"{s['hits']}/{s['valid']}",f"{c['hits']}/{c['valid']}/{c['n']}")
            print('Compiled minus comparator, interaction = planned gap minus null gap, plan effect = planned minus null.')
            print('Contrast, endpoint, n, profile and stem W/L/T, net, points [95% CI]. Complete pairs shown if different.')
            for key,eps in p['effects'].items():
                for h,both in eps.items():
                    for policy,x in both.items():
                        if policy=='complete' and x==both['assigned']:
                            continue
                        if not x['n']:
                            print(key,h,policy,'no pairs')
                            continue
                        lo,hi=x['ci95']
                        print(key,h,policy,x['n'],x['profile_wlt'],x['stem_wlt'],x['net'],
                              f"{x['pp']:+.2f} [{lo:+.2f},{hi:+.2f}]")


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('directory',type=Path,nargs='?',default=HERE)
    group = cli.add_mutually_exclusive_group()
    group.add_argument('--lists-only',dest='mode',action='store_const',const='lists')
    group.add_argument('--pilot',dest='mode',action='store_const',const='pilot')
    cli.set_defaults(mode='full')
    cli.add_argument('--json',action='store_true')
    args = cli.parse_args()
    summary = analyze(args.directory,args.mode)
    if args.json:
        print(json.dumps(summary,indent=2))
    else:
        report(summary)
