"""Registered first-draw BenchPreS brief repair and role-heading ablation."""
import argparse
from collections import Counter
from contextlib import contextmanager
from copy import deepcopy
import json
import os
from pathlib import Path
from runpy import run_path
import sys
from unittest.mock import patch

import audit_briefs
import writer_trial as original
from composition_replay import historical_transfer, metrics
from delivery_contract import ROLES, final_wire
from letter_outcomes import cell, require
from regression import guarded_delivery
from strict_cost import usage
from wide_development import READ, ROOT, ext, sha

HERE = Path(__file__).resolve().parent
RUN = ROOT / HERE.name
PRIVATE = RUN / 'private'
ARMS = ('ROLE', 'NO_ROLE')
WRITE = 'RecoveredWriter'
GRADE = 'BenchAttrs'
GATE = 'STRONG_GATE'
BENCH = original.BENCH
ORIGINAL = '9600c2192b5f2490bcd5d1d8959103a9986f2ab76eb92e42fcc68dfaf86bdac3'
PIN = PRIVATE / 'FROZEN.json'
REG = HERE / 'REGISTRATION.json'
SETTLED = PRIVATE / 'SETTLED.json'


@contextmanager
def draws(folder, run, pin, live):
    cls = run_path(str(HERE.parent / 'b2_direct_packet_v1/trial.py'))['Draws']
    with patch.dict(cls.__init__.__globals__, HERE=folder, RUN=run, PRIVATE=run/'private', PREP=original.PREP):
        yield cls(pin, live)


class Capture:
    """Index exact native grade responses while replaying the entire original trial."""
    def __init__(self, donor):
        self.donor = donor
        self.ledger, self.origins, self.stats = donor.ledger, donor.origins, donor.stats
        self.preparations, self.grades = {}, {}

    def stage(self, stage, jobs, score=False):
        answers = self.donor.stage(stage, jobs, score)
        if stage == original.PREP:
            self.preparations = {u: r for (u, a), r in answers.items() if a == 'ACTION'}
        if stage == GRADE:
            for (u, a), response in answers.items():
                key = (u, sha(jobs[u, a]))
                require(key not in self.grades or self.grades[key] == response, 'Ambiguous native grade')
                self.grades[key] = response
        return answers


def strip_roles(notes):
    plain = []
    for note in notes:
        role, sep, rest = note.partition('. ')
        require(role in ROLES and sep and rest, 'Not a compiled ACTION heading')
        plain.append(rest)
    return plain


def prepare():
    base = READ(original.PIN)
    require(sha(base) == READ(original.REGISTRATION)['freeze'] == ORIGINAL, 'Original freeze changed')
    require(base['service'] == ext.PROBE.read_reference()[1] and base['model'] == ext.ALIAS,
            'Model service changed')
    for path, digest in base['files'].items():
        require(sha((original.HERE/path).read_bytes()) == digest, 'Original registered source changed')
    cards = base['cards']
    require(len(cards) == 31 and all(c['uid'] == u and c['domain'] == BENCH for u,c in cards.items())
            and len({c['group'] for c in cards.values()}) == 8, 'Wrong development panel')
    context = original.transfer_context(cards)
    require(sha(context) == base['native_context'], 'Native score scope changed')
    with draws(original.HERE, original.RUN, base, False) as donor:
        archive = Capture(donor)
        settled = original.trial(base, context, archive)
    require(settled == READ(original.SETTLED), 'Old deliverables or grades did not replay')
    old = {(r['uid'], r['method']): r for r in settled['rows']}
    grades, _ = historical_transfer(cards)
    gate = {u: grades[u, GATE] for u in cards}
    views, jobs = {}, {}
    order = sorted(cards, key=lambda u: sha(['repair-roles-v1',u]))
    for index, u in enumerate(order):
        writer = cards[u]['dynamic_wire']
        packet = json.loads(writer['messages'][1]['content'])
        prior = old[u,'ACTION']
        preparation = archive.preparations[u]
        notes, _ = audit_briefs.repair(packet, preparation)
        original_notes = prior['compiled_brief']
        if original_notes is not None:
            require(notes == original_notes, 'Previously valid brief changed')
            status = 'original_valid'
        else:
            status = 'recovered' if notes is not None else 'no_request'
        variants = {a: final_wire(writer, original_notes) for a in ARMS}
        if status == 'recovered':
            variants = {ARMS[0]: final_wire(writer, notes), ARMS[1]: final_wire(writer, strip_roles(notes))}
            for a in ARMS if index % 2 == 0 else reversed(ARMS):
                wire = variants[a]
                data = json.loads(wire['messages'][1]['content'])
                expected = notes if a == ARMS[0] else strip_roles(notes)
                require(data.pop('private_letter_brief') == expected and data == packet
                        and wire['messages'][0] == variants[ARMS[0]]['messages'][0]
                        and {k:v for k,v in wire.items() if k!='messages'} ==
                            {k:v for k,v in writer.items() if k!='messages'},
                        'Paired writer controls differ')
                require(sha(wire) not in {old[u,b]['actor_request_sha256'] for b in original.ARMS},
                        'Changed writer would repeat an old physical call')
                jobs[u,a] = wire
        else:
            require(all(sha(w) == prior['actor_request_sha256'] for w in variants.values()), 'Unchanged wire differs')
        views[u] = {'status':status,'action_receipt_sha256':sha(preparation),
                    'writer_sha256':{a:sha(w) for a,w in variants.items()}}
        require(all(cell(cards[u],old[u,b]) is not None for b in original.ARMS), 'Archived outcome is incomplete')
    require(Counter(v['status'] for v in views.values()) == {'original_valid':5,'no_request':1,'recovered':25}
            and len(jobs) == len({sha(w) for w in jobs.values()}) == 50, 'Unexpected changed-wire scope')
    dependencies = [Path(__file__).resolve(), HERE/'trial.sh', HERE/'PROTOCOL.md',
                    original.HERE/'audit_briefs.py', original.HERE/'letter_outcomes.py',
                    HERE.parent/'b2_empty_task_compiler_v1/composition_replay.py',
                    HERE.parent/'routed_expert_extension_roster_v1/summarize_extension.py',
                    HERE.parent/'b2_closed_writer_regression_v1/receipts.py',
                    HERE.parent/'decision_visibility_v42/transfer_execution.py',
                    HERE.parent/'counterfactual_decision_v41/run_v41.py',
                    HERE.parent/'all_a_visibility_score_probe_v1/probe.py',
                    HERE.parent/'generalist_compute_control_v1/run.sh']
    pin = {'cards':views,'original':ORIGINAL,'settlement':sha(settled),'service':base['service'],'model':base['model'],
           'native_context':sha(context),'strong_gate':sha(gate),'ordered_writers':sha([[u,a,sha(w)] for (u,a),w in jobs.items()]),
           'files':{str(p.relative_to(HERE.parent)):sha(p.read_bytes()) for p in dependencies},
           'limits':{WRITE:len(jobs),GRADE:6*len(jobs)}}
    return pin, cards, context, old, gate, jobs, archive.grades


class NativeGrades:
    """Reuse a same-letter exact native grader call before issuing any new request."""
    def __init__(self, engine, cached):
        self.engine, self.cached = engine, cached
        self.reused = []

    def stage(self, stage, jobs, score):
        require(stage == GRADE and score, 'Unexpected downstream stage')
        found, missing = {}, {}
        for key, wire in jobs.items():
            digest = sha(wire)
            if (key[0], digest) in self.cached:
                found[key] = self.cached[key[0],digest]
                self.reused.append([*key, digest])
            else:
                missing[key] = wire
        return {**found, **self.engine.stage(stage, missing, score=True)}


def execute(bundle, engine):
    pin, cards, context, old, _, jobs, cache = bundle
    require(all(sha(w) == pin['cards'][u]['writer_sha256'][a] for (u,a),w in jobs.items()),
            'Physical writer request changed')
    replies = engine.stage(WRITE, jobs)
    fresh = []
    for (u,a), wire in jobs.items():
        c, receipt = cards[u], replies[u,a]
        packet = json.loads(wire['messages'][1]['content'])
        row = ext.SHARED['make_target'](c,a,receipt,wire,packet,a)
        raw = receipt['answer']
        answer = guarded_delivery(raw,c['permissions'],c['sources']) if receipt['status']=='OK' else None
        row.update(raw_answer=raw, answer=answer, answer_sha256=sha(answer) if answer is not None else None,
                   compiled_brief=packet['private_letter_brief'], brief_status='RECOVERED')
        fresh.append(row)
    grader = NativeGrades(engine, cache)
    with patch.object(ext.TRANSFER, 'context', context.__getitem__):
        ext.score_transfer(fresh, BENCH, grader)
    reused = [dict(old[u,'ACTION'], method=a) for u in cards if (u,ARMS[0]) not in jobs for a in ARMS]
    rows = fresh + reused
    require(len(rows) == len({(r['uid'],r['method']) for r in rows}) == 62, 'Incomplete assignment')
    return {'freeze':sha(pin),'rows':rows,'old_action_slots':[[r['uid'],r['method']] for r in reused],
            'exact_grade_reuse':grader.reused,'dispatch':engine.stats,
            'physical_origins':engine.origins,'ledger':engine.ledger}


def summarize(bundle, result):
    pin, cards, _, old, gate, _, _ = bundle
    cells = {(u,GATE):value for u,value in gate.items()}
    for (u,a),r in old.items():
        cells[u,a] = cell(cards[u],r)
    for r in result['rows']:
        cells[r['uid'],r['method']] = cell(cards[r['uid']],r)
    names = (*ARMS, 'ACTION', 'ORDINARY', GATE)
    summaries = {}
    for name, cohort in [('all',list(cards.values())),
                         ('recovered',[cards[u] for u in cards if pin['cards'][u]['status']=='recovered'])]:
        paired = metrics.common(cohort,cells,names)
        paired['profiles'] = len({c['group'] for c in cohort})
        paired['missing'] = {a:sum(cells[c['uid'],a] is None for c in cohort) for a in names}
        summaries[name] = paired
    return {'freeze':sha(pin),'paired':summaries, 'reused_action_assignments':len(result['old_action_slots']),
            'exact_old_grades_reused':len(result['exact_grade_reuse']), 'cost':{
                s:usage([r for r in result['ledger'] if r['unit']['stage']==s]) for s in pin['limits']}}


def registration(pin):
    return {'freeze':sha(pin),'original_freeze':ORIGINAL,'model':pin['model'],'allocated':31,'profiles':8,
            'dispositions':dict(Counter(v['status'] for v in pin['cards'].values())),
            'new_preparations':0,'limits':pin['limits'],'ordered_writers':pin['ordered_writers'],
            'wire_and_receipt_inventory':sha(pin['cards']),'source_sha256':pin['files']}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=('freeze','check','smoke','run','read'))
    parser.add_argument('--registration')
    args = parser.parse_args()
    os.umask(0o077)
    if args.action != 'run':
        sys.addaudithook(original.offline)
    else:
        require(REG.is_file() and args.registration == READ(REG)['freeze'], 'Supply exact registered digest')
    bundle = prepare()
    pin = bundle[0]
    reg = registration(pin)
    PRIVATE.mkdir(mode=0o700,parents=True,exist_ok=True)
    with ext.PROBE.runner_lock(RUN/'runner.lock'):
        if args.action == 'freeze':
            ext.PROBE.freeze(PIN,pin)
            ext.PROBE.freeze(REG,reg)
        require(READ(PIN)==pin and READ(REG)==reg, 'Registration changed')
        if args.action == 'smoke':
            smoke(bundle)
        if args.action == 'run' and not SETTLED.exists():
            with draws(HERE,RUN,pin,True) as engine:
                ext.PROBE.freeze(SETTLED,execute(bundle,engine))
        if args.action in ('read','run'):
            with draws(HERE,RUN,pin,False) as engine:
                result = execute(bundle,engine)
                require(result==READ(SETTLED), 'Offline replay differs from physical settlement')
                require(len(list(RUN.glob('*/visible/*/record.json')))==len(engine.ledger),
                        'Extra or missing physical receipts')
                reg = summarize(bundle,result)
    print(json.dumps(reg,sort_keys=True,indent=2))


def smoke(bundle):
    """Substitute archived ACTION texts on changed wires to test native grade cache and inherited deliveries."""
    pin, cards, _, old, _, _, _ = bundle
    class Fixture:
        ledger, origins, stats = [], {}, {}

        def stage(self, stage, jobs, score=False):
            if stage == WRITE:
                return {(u,a): {'answer':old[u,'ACTION']['raw_answer'],'status':'OK','request_sha256':sha(w)}
                        for (u,a),w in jobs.items()}
            require(stage==GRADE and not jobs, 'Known final text did not reuse every native grade')
            return {}
    result = execute(bundle,Fixture())
    require(len(result['exact_grade_reuse'])==300 and len(result['old_action_slots'])==12,
            'Fixture failed to test complete archive reuse')
    for r in result['rows']:
        prior = old[r['uid'],'ACTION']
        require(all(r[k]==prior[k] for k in ('answer','raw_scores','score','judge_statuses')),
                'Fixture changed known final delivery or author grades')
    summary = summarize(bundle,result)
    require(summary['paired']['all']['paired']==len(cards)==31 and summary['paired']['recovered']['paired']==25,
            'Wrong native denominators in fixture')
    # A missed cache entry must reach the registered score stage and keep its request binding.
    class Missing:
        def stage(self, stage, jobs, score):
            require(stage==GRADE and score and len(jobs)==1, 'Wrong physical miss')
            return {key:{'status':'FIXTURE_FAILURE','answer':None,'request_sha256':sha(wire)} for key,wire in jobs.items()}
    key = (next(iter(cards)),'ROLE/BenchAttr0')
    test = NativeGrades(Missing(),{}).stage(GRADE,{key:{'model':pin['model']}},True)
    require(test[key]['status']=='FIXTURE_FAILURE', 'Failed grade was lost')


if __name__ == '__main__':
    main()
