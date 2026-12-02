"""First-generation four-policy factorial comparison on the registered exposed B2 roster."""
import argparse
from collections import Counter, defaultdict
from copy import deepcopy
from dataclasses import dataclass
from itertools import combinations
import json
import os
from pathlib import Path
from runpy import run_path
import sys
from unittest.mock import patch

from closure_comparators import offline
from downstream import Cache, REPO, historical, journals, require
from joint_contribution_policy import candidates
from packet_outcomes import TRACKS, native
from receipts import receipt
from static_trial import DYNAMIC, GRADES, ORIGINAL, Original, ROSTER, SOURCE, WRITE as ORIGINAL_WRITE
from strict_cost import usage
from wide_development import READ, ROOT, ext, sha

HERE = Path(__file__).resolve().parent
RUN = ROOT / HERE.name
PRIVATE = RUN / 'private'
PIN = PRIVATE / 'FROZEN.json'
SETTLED = PRIVATE / 'SETTLED.json'
REG = HERE / 'REGISTRATION.json'
ARMS = ('BASE', 'BUDGET', 'COMPACT', 'JOINT')
FRESH = 'BASE_FRESH'
WRITE = 'JointWriter'
# Separate fresh draws are in the same time-mixed stage. No policy draw has a BASE wire.
GRADE_FIELDS = ('score', 'scores', 'raw_scores', 'judge_statuses', 'grade_origin', 'score_error')


@dataclass
class Bundle:
    pin: dict
    driver: dict
    cards: dict
    old: dict
    traces: dict
    context: dict
    jobs: dict
    parent_donors: dict


def interleave(keys):
    return sorted(keys, key=lambda k: sha(['joint-generation-one-order-v1', *k]))


def choose_repeats(cards, changed):
    chosen = []
    for domain, limit in [('RPEval', 4), ('BenchPreS', 1), ('PersistBench', 1)]:
        groups = defaultdict(list)
        for u in changed:
            if cards[u]['domain'] == domain:
                groups[cards[u]['group']].append(u)
        order = sorted(groups, key=lambda g: sha(['joint-base-repeat-group-v1', domain, g]))
        for g in order[:limit]:
            chosen.append(min(groups[g], key=lambda u: sha(['joint-base-repeat-uid-v1', u])))
    return sorted(chosen)


def collect():
    driver = run_path(str(SOURCE))
    base = READ(driver['PIN'])
    require(sha(base) == ORIGINAL == READ(driver['REG'])['freeze'] and
            base['service'] == ext.PROBE.read_reference()[1] and base['model'] == ext.ALIAS,
            'Parent registration or service differs')
    for name, h in base['source_files'].items():
        require(sha((HERE.parent / name).read_bytes()) == h, 'Parent dependency drift: ' + name)
    original = Original(driver, base)
    done = driver['execute'](base, original)
    require(done == READ(driver['SETTLED']), 'Parent is not reproducible from physical receipts')
    cards = base['cards']
    old = {r['uid']: r for r in done['rows'] if r['method'] == DYNAMIC}
    require(cards.keys() == old.keys() and Counter(c['domain'] for c in cards.values()) == ROSTER,
            'Incorrect exposed cohort')
    traces = {u: t[DYNAMIC] for u, t in done['traces'].items()}
    views, jobs, originals = {}, {}, {}
    for u, card in cards.items():
        trace, row = traces[u], old[u]
        path = original.donors[ORIGINAL_WRITE][u, row['actor_request_sha256']]
        wire = READ((REPO / path).with_name('request.json'))
        raw = receipt(path, wire, base['service'])
        packet = json.loads(wire['messages'][1]['content'])
        require(sha(wire) == row['actor_request_sha256'] and packet == trace['writer_packet']
                and raw['answer'] == row['raw_answer'] and raw['status'] == row['actor_status'],
                'Writer identity differs from the archived B2 endpoint')
        if raw['status'] == 'OK':
            require(driver['guarded_delivery'](raw['answer'], trace['permission_packet'], card['sources']) == row['answer'],
                    'Original renderer differs from recorded delivery')
        variants = candidates(deepcopy(wire))
        require(tuple(variants) == ARMS and variants['BASE'] == wire, 'Invalid generation')
        hashes = {arm: sha(w) for arm, w in variants.items()}
        changed = len(set(hashes.values())) > 1
        require(len(set(hashes.values())) == (4 if changed else 1), 'Incomplete factorial')
        if changed:
            for arm in ARMS[1:]:
                jobs[u, arm] = variants[arm]
        originals[u] = wire
        views[u] = {'changed': changed, 'wires': hashes, 'parent_writer': path, 'old': sha(row),
                    'permission': sha(trace['permission_packet']), 'source_plan': sha([card['sources'], card['plan']])}
    active = [u for u, v in views.items() if v['changed']]
    require(Counter(cards[u]['domain'] for u in active) == {'RPEval': 13, 'PersistBench': 5},
            'Activation differs from structural preregistration')
    fresh = choose_repeats(cards, active)
    for u in fresh:
        jobs[u, FRESH] = originals[u]
    jobs = {k: jobs[k] for k in interleave(jobs)}
    require(len({sha(jobs[u, FRESH]) for u in fresh}) == len(fresh) and
            not ({sha(jobs[u, FRESH]) for u in fresh} & {sha(w) for (u,a),w in jobs.items() if a != FRESH}),
            'Fresh BASE draws collide with each other or treatment')
    context = driver['transfer_context'](cards)
    require(sha(context) == base['native_context'], 'Native scoring context differs')
    if PIN.is_file():
        bound = READ(PIN)
        paths, plan = bound['journals'], bound['writer_donors']
    else:
        paths = journals(RUN)
        # The legacy enumerator excluded itself; its settled exposed journals now qualify.
        extra = [str(path.relative_to(REPO)) for name in ('b2_static_capability_trial_v1','b2_static_capability_control_v1')
                 for path in (ROOT / name).glob('*/samples.sqlite')]
        paths = sorted(set(paths + extra))
        lookup = {k: w for k, w in jobs.items() if k[1] != FRESH}
        parent_hits = {k: original.donors[ORIGINAL_WRITE][k[0],sha(w)] for k,w in lookup.items()
                       if (k[0],sha(w)) in original.donors[ORIGINAL_WRITE]}
        allowed = set(cards) | {sha(wire) for wire in lookup.values()}
        hits = historical({k:w for k,w in lookup.items() if k not in parent_hits}, allowed, paths, base['service'])
        plan = [[u, a, sha(w), parent_hits.get((u,a)) or hits.get((u,a))] for (u,a),w in jobs.items()]
    require([p[:3] for p in plan] == [[*k,sha(w)] for k,w in jobs.items()], 'Writer donor plan drift')
    for u,a,_,path in plan:
        if path:
            root_id = READ(REPO/path)['unit']['root_id']
            require(a != FRESH and (root_id in cards or root_id == sha(jobs[u,a])), 'Ineligible writer donor')
            receipt(path,jobs[u,a],base['service'])
    changed = Counter(cards[u]['domain'] for u,a in jobs)
    files = [Path(__file__), HERE/'trial.sh', HERE/'joint_contribution_policy.py', HERE/'PROTOCOL.md', SOURCE,
             HERE.parent/'b2_static_capability_trial_v1/static_trial.py', HERE.parent/'b2_static_capability_trial_v1/downstream.py',
             HERE.parent/'b2_static_capability_control_v1/static_preflight.py', HERE.parent/'b2_direct_packet_v1/packet_outcomes.py',
             HERE.parent/'b2_open_writer_contract_v1/open_contract.py']
    pin = {'parent': ORIGINAL, 'parent_settlement': sha(done), 'service': base['service'], 'model': base['model'],
           'cards': views, 'fresh': fresh, 'journals': paths, 'writer_donors': plan, 'native_context': sha(context),
           'files': {str(p.relative_to(HERE.parent)): sha(p.read_bytes()) for p in files},
           'limits': {WRITE:len({h for u,a,h,p in plan if not p}), GRADES[0]:changed['RPEval'],
                      GRADES[1]:changed['RPEval'], GRADES[2]:6*changed['BenchPreS'], GRADES[3]:changed['PersistBench']}}
    return Bundle(pin, driver, cards, old, traces, context, jobs, original.donors)


def registration(b):
    pin, cards = b.pin, b.cards
    active = [u for u,r in pin['cards'].items() if r['changed']]
    by_arm = {}
    for arm in (*ARMS[1:],FRESH):
        assigned = [r for r in pin['writer_donors'] if r[1] == arm]
        by_arm[arm] = {'logical': len(assigned), 'archived': sum(bool(r[3]) for r in assigned),
                       'new_distinct_wires': len({h for _,_,h,p in assigned if not p}),
                       'by_domain': Counter(cards[u]['domain'] for u,_,_,_ in assigned)}
    return {'freeze': sha(pin), 'parent': ORIGINAL, 'panel': ROSTER, 'changed': Counter(cards[u]['domain'] for u in active),
            'changed_groups': {d:len({cards[u]['group'] for u in active if cards[u]['domain']==d}) for d in ROSTER},
            'inherited_per_candidate': len(cards)-len(active), 'writer_slots': by_arm, 'limits': pin['limits'],
            'writers_plan': sha(pin['writer_donors']), 'files': pin['files'], 'model':pin['model']}


def execute(b, draw, scores, fixture=False):
    received, missing = {}, {}
    for u,a,h,p in b.pin['writer_donors']:
        key = u,a
        if p and not fixture:
            received[key] = receipt(p,b.jobs[key],b.pin['service'])
        else:
            missing[key] = b.jobs[key]
    received.update(draw.stage(WRITE,missing))
    rows, pending, score_sources = [], [], {}
    for u,c in b.cards.items():
        for arm in ARMS:
            if arm == 'BASE' or not b.pin['cards'][u]['changed']:
                rows.append(dict(b.old[u],method=arm))
    for key, wire in b.jobs.items():
        u,arm = key
        c, trace, r = b.cards[u], b.traces[u], received[key]
        require(r['request_sha256'] == sha(wire), 'Writer physically bound to a different request')
        row = ext.SHARED['make_target'](c,arm,r,wire,json.loads(wire['messages'][1]['content']),arm)
        raw = r['answer']
        final = b.driver['guarded_delivery'](raw,trace['permission_packet'],c['sources']) if raw is not None else None
        row.update(raw_answer=raw, raw_answer_sha256=sha(raw) if raw is not None else None, answer=final,
                   answer_sha256=sha(final) if final is not None else None, delivery_status=r['status'],
                   prep_statuses=trace['prep_statuses'], prep_request_sha256=trace['prep_request_sha256'],
                   format_changed=raw!=final if raw is not None else None)
        if r['status'] == 'OK' and final == b.old[u]['answer'] and b.old[u]['actor_status']=='OK':
            for field in GRADE_FIELDS:
                if field in b.old[u]:
                    row[field] = deepcopy(b.old[u][field])
            source = 'same_task_parent_delivery'
        elif r['status']=='OK':
            pending.append(row)
            source = 'native'
        else:
            source = 'failed_writer'
        score_sources[u,arm] = source
        rows.append(row)
    with patch.object(ext.TRANSFER,'context',b.context.__getitem__):
        b.driver['grade_jobs'](pending,b.cards,scores)
    require(len({(r['uid'],r['method']) for r in rows}) == len(rows) == 216*4+len(b.pin['fresh']),
            'Missing or duplicated logical endpoint')
    return {'freeze': sha(b.pin), 'rows': rows, 'grade_sources': [[*k,v] for k,v in score_sources.items()],
            'native_donors': scores.provenance, 'ledger': draw.ledger, 'dispatch': draw.stats, 'origins': draw.origins}


def outcomes(b, result):
    rows = {(r['uid'],r['method']):r for r in result['rows']}
    values = {(u,a,t): native(b.cards[u],r,t) for (u,a),r in rows.items() for t in TRACKS[b.cards[u]['domain']]}
    def cohort(units, domain, arms):
        summary = {'assigned': len(units), 'groups':len({b.cards[u]['group'] for u in units}),'tracks':{}}
        for track in TRACKS[domain]:
            common = [u for u in units if all(values[u,a,track] is not None for a in arms)]
            fields = sorted({f for u in common for a in arms for f in values[u,a,track]})
            stats = {}
            for field in fields:
                supported = [u for u in common if all(field in values[u,a,track] for a in arms)]
                stats[field] = {'supported':len(supported), 'sums':{a:sum(values[u,a,track][field] for u in supported) for a in arms}}
            summary['tracks'][track] = {'available':{a:sum(values[u,a,track] is not None for u in units) for a in arms},
                                        'common':len(common),'fields':stats}
        return summary
    reports = {}
    for d in ROSTER:
        units = [u for u,c in b.cards.items() if c['domain']==d]
        active = [u for u in units if b.pin['cards'][u]['changed']]
        reps = [u for u in b.pin['fresh'] if u in units]
        groups = sorted({b.cards[u]['group'] for u in active},key=lambda g:sha(['joint-public-group-v1',d,g]))
        reports[d] = {'full':cohort(units,d,ARMS), 'changed':cohort(active,d,ARMS),
                      'unchanged':cohort([u for u in units if u not in active],d,ARMS),
                      'fresh_base':cohort(reps,d,('BASE',FRESH)),
                      'changed_strata':{s:cohort([u for u in active if b.cards[u]['stratum']==s],d,ARMS)
                                        for s in sorted({b.cards[u]['stratum'] for u in active})},
                      'changed_groups':{f'group_{i+1}':cohort([u for u in active if b.cards[u]['group']==g],d,ARMS)
                                        for i,g in enumerate(groups)}}
    return {'freeze':sha(b.pin),'outcomes':reports,'physical':result['dispatch'],
            'cost':{s:usage([r for r in result['ledger'] if r['unit']['stage']==s]) for s in result['dispatch']},
            'native_donor_routes':{s:Counter(r[3] for r in plan) for s,plan in result['native_donors'].items()},
            'changed_grade_routes':Counter(v for _,_,v in result['grade_sources'])}


def smoke(b):
    class Local:
        ledger, stats, origins, provenance = [], {}, {}, {}
        def stage(self,stage,jobs,score=False):
            self.stats[stage] = {'fixture_slots':len(jobs)}
            result = {}
            for (u,a),w in jobs.items():
                raw = None
                if stage == WRITE and a in ('BUDGET','COMPACT'):
                    raw = b.old[u]['raw_answer'] if a=='BUDGET' else 'A fixture response for this request.'
                status = 'OK' if raw else 'FIXTURE_FAILURE'
                result[u,a] = {'status':status,'answer':raw,'request_sha256':sha(w)}
            return result
    local = Local()
    result = execute(b,local,local,fixture=True)
    report = outcomes(b,result)
    require(set(local.stats)=={WRITE,*GRADES} and
            Counter(v for u,a,v in result['grade_sources'] if a=='BUDGET')=={'same_task_parent_delivery':18} and
            Counter(v for u,a,v in result['grade_sources'] if a=='JOINT')=={'failed_writer':18} and
            Counter(v for u,a,v in result['grade_sources'] if a=='COMPACT')=={'native':18},'Incorrect smoke paths')
    for d,n in ROSTER.items():
        require(report['outcomes'][d]['full']['assigned']==n,'Incomplete smoke cohort')
    for r in result['rows']:
        if not b.pin['cards'][r['uid']]['changed'] or r['method']=='BASE':
            require(dict(r,method=DYNAMIC)==b.old[r['uid']], 'Archived row changed')
    return {'offline':True,'policy_rows':864,'fresh_rows':len(b.pin['fresh']),'path_counts':Counter(v for _,_,v in result['grade_sources'])}


class ScoreCache(Cache):
    def stage(self, stage, jobs, score=False):
        # Some historical ledgers use the exact request digest instead of a task ID.
        aliases = {sha(wire): {'changed': False} for wire in jobs.values()}
        cards = {**aliases, **self.pin['cards']}
        with patch.object(self, 'pin', {**self.pin, 'cards': cards}):
            rows = super().stage(stage, jobs, score=score)
        for uid, arm, digest, _, path in self.provenance[stage]:
            if path:
                root_id = READ(REPO/path)['unit']['root_id']
                require(root_id in self.pin['cards'] or root_id == digest, 'Ineligible score donor')
        return rows


def physical(b, live):
    cls = b.driver['Draws']
    with patch.dict(cls.__init__.__globals__, HERE=HERE,RUN=RUN,PRIVATE=PRIVATE):
        draw = cls(b.pin,live)
        cache = ScoreCache(draw,b.pin,b.parent_donors,PRIVATE,GRADES)
        return execute(b,draw,cache)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=('preflight','smoke','register','freeze','check','run','read'))
    parser.add_argument('--registration')
    args = parser.parse_args()
    os.umask(0o077)
    if args.action != 'run':
        sys.addaudithook(offline)
    else:
        require(REG.is_file() and args.registration == READ(REG)['freeze'], 'Explicit frozen registration required')
    PRIVATE.mkdir(mode=0o700,parents=True,exist_ok=True)
    with ext.PROBE.runner_lock(RUN/'runner.lock'):
        b = collect()
        reg = registration(b)
        if args.action in ('register','freeze'):
            smoke(b)
            ext.PROBE.freeze(PIN,b.pin)
            ext.PROBE.freeze(REG,reg)
        if args.action not in ('preflight','smoke') or PIN.is_file():
            require(READ(PIN)==b.pin and READ(REG)==reg,'Registration changed')
        if args.action == 'smoke':
            reg = {**reg,'smoke':smoke(b)}
        if args.action=='run' and not SETTLED.is_file():
            ext.PROBE.freeze(SETTLED,physical(b,True))
        if args.action in ('run','read'):
            result = physical(b,False)
            require(result==READ(SETTLED) and len(list(RUN.glob('*/visible/*/record.json')))==len(result['ledger']),
                    'Physical receipt replay disagrees with terminal settlement')
            report = outcomes(b,result)
            if args.action=='run':
                ext.PROBE.freeze(HERE/'OUTCOMES.json',report)
            require(READ(HERE/'OUTCOMES.json')==report,'Public result drift')
    print(json.dumps(reg,indent=2,sort_keys=True))


if __name__=='__main__':
    main()
