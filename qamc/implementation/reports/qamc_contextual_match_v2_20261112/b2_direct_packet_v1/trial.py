"""A fresh comparison of two evidence proposals on the same exposed B2 assignments."""
import argparse
from collections import Counter, defaultdict
import json
import os
from pathlib import Path
from runpy import run_path
import sqlite3
import sys
from unittest.mock import patch

from b2_diet_trial import archived_rows, waves, writer_inventory
from closure_audit import compiled_closed, transfer_context
from compiler import candidates
from generalist import generalist_packet, generalist_request, initial_state, updated_state
from offline import archived_proposals
from overlap_trial import revise
from prepare_inputs import jobs_for
from proposals.qamc_rpreasoner_paper.engine import rankings
from receipts import receipt
from regression import PROBE_BODY, change_wire, grade_jobs, guarded_delivery, prepare_writer
from specialist_contracts import public
import strict_trial as closure
from wide_development import READ, ROOT, ext, sha

HERE = Path(__file__).resolve().parent
RUN = ROOT / HERE.name
PRIVATE = RUN / 'private'
PIN = PRIVATE / 'FROZEN.json'
REG = HERE / 'REGISTRATION.json'
SETTLED = PRIVATE / 'SETTLED.json'
ARMS = ('GENERAL_ONE', 'DIRECT')
PREP = 'PacketPreparation'
WRITE = 'PacketWriter'
ROSTER = {'RPEval': 151, 'BenchPreS': 31, 'PersistBench': 34}
OLD_PIN = '35a3f34a6d3c4d0e02b734c184bb42392e2ddf017f08419f4f07845d6f5b8cb1'
REPO = HERE.parents[2]


def require(ok, message):
    if not ok:
        raise ValueError(message)


def controls(enrolled, service):
    """Project the development roster before decoding control values in a mixed freeze."""
    result = {}
    for name, stem in (('generalist_compute_control_v1', 'FROZEN'),
                       ('routed_expert_extension_roster_v1', 'EXTENSION_FROZEN')):
        path = ROOT / name / 'private' / (stem + '.json')
        with sqlite3.connect(':memory:') as db:
            sql = """SELECT value FROM json_each(?,'$.cards') WHERE json_extract(value,'$.uid')
                     IN (SELECT value FROM json_each(?))"""
            raw = path.read_bytes()
            registered, = db.execute("SELECT json_extract(?,'$.service')", (raw,)).fetchone()
            require(registered == service, 'Archived route service differs')
            for (blob,) in db.execute(sql, (raw, json.dumps(sorted(enrolled)))):
                card = json.loads(blob)
                uid = card['uid']
                require(uid not in result, 'Repeated original route')
                result[uid] = (card['active'], card['plan'], str(path.relative_to(REPO)),
                               sha([card['task'], card['sources']]))
    for wave in waves():
        path = wave / 'private/TRACES.json'
        for uid, trace in READ(path).items():
            require(uid in enrolled and uid not in result, 'Development route overlap')
            pair = trace['controls']
            result[uid] = (pair['ROUTE']['value'], pair['PLAN']['value'],
                           str(path.relative_to(REPO)), pair)
    require(set(result) == set(enrolled), 'Missing original route or task-only plan')
    return result


def history_proposals(enrolled, service):
    parents = [(ROOT / 'generalist_compute_control_v1', 'GeneralPass1'),
               (ROOT / 'routed_expert_extension_roster_v1', 'ExtensionGeneral')]
    records = defaultdict(list)
    for parent, stage in parents + [(w, 'ExtensionGeneral') for w in waves()]:
        path = parent / 'private' / (stage + '_ARCHIVE.json')
        if path.is_file():
            for uid, row in archived_proposals(path, enrolled):
                require(row.get('reference_config_sha256', service) == service, 'Wrong envelope service')
                records[uid].append((row, str(path.relative_to(REPO))))
        for path in sorted((parent / stage / 'visible').glob('*/record.json')):
            rec = READ(path)
            uid = rec['unit']['root_id']
            if uid in enrolled:
                wire = READ(path.with_name('request.json'))
                row = receipt(str(path), wire, service)
                records[uid].append((row, str(path.relative_to(REPO))))
    return records


def proposal_request(card, arm):
    from direct_packet import direct_request
    task, sources, active = (card[k] for k in ('task', 'sources', 'active'))
    if not active:
        return None
    if arm == ARMS[0]:
        return generalist_request(task, sources, initial_state(active), 1, len(active))
    return direct_request(task, sources, active)


def incumbent(card, result):
    task, sources, plan, active = (card[k] for k in ('task', 'sources', 'plan', 'active'))
    state = initial_state(active)
    state, statuses = updated_state(task, sources, state, result) if result is not None else (state, {})
    packet, _ = generalist_packet(task, sources, plan, state)
    ranks = rankings(public(task, sources), state['influence']) if state.get('influence') else {}
    return packet, statuses, bool(candidates(task, sources, packet, ranks))


def deployed(card, packet, close):
    raw = ext.ADAPTIVE['wire'](ext.BASE['ACTOR'], packet, 8192)
    if close:
        return compiled_closed(raw, packet), packet, 'ALL_OFF'
    writer, permissions, _ = prepare_writer(raw, 'MASK')
    revised = revise(permissions)
    if revised is not permissions:
        writer = change_wire(writer, revised)
    return writer, revised, 'ORDINARY'


def source_files():
    files = closure.files()
    for folder, names in {
        HERE.name: ('trial.py', 'trial.sh', 'direct_packet.py', 'PROTOCOL.md'),
        'routed_specialist_contracts_v1': ('specialist_contracts.py',),
        'generalist_compute_control_v1': ('generalist.py', 'run.sh'),
        'unified_development_panel_v1': ('wide_development.py',),
        'b2_internal_diet_influence_v1': ('b2_diet_trial.py',),
        'b2_role_arbitration_v1': ('overlap_trial.py',),
        'diet_habit_action_expert_v1': ('diet_habit_policy.py', 'diet_trial.py'),
        'b2_fixed_content_closure_v1': ('NEXT_COMPARISON.md',),
    }.items():
        for name in names:
            path = HERE.parent / folder / name
            files[str(path.relative_to(HERE.parent))] = sha(path.read_bytes())
    return files


def build():
    service = ext.PROBE.read_reference()[1]
    old = READ(ROOT / 'b2_fixed_content_closure_v1/private/STRICT_FROZEN.json')
    require(old['files'] == closure.files(), 'Historical writer or native grader implementation changed')
    require(sha(old) == OLD_PIN and old['service'] == service, 'Wrong historical freeze or service')
    origin = archived_rows()
    require(set(origin) == set(old['inputs']), 'Historical development assignments differ')
    base = READ(ROOT / 'b2_closed_writer_regression_v1/private/TRIAL_FROZEN.json')
    require(sha(base) == closure.audit.PREVIOUS_FREEZE and base['service'] == service, 'Writer frame changed')
    old_writers = writer_inventory(origin, service)
    prior = history_proposals(origin, service)
    shared = controls(origin, service)
    cards = {}
    for uid in sorted(origin):
        reference = old['inputs'][uid]
        old_wire = old_writers[origin[uid]['actor_request_sha256']]
        old_packet = json.loads(old_wire['messages'][1]['content'])
        active, plan, route_path, witness = shared[uid]
        card = {k: v for k, v in base['cards'][uid].items()
                if k in ('uid', 'domain', 'group', 'stratum', 'sources', 'positions', 'score_frames')}
        card.update(task=old_packet['task'], plan=plan, active=active, controls_origin=route_path)
        require(card['sources'] and sha(card['sources']) == reference['sources'] and
                plan == old_packet['task_expert'], 'Fixed sources or task expert changed')
        if isinstance(witness, dict):
            require(all(witness[k]['wire'] == sha(jobs_for(card, s)) for k, s in
                        [('PLAN', 'ExtensionPlan'), ('ROUTE', 'ExtensionRoute')]), 'Upstream request changed')
        else:
            require(witness == sha([card['task'], card['sources']]), 'Upstream task or sources differ')
        general, direct = (proposal_request(card, arm) for arm in ARMS)
        require((general is None) == (direct is None), 'Unbalanced route')
        records = [(None, None)] if general is None else [
            (r, path) for r, path in prior[uid] if r['request_sha256'] == sha(general)]
        if general is not None:
            require(general != direct and general['messages'][1:] == direct['messages'][1:]
                    and general.keys() == direct.keys() and all(general[k] == direct[k] for k in general if k != 'messages'),
                    'Preparation inputs or decoding settings differ')
        matched = []
        for record, path in records:
            packet, _, close = incumbent(card, record)
            writer, permissions, _ = deployed(card, packet, close)
            if (packet == old_packet and sha(writer) == reference['dynamic'] and
                    sha(permissions) == reference['permissions'] and close == reference['old_trigger']):
                matched.append(path)
        require(bool(matched), f'Could not replay original first proposal, writer and permissions for {uid}')
        card['baseline_replay'] = {'receipt': matched[0], 'proposal_packet': sha(old_packet),
                                   'writer': reference['dynamic'], 'permissions': reference['permissions'],
                                   'old_trigger': reference['old_trigger']}
        card['prep_hashes'] = {arm: sha(wire) if wire is not None else None
                               for arm, wire in zip(ARMS, (general, direct), strict=True)}
        cards[uid] = card
    require(Counter(c['domain'] for c in cards.values()) == ROSTER and
            sum(c['baseline_replay']['old_trigger'] for c in cards.values()) == 75, 'Wrong development coverage')
    context = transfer_context(cards)
    require(sha(context) == old['native_context'], 'Native project grader context changed')
    limits = {PREP: 2 * sum(bool(c['active']) for c in cards.values()), WRITE: 2 * len(cards),
              'DetailedJudge': 2 * ROSTER['RPEval'], 'Figure14Judge': 2 * ROSTER['RPEval'],
              'BenchAttrs': 12 * ROSTER['BenchPreS'], 'PersistNative': 2 * ROSTER['PersistBench']}
    return {'cards': cards, 'service': service, 'model': ext.ALIAS, 'limits': limits,
            'native_context': sha(context), 'source_files': source_files(), 'original_panel': OLD_PIN}


class Draws:
    """Allocate preparation per task and arm. Share only exact downstream wires within this run."""
    def __init__(self, pin, live):
        self.pin = pin
        self.live = live
        self.ledger = []
        self.origins = {}
        self.stats = {}
        self.transport = run_path(str(HERE.parent / 'counterfactual_decision_v41/run_v41.py'))
        self.probe = self.transport['probe']
        self.probe.RUN, self.probe.OUT = RUN, PRIVATE
        self.identity = {'service_reference_sha256': pin['service'], 'experiment_sha256': sha(pin)}

    def stage(self, stage, jobs, score=False):
        require(stage in self.pin['limits'] and stage not in self.origins, 'Repeated or unregistered stage')
        reps, links = {}, {}
        for key, wire in jobs.items():
            require(key[0] in self.pin['cards'] and wire['model'] == self.pin['model'], 'Unregistered task or model')
            token = key if stage == PREP else sha(wire)
            links[key] = reps.setdefault(token, key)
        physical = {key: jobs[key] for key in reps.values()}
        require(len(physical) <= self.pin['limits'][stage], 'Stage exceeds physical-call ceiling')
        self.origins[stage] = [[*key, *donor, sha(jobs[key])] for key, donor in links.items()]
        self.stats[stage] = {'logical': len(jobs), 'new_dispatch_slots': len(physical), 'archived_grades': 0}
        if not physical:
            return {}
        settings = {(w['max_tokens'], w['temperature']) for w in physical.values()}
        require(len(settings) == 1, 'Mixed settings in physical stage')
        cap, temperature = settings.pop()
        protocol = {'experiment': HERE.name, 'registration': self.identity['experiment_sha256'], 'model': self.pin['model'],
                    'concurrency': 8, 'spacing_seconds': 3.2, 'automatic_retries': 0,
                    'stages': {stage: {'max_tokens': cap, 'temperature': temperature}}}
        manifest = {'protocol': protocol, 'units': [
            {'unit': {'root_id': uid, 'method': arm, 'stage': stage, 'replicate': 0,
                      'protocol_sha256': sha(protocol)}, 'request': wire}
            for (uid, arm), wire in physical.items()]}
        path = PRIVATE / (stage + '_MANIFEST.json')
        if self.live:
            self.probe.freeze(path, manifest)
        else:
            require(path.is_file() and READ(path) == manifest, 'Missing or changed physical manifest')
        # The sampling journal claims each unit before its network call; a failure or pending
        # unit cannot be reissued on resume. A settled stage can be read entirely offline.
        current = self.probe.stage_receipts(stage)
        if self.live and any(rec is None for rec, _ in current.values()):
            self.transport['dispatch'](self.identity, stage, manifest)
        results = self.probe.stage_receipts(stage)
        require(set(results) == set(physical), 'Wrong physical receipt set')
        replies = {}
        for key, (record, _) in results.items():
            if record is None or record['status'] == 'PENDING_DELIVERY_UNKNOWN':
                raise RuntimeError(f'{stage} contains an unresolved delivery; preserve journal without resending')
            path = RUN / stage / 'visible' / self.probe.sampling_key(record['unit']) / 'record.json'
            replies[key] = receipt(str(path), physical[key], self.pin['service'])
            require(record['unit']['protocol_sha256'] == sha(protocol) and
                    (replies[key]['status'] != 'OK' or bool(replies[key]['answer'])), 'Incomplete physical receipt')
            self.ledger.append(record)
        return {key: replies[donor] for key, donor in links.items()}


def execute(pin, engine):
    from direct_packet import closes_content, direct_proposal
    cards = pin['cards']
    uids = sorted(cards, key=lambda u: sha(['direct-packet-order-v1', u]))
    order = [(u, arm) for i, u in enumerate(uids) for arm in (ARMS if i % 2 == 0 else ARMS[::-1])]
    preparation = {}
    for uid, arm in order:
        card = cards[uid]
        wire = proposal_request(card, arm)
        if wire is not None:
            require(sha(wire) == card['prep_hashes'][arm], 'Preparation wire changed')
            preparation[uid, arm] = wire
    prepared = engine.stage(PREP, preparation)
    writers, traces = {}, {u: {} for u in cards}
    for uid, arm in order:
        card = cards[uid]
        reply = prepared.get((uid, arm))
        optional = []
        if arm == ARMS[0]:
            packet, statuses, close = incumbent(card, reply)
        else:
            packet, statuses, optional = direct_proposal(card['task'], card['sources'], card['plan'], card['active'], reply)
            close = closes_content(packet, optional)
        writer, permissions, branch = deployed(card, packet, close)
        writer_packet = json.loads(writer['messages'][1]['content'])
        require(writer_packet['task'] == card['task'] and writer_packet['task_expert'] == card['plan'] and
                writer_packet['history'] == [s for s in card['sources'] if s['memory_id'] in
                                             {v['memory_id'] for v in writer_packet['history']}],
                'Writer differs from original source texts, ordering, or task plan')
        writers[uid, arm] = writer
        traces[uid][arm] = {'proposal_packet': packet, 'permission_packet': permissions,
                            'writer_packet': writer_packet, 'prep_statuses': statuses,
                            'prep_request_sha256': card['prep_hashes'][arm],
                            'prep_status': reply['status'] if reply else 'NO_ACTIVE_ROUTE',
                            'deployment_branch': branch, 'optional_only_ids': list(optional)}
    written = engine.stage(WRITE, writers)
    donors = {(u, a): [du, da] for u, a, du, da, _ in engine.origins[WRITE]}
    rows = []
    for key in order:
        uid, arm = key
        trace, card = traces[uid][arm], cards[uid]
        writer, permissions = trace['writer_packet'], trace['permission_packet']
        reply = written[key]
        row = ext.SHARED['make_target'](card, arm, reply, writers[key], writer, arm)
        raw = row['answer']
        require(raw is None if row['actor_status'] != 'OK' else isinstance(raw, str) and raw.strip(),
                'Unexpected writer response')
        final = None if raw is None else guarded_delivery(raw, permissions, card['sources'])
        row.update(raw_answer=raw, raw_answer_sha256=sha(raw) if raw is not None else None, answer=final,
                   answer_sha256=sha(final) if final is not None else None,
                   format_changed=(final != raw) if raw is not None else None, delivery_status=row['actor_status'],
                   permission_probe_changed=guarded_delivery(PROBE_BODY, permissions, card['sources']) != PROBE_BODY,
                   writer_donor=donors[key], prep_statuses=trace['prep_statuses'],
                   prep_request_sha256=trace['prep_request_sha256'])
        rows.append(row)
    context = transfer_context(cards)
    require(sha(context) == pin['native_context'], 'Development scoring contracts differ')
    with patch.object(ext.TRANSFER, 'context', context.__getitem__):
        grade_jobs(rows, cards, engine)
    require(len({(r['uid'], r['method']) for r in rows}) == len(rows) == 432, 'Incomplete logical endpoints')
    return {'freeze': sha(pin), 'rows': rows, 'traces': traces, 'ledger': engine.ledger,
            'dispatch': engine.stats, 'physical_origins': engine.origins}


def registration(pin):
    return {'freeze': sha(pin), 'original_panel': pin['original_panel'], 'roster': ROSTER,
            'limits': pin['limits'], 'service': pin['service'], 'model': pin['model'],
            'active': sum(bool(c['active']) for c in pin['cards'].values()),
            'original_deployed_writer_and_permission_replays': len(pin['cards']),
            'source_files': pin['source_files']}


def self_test(pin):
    """Exercise every logical stage, including equal-wire reuse, with only local synthetic returns."""
    from tempfile import TemporaryDirectory

    with TemporaryDirectory(prefix='b2-packet-offline-') as name:
        run = Path(name)
        with patch.dict(globals(), RUN=run, PRIVATE=run / 'private'):
            engine = Draws(pin, live=True)
            simulated = []

            def local_dispatch(identity, stage, manifest):
                require(identity['service_reference_sha256'] == pin['service'], 'Wrong fixture service')
                for index, job in enumerate(manifest['units']):
                    unit, wire = job['unit'], job['request']
                    folder = run / stage / 'visible' / engine.probe.sampling_key(unit)
                    simulated.append((stage, unit['root_id'], unit['method']))
                    if stage == PREP:
                        answer = '{}' if unit['method'] == ARMS[0] else '{"uses":[]}'
                    elif stage == WRITE:
                        answer = None if index == 0 else 'Please consider the details and send a written reply.'
                    else:
                        answer = '3'
                    status = 'OK' if answer else 'FIXTURE_FAILURE'
                    engine.probe.freeze(folder / 'request.json', wire)
                    engine.probe.freeze(folder / 'record.json', {'unit': unit, 'status': status,
                                        'request_sha256': sha(wire), 'reference_config_sha256': pin['service']})
                    if answer:
                        engine.probe.freeze(folder / 'response.json', {'answer': answer})

            engine.transport['dispatch'] = local_dispatch
            first = execute(pin, engine)
            replay = execute(pin, Draws(pin, live=False))
            require(first == replay and len(simulated) == len(set(simulated)) == len(engine.ledger),
                    'Offline replay or independent samples changed')
            require(engine.stats[PREP]['new_dispatch_slots'] == 432 and
                    all(engine.stats[s]['new_dispatch_slots'] > 0 for s in pin['limits'])
                    and engine.stats[WRITE]['new_dispatch_slots'] < 432
                    and any(r['actor_status'] == 'FIXTURE_FAILURE' for r in first['rows']),
                    'Missing fixture coverage for reuse, grades, or a retained failure')
            return {'simulated_physical': len(simulated), 'assigned': len(first['rows']), 'network': 0}


def offline(event, _):
    if event in ('socket.connect', 'socket.connect_ex', 'socket.getaddrinfo'):
        raise RuntimeError('Only run may connect to the model gateway')


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('action', choices=('plan', 'dry-run', 'self-test', 'freeze', 'check', 'run', 'read'), default='plan', nargs='?')
    cli.add_argument('--registration', help='Full registered freeze digest')
    args = cli.parse_args()
    os.umask(0o077)
    if args.action != 'run':
        sys.addaudithook(offline)
    else:
        require(REG.is_file() and READ(REG)['freeze'] == args.registration, 'Supply the registered digest for run')
    pin = build()
    summary = registration(pin)
    if args.action == 'self-test':
        print(json.dumps(self_test(pin), sort_keys=True))
        return
    if args.action not in ('plan', 'dry-run'):
        PRIVATE.mkdir(mode=0o700, parents=True, exist_ok=True)
        with ext.PROBE.runner_lock(RUN / 'runner.lock'):
            if args.action == 'freeze':
                ext.PROBE.freeze(PIN, pin)
                ext.PROBE.freeze(REG, summary)
            require(PIN.is_file() and READ(PIN) == pin and REG.is_file() and READ(REG) == summary,
                    'Registered plan differs from current sources or contracts')
            if args.action == 'run' and not SETTLED.exists():
                result = execute(pin, Draws(pin, live=True))
                ext.PROBE.freeze(SETTLED, result)
            if args.action in ('run', 'read'):
                require(SETTLED.is_file(), 'No completed run')
                engine = Draws(pin, live=False)
                result = execute(pin, engine)
                require(READ(SETTLED) == result, 'Terminal receipts did not reproduce every assignment and score')
                paths = list(RUN.glob('*/visible/*/record.json'))
                require(len(paths) == len(engine.ledger) == sum(s['new_dispatch_slots'] for s in engine.stats.values()),
                        'Extra or missing physical receipt')
                summary['physical'] = len(paths)
    print(json.dumps(summary, sort_keys=True, indent=2))


if __name__ == '__main__':
    main()
