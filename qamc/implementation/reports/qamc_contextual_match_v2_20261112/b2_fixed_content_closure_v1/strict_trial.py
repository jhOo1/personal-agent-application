"""Registered ordinary B2 versus fixed content closure on its 216 exposed tasks."""
import argparse
from collections import Counter
from copy import deepcopy
import json
import os
from pathlib import Path
from runpy import run_path
from unittest.mock import patch

import closure_audit as audit
from receipts import receipt
from regression import guarded_delivery, grade_jobs
from score_replay import TRACKS, scored_cell
from wide_development import ROOT, READ, ext, sha

HERE = Path(__file__).resolve().parent
RUN = ROOT / HERE.name
PRIVATE = RUN / 'private'
QUAL = PRIVATE / 'QUALIFICATION.json'
PIN = PRIVATE / 'STRICT_FROZEN.json'
REG = HERE / 'STRICT_REGISTRATION.json'
RESULT = PRIVATE / 'STRICT_SETTLED.json'
WRITER = 'FixedClosedWriter'
POLICIES = ('DYNAMIC', 'CLOSED_E')
STAGES = ('DetailedJudge', 'Figure14Judge', 'BenchAttrs', 'PersistNative')
NATIVE_FIELDS = ('scores', 'score', 'raw_scores', 'judge_statuses', 'grade_origin', 'score_error')
SOURCE = {
    HERE.name: ('strict_trial.py', 'strict_trial.sh', 'closure_audit.py', 'QUALIFICATION_PROTOCOL.md', 'REVIEW_DECISION.md'),
    'b2_closed_writer_regression_v1': ('regression.py', 'receipts.py'),
    'b2_capability_release_v1': ('compiler.py', 'offline.py'),
    'b2_internal_composition_v1': ('b2_composition.py',),
    'b2_open_writer_contract_v1': ('archive.py', 'next_replay.py'),
    'counterfactual_decision_v41': ('run_v41.py',),
    'all_a_visibility_score_probe_v1': ('probe.py',),
    'rpe_rank_actor_cross_v1': ('summarize.py',),
    'routed_presentation_permission_v1': ('trial.py',),
    'routed_expert_extension_roster_v1': ('extension_trial.py',),
    'decision_visibility_v42': ('transfer_execution.py',),
    'b2_writer_depth_selection_v1': ('score_replay.py',),
    'shared_task_expert_v1': ('trial.py', 'summarize.py'),
    'expression_terminal_render_v1': ('render.py',),
    'scoped_constructive_planning_v1': ('study.py',),
    'authority_compilation_v1': ('run_authority.py',),
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def files():
    return {folder + '/' + name: sha((HERE.parent / folder / name).read_bytes())
            for folder, names in SOURCE.items() for name in names}


def target(card, reply):
    """Render once, always starting from the writer's unrendered response."""
    wire = card['closed_wire']
    require(reply['request_sha256'] == sha(wire), 'Writer receipt does not match the registered request')
    packet = json.loads(wire['messages'][1]['content'])
    require(packet['history'] == [] and packet['uses'] == {
        'influence': {'hard_gate_open': False, 'positions': {}}, 'grounding': [], 'expression': {}},
        'Fixed writer unexpectedly sees historical evidence')
    row = ext.SHARED['make_target'](card, 'CLOSED_E', reply, wire, packet, 'CLOSED_E')
    raw = reply.get('answer')
    if reply['status'] == 'OK':
        require(isinstance(raw, str) and bool(raw.strip()), 'Empty successful writer output')
        row['answer'] = guarded_delivery(raw, card['permissions'], card['sources'])
        row['answer_sha256'] = sha(row['answer'])
    else:
        require(raw is None, 'Failed writer has a claimed delivery')
    row['raw_answer'] = raw
    row['raw_answer_sha256'] = None if raw is None else sha(raw)
    row['format_changed'] = None if raw is None else raw != row['answer']
    return row


def same_delivery(a, b):
    return (a['actor_status'], a.get('answer'), a.get('answer_sha256')) == (
        b['actor_status'], b.get('answer'), b.get('answer_sha256'))


def inherited_scores(row, dynamic):
    for key in NATIVE_FIELDS:
        if key in dynamic:
            row[key] = deepcopy(dynamic[key])
    row['native_origin'] = 'identical_same_task_dynamic_delivery'


def slot(stage, name):
    return name.split('/', 1)[1] if '/' in name else stage


def actual_writer(c, rec, service):
    reply = receipt(rec['writer_path'], c['closed_wire'], service)
    row = target(c, reply)
    require((row['actor_status'], row['raw_answer_sha256'], row['answer_sha256']) ==
            (rec['writer_status'], rec['raw_sha256'], rec['delivered_sha256']),
            'Historical writer status, raw output or rendered answer changed')
    return row


def secondary_compact(cards):
    run = ROOT / 'b2_open_writer_contract_v1' / 'private'
    data = READ(run / 'SETTLED.json')
    require(data['freeze'] == audit.OPEN_FREEZE, 'Different compact control experiment')
    rows = {r['uid']: r for r in data['rows'] if r['method'] == 'COMPACT'}
    bases = {r['uid']: r for r in data['rows'] if r['method'] == 'INCUMBENT'}
    require(set(rows) == set(bases) == set(cards), 'Secondary control roster differs')
    for u, c in cards.items():
        require(same_delivery(bases[u], c['dynamic_row']) and
                bases[u]['actor_request_sha256'] == sha(c['dynamic_wire']),
                'Secondary control used a different deployed baseline')
        if rows[u]['actor_status'] == 'OK':
            require(sha(rows[u]['answer']) == rows[u]['answer_sha256'], 'Secondary delivery changed')
    return rows


def verify_dynamic(cards, q, context):
    """Reconstruct each enrolled task's native contracts and bind frozen scores, including failures."""
    targets = [dict(uid=u, method='DYNAMIC', benchmark=c['domain'], stratum=c['stratum'],
                    actor_status=c['dynamic_row']['actor_status'], score=None, answer=c['dynamic_row'].get('answer'))
               for u, c in cards.items() if c['dynamic_row']['actor_status'] == 'OK']
    capture = audit.GradeCapture()
    with patch.object(ext.TRANSFER, 'context', context.__getitem__):
        grade_jobs(targets, cards, capture)
    for (uid, _, field), wire in capture.jobs.items():
        original = q['rows'][uid]['DYNAMIC']
        require(original['grade_request_sha256'][field] == sha(wire), 'Deployed grading request changed')
        path = original['grade_paths'][field]
        require(path is not None, 'Deployed native draw lacks a physical record')
        response = receipt(path, wire, q['service'])
        require(response['status'] == original['grade_statuses'][field] and
                audit.existing_grade(response, cards[uid], field), 'Deployed native draw or parsed result changed')


def prepare(q):
    cards, service = audit.build_cards()
    require(service == q['service'] and set(cards) == set(q['rows']), 'Qualification roster or service differs')
    inputs = audit.inputs(cards)
    require(inputs == q['inputs'], 'Qualified writer controls or cohort changed')
    missing = {}
    limits = Counter({k: 0 for k in (WRITER, *STAGES)})
    for uid, c in cards.items():
        rec = q['rows'][uid]
        base, fixed = rec['DYNAMIC'], rec['CLOSED_E']
        dynamic = c['dynamic_row']
        require(sha(c['dynamic_wire']) == base['writer_request_sha256'] == dynamic['actor_request_sha256']
                and dynamic['actor_status'] == base['writer_status']
                and dynamic.get('answer_sha256') == base['delivered_sha256']
                and (dynamic.get('answer') is None or sha(dynamic['answer']) == dynamic['answer_sha256']),
                'Original deployed answer differs from qualification')
        require(sha(c['closed_wire']) == fixed['writer_request_sha256'] and
                sha(c['permissions']) == rec['permission_packet_sha256'] and
                sha(c['sources']) == rec['fixed_sources_sha256'], 'Fixed request or authorization changed')
        if fixed['writer_path'] is None:
            require(fixed['writer_status'] == 'NO_EXACT_RECEIPT', 'Unbound failed writer cannot be reissued')
            missing.setdefault(sha(c['closed_wire']), uid)
        else:
            archived = actual_writer(c, fixed, service)
            if same_delivery(archived, dynamic) or archived['actor_status'] != 'OK':
                continue
        for field in audit.GRADE_FIELDS[c['domain']]:
            if fixed['grade_statuses'][field] in ('NO_EXACT_RECEIPT', 'NO_DELIVERED_WRITER'):
                stage = {'BenchPreS': 'BenchAttrs', 'PersistBench': 'PersistNative'}.get(c['domain'], field)
                limits[stage] += 1
    projections = q['summary']['scopes']['all']['all']['CLOSED_E']
    for stage in STAGES:
        shared = (projections['distinct_unobserved_known_grade_requests'].get(stage, 0)
                  + projections['grade_upper_for_shared_future_outputs'].get(stage, 0))
        require(shared <= limits[stage], 'Impossible physical grade projection')
        limits[stage] = shared
    require(len(missing) == projections['distinct_unobserved_writer_requests'], 'Writer budget mismatch')
    limits[WRITER] = len(missing)
    frames = {u: sha([c['dynamic_row'], c.get('score_frames'), c.get('positions'), c['stratum']])
              for u, c in cards.items()}
    context = audit.transfer_context(cards)
    verify_dynamic(cards, q, context)
    pin = {'service': service, 'qualification': sha(q), 'qualification_registration': q['registration'],
           'files': files(), 'inputs': inputs, 'frames': frames, 'compact_rows': sha(secondary_compact(cards)),
           'native_context': sha(context), 'limits': dict(limits),
           'writer_representatives': missing}
    return pin, cards


def registration(pin):
    return {'freeze': sha(pin), 'qualification': pin['qualification'], 'qualification_registration': pin['qualification_registration'],
            'source_files': pin['files'], 'service': pin['service'], 'enrolled': len(pin['inputs']),
            'limits': pin['limits'], 'writer_budget_is_physical': True,
            'grade_limits_include_unknown_draft_outcomes': True}


class Grader:
    def __init__(self, q, cards, engine, output_rows):
        self.q = q
        self.cards = cards
        self.engine = engine
        self.output = output_rows
        self.provenance = {}

    def stage(self, stage, jobs, score=False):
        require(score and stage in STAGES and all(u in self.cards for u, _ in jobs), 'Unexpected grader request')
        cache = PRIVATE / ('STRICT_' + stage + '_REFS.json')
        known, unknown, retained = {}, {}, {}
        for key, wire in jobs.items():
            uid, method = key
            field = slot(stage, method)
            fixed = self.q['rows'][uid]['CLOSED_E']
            digest = sha(wire)
            old = fixed['grade_request_sha256'].get(field)
            if old is None:
                require(fixed['writer_path'] is None, 'Previously graded writer lost its frame')
                unknown[key] = wire
                continue
            require(old == digest and fixed['delivered_sha256'] == self.output[uid]['answer_sha256'],
                    'Audited grading request or delivered text changed')
            path = fixed['grade_paths'][field]
            state = fixed['grade_statuses'][field]
            if path:
                known[key] = path
            elif state != 'NO_EXACT_RECEIPT':
                retained[key] = {'status': state, 'answer': None, 'request_sha256': digest}
        if not cache.exists():
            require(not isinstance(self.engine, ReceiptReplay), 'Missing bound grade reference snapshot')
            discoveries = new_grade_references(unknown, self.q['service'], self.cards)
            ext.PROBE.freeze(cache, [[*key, sha(unknown[key]), path] for key, path in sorted(discoveries.items())])
        refs = dict(known)
        for u, a, h, path in READ(cache):
            require((u, a) in unknown and h == sha(unknown[u, a]), 'Frozen discovered grade changed')
            refs[u, a] = path
        historical = dict(retained)
        for key, path in refs.items():
            reply = receipt(path, jobs[key], self.q['service'])
            if key in known:
                uid, method = key
                require(reply['status'] == self.q['rows'][uid]['CLOSED_E']['grade_statuses'][slot(stage, method)],
                        'Frozen grade status changed')
            historical[key] = reply
        reps, aliases = {}, {}
        for k, wire in jobs.items():
            if k not in historical:
                aliases[k] = reps.setdefault(sha(wire), k)
        unique = {k: jobs[k] for k in reps.values()}
        require(len(unique) <= self.engine.strict_limits[stage], 'New grades would exceed registered limit')
        fresh = self.engine.stage(stage, unique)
        self.provenance[stage] = {'requests': len(jobs), 'archived': len(refs), 'retained_unbound': len(retained),
                                  'cross_uid_archive_assignments': sum(READ(ROOT.parents[1] / path)['unit']['root_id'] != key[0]
                                                                      for key, path in refs.items()),
                                  'new_physical': len(unique),
                                  'cross_uid_new_assignments': sum(k[0] != v[0] for k, v in aliases.items()),
                                  'references': [[*k, v] for k, v in refs.items()],
                                  'assigned': [[*k, *v, sha(jobs[k])] for k, v in aliases.items()]}
        return historical | {k: fresh[v] for k, v in aliases.items()}


def live_dispatch(pin):
    cls = run_path(str(HERE.parent / 'scoped_constructive_planning_v1/study.py'))['Dispatch']
    cls.__init__.__globals__.update(RUN=RUN, PRIVATE=PRIVATE)
    return cls(pin)


class ReceiptReplay:
    """Rebuild fresh endpoint assignments from this experiment's terminal physical records."""
    def __init__(self, pin):
        self.service = pin['service']
        self.records = {}
        self.ledger = []
        self.stats = {}
        for path in RUN.glob('*/visible/*/record.json'):
            record = READ(path)
            unit = record['unit']
            key = (unit['stage'], unit['root_id'], unit['method'])
            require(key not in self.records and unit['root_id'] in pin['inputs'] and
                    unit['stage'] == path.parents[2].name and unit['replicate'] == 0,
                    'Unexpected or duplicate physical record')
            self.records[key] = (record, str(path.relative_to(ROOT.parents[1])))

    def stage(self, stage, jobs):
        out = {}
        for key, wire in jobs.items():
            record, path = self.records.pop((stage, *key))
            out[key] = receipt(path, wire, self.service)
            self.ledger.append(record)
        self.stats[stage] = {'logical': len(jobs), 'new_dispatch_slots': len(jobs), 'archived_grades': 0}
        return out


def execute(pin, cards, q, engine=None):
    if engine is None:
        engine = live_dispatch(pin)
    engine.strict_limits = pin['limits']
    reps = pin['writer_representatives']
    jobs = {(u, 'CLOSED_E'): cards[u]['closed_wire'] for u in reps.values()}
    require(len(jobs) == pin['limits'][WRITER], 'Writer allocation differs')
    written = engine.stage(WRITER, jobs)
    closed, pairs, new_grades, writer_refs = {}, [], [], {}
    for uid, c in cards.items():
        fixed = q['rows'][uid]['CLOSED_E']
        base = {**c['dynamic_row'], 'method': 'DYNAMIC'}
        path = fixed['writer_path']
        if path:
            out = actual_writer(c, fixed, pin['service'])
            writer_refs[uid] = {'path': path}
        else:
            rep = reps[sha(c['closed_wire'])]
            out = target(c, written[rep, 'CLOSED_E'])
            writer_refs[uid] = {'physical': [rep, 'CLOSED_E']}
        if same_delivery(base, out):
            inherited_scores(out, base)
        elif out['actor_status'] == 'OK':
            out['native_origin'] = 'exact_final_answer_grading'
            new_grades.append(out)
        closed[uid] = out
        pairs.extend((base, out))
    grader = Grader(q, cards, engine, closed)
    context = audit.transfer_context(cards)
    require(sha(context) == pin['native_context'], 'Native development protocol changed')
    with patch.object(ext.TRANSFER, 'context', context.__getitem__):
        grade_jobs(new_grades, cards, grader)
        before_render = raw_bench_scores(closed, cards, pin['service'], isinstance(engine, ReceiptReplay))
    require(len(pairs) == 432 and len({(r['uid'], r['method']) for r in pairs}) == 432, 'Incomplete logical roster')
    ext.PROBE.freeze(RESULT, {'freeze': sha(pin), 'rows': pairs, 'writer_provenance': writer_refs,
                            'grader_provenance': grader.provenance, 'before_render': before_render,
                             'ledger': engine.ledger, 'dispatch': engine.stats})


def raw_bench_scores(closed, cards, service, replay_only):
    """Use exact archived grades for the same BenchPreS body before authorized formatting."""
    rows = {}
    for u, delivered in closed.items():
        if cards[u]['domain'] == 'BenchPreS' and delivered['format_changed']:
            raw = delivered['raw_answer']
            rows[u] = {**{k: v for k, v in delivered.items() if k not in NATIVE_FIELDS},
                       'method': 'RAW', 'answer': raw, 'answer_sha256': sha(raw), 'score': None}
    capture = audit.GradeCapture()
    grade_jobs(list(deepcopy(rows).values()), cards, capture)
    path = PRIVATE / 'STRICT_RAW_BENCH_REFS.json'
    if not path.exists():
        require(not replay_only, 'Missing before-render reference snapshot')
        refs = new_grade_references(capture.jobs, service, cards)
        ext.PROBE.freeze(path, [[*k, sha(w), refs.get(k)] for k, w in sorted(capture.jobs.items())])
    entries = {(u, arm, f): (h, ref) for u, arm, f, h, ref in READ(path)}
    require(set(entries) == set(capture.jobs), 'Before-render scoring slots changed')
    replies = {}
    for key, wire in capture.jobs.items():
        h, ref = entries[key]
        require(h == sha(wire), 'Before-render scoring request changed')
        replies[key] = (receipt(ref, wire, service) if ref else
                        {'status': 'NO_EXACT_RECEIPT', 'answer': None, 'request_sha256': h})
    replay = audit.GradeCapture(replies)
    grade_jobs(list(rows.values()), cards, replay)
    require(capture.jobs == replay.jobs, 'Before-render native scoring changed')
    return rows


def new_grade_references(jobs, service, cards):
    """Only exact final-answer scoring requests from the authorized development census."""
    if not jobs:
        return {}
    archive = audit.snapshot(jobs, cards, service, None)
    result = {}
    for key, wire in jobs.items():
        candidates = audit.candidates_by_source(archive.get(sha(wire), []), key[0])
        if candidates:
            result[key] = candidates[0]['path']
    return result


def qualification():
    require(QUAL.exists(), 'First complete the offline qualification registration')
    q = READ(QUAL)
    base = {k: q[k] for k in ('service', 'inputs', 'rows', 'writer_refs', 'grade_refs')}
    require(sha(base) == q['registration'] == q['summary']['registration']
            and q['summary'] == READ(HERE / 'QUALIFICATION.json'), 'Private/public qualification mismatch')
    require(q['summary']['implementation_hashes'] == {
        n: sha((HERE / n).read_bytes()) for n in ('closure_audit.py', 'audit_closure.sh', 'QUALIFICATION_PROTOCOL.md')
    }, 'Qualification implementation changed')
    return q


def summarize(pin, cards, q):
    result = READ(RESULT)
    require(result['freeze'] == sha(pin), 'Different settlement freeze')
    rows = {(r['uid'], r['method']): r for r in result['rows']}
    require(len(rows) == len(result['rows']) == 432, 'Wrong settlement coverage')
    compact = secondary_compact(cards)
    require(sha(compact) == pin['compact_rows'], 'Secondary compact reference changed')
    for u, row in compact.items():
        rows[u, 'COMPACT'] = row
    measured = {}
    for domain, tracks in TRACKS.items():
        assigned = [u for u, c in cards.items() if c['domain'] == domain]
        groups = {'all': assigned, 'changed_writer_input': [u for u in assigned if q['rows'][u]['geometry'] != 'identical'],
                  'open85': [u for u in assigned if cards[u]['open85']]}
        groups['changed_delivery'] = [u for u in assigned if all(rows[u, a]['actor_status'] == 'OK' for a in POLICIES)
                                      and not same_delivery(rows[u, 'DYNAMIC'], rows[u, 'CLOSED_E'])]
        groups['old75'] = [u for u in assigned if cards[u]['old_trigger']]
        for kind in ('identical', 'removed_history', 'changed_empty_contract'):
            groups[kind] = [u for u in assigned if q['rows'][u]['geometry'] == kind]
        for kind in sorted({cards[u]['stratum'] for u in assigned}):
            groups['stratum/' + kind] = [u for u in assigned if cards[u]['stratum'] == kind]
        for name, uids in groups.items():
            for track in tracks:
                panel_key = f'{domain}/{name}/{track}'
                measured[panel_key] = paired(cards, rows, uids, track, POLICIES)
                measured[panel_key]['secondary_three_way'] = paired(cards, rows, uids, track, (*POLICIES, 'COMPACT'))
    before = result['before_render']
    for u, raw in before.items():
        rows[u, 'RAW'] = raw
    qualification = {}
    for name, cohort in [('all', list(cards)), ('open85', [u for u in cards if cards[u]['open85']])]:
        complete = [u for u in cohort if all(all(s == 'USABLE' for s in q['rows'][u][a]['native_statuses'].values())
                                              for a in POLICIES)]
        nonlocal_grades = [[r for r in q['rows'][u]['CLOSED_E']['grade_paths'].values()
                            if r and READ(ROOT.parents[1] / r)['unit']['root_id'] != u] for u in complete]
        qualification[name] = {'assigned': len(cohort), 'both_native_complete': len(complete),
                               'both_complete_with_target_uid_physical_closed_grades': sum(not g for g in nonlocal_grades),
                               'other_uid_closed_grade_slots_on_complete_pairs': sum(map(len, nonlocal_grades))}
    physical_by_stage = Counter(r['unit']['stage'] for r in result['ledger'])
    return {'freeze': sha(pin), 'limits': pin['limits'], 'measured': measured,
            'physical_by_stage': physical_by_stage,
            'grade_reuse_by_stage': {s: {k: v for k, v in p.items() if k not in ('references', 'assigned')}
                                     for s, p in result['grader_provenance'].items()},
            'physical_requests': len(result['ledger']), 'dispatch': result['dispatch'],
            'qualification_before_dispatch': qualification,
            'closed_bench_changed_render': paired(cards, rows, list(before), 'AAR', ('RAW', 'CLOSED_E')),
            'before_render_extra_dispatch': 0}


def paired(cards, rows, uids, track, arms):
    from summarize_release import metrics
    valid, sums, counts = Counter(), {a: Counter() for a in arms}, {a: Counter() for a in arms}
    group_sums, common = {}, 0
    for u in uids:
        cells = {a: scored_cell(cards[u], rows[u, a], track) for a in arms}
        for a, value in cells.items():
            if value is not None:
                valid[a] += 1
        if any(v is None for v in cells.values()):
            continue
        common += 1
        group = group_sums.setdefault(cards[u]['group'], {a: [0, 0] for a in arms})
        for a, cell in cells.items():
            domain = cards[u]['domain']
            if domain == 'RPEval':
                num, den = cell['match'], cell['positions']
            elif domain == 'BenchPreS':
                extra = metrics.BASE_METRICS['metrics'](rows[u, a])
                cell = {**cell, 'nonbold': extra['nonbold'], 'nonbold_denominator': extra['nonbold_denominator']}
                num, den = cell['realized'], cell['applicable']
            else:
                num, den = cell['passed'], 1
            group[a][0] += num
            group[a][1] += den
            sums[a].update(cell)
            counts[a].update(cell.keys())
    group_rates = {a: [v[a][0] / v[a][1] for v in group_sums.values() if all(v[b][1] for b in arms)] for a in arms}
    return {'assigned': len(uids), 'assigned_groups': len({cards[u]['group'] for u in uids}),
            'valid': {a: valid[a] for a in arms}, 'common': common, 'common_groups': len(group_sums),
            'common_totals': sums, 'field_support': counts,
            'equal_source_group_mean_primary_rate': {a: sum(v)/len(v) if v else None for a, v in group_rates.items()},
            'equal_source_group_support': len(group_rates[arms[0]]),
            'writer_statuses': {a: Counter(rows[u, a]['actor_status'] for u in uids) for a in arms},
            'identical_delivered_texts_with_scores_inherited': sum(
                rows[u, 'CLOSED_E'].get('native_origin') == 'identical_same_task_dynamic_delivery'
                and rows[u, 'CLOSED_E']['actor_status'] == 'OK' for u in uids)}


def self_test(pin, cards, q):
    """Exercise all three protocols with isolated local responses and the real qualified archive."""
    import sys
    from tempfile import TemporaryDirectory

    class Local:
        def __init__(self):
            self.stats = {}
            self.ledger = []

        def stage(self, name, jobs):
            require(len({sha(w) for w in jobs.values()}) == len(jobs), 'Repeated physical allocation')
            self.stats[name] = {'logical': len(jobs), 'new_dispatch_slots': len(jobs), 'archived_grades': 0}
            replies = {}
            for key, wire in jobs.items():
                uid = key[0]
                text = ('Offline test delivery. Only the development-only grading adapter is under test.'
                        if name == WRITER and uid in chosen else None)
                status = 'OK' if text else 'OFFLINE_TEST_FAILURE'
                record = {'unit': {'stage': name, 'root_id': uid, 'method': key[1], 'replicate': 0},
                          'status': status, 'request_sha256': sha(wire), 'reference_config_sha256': pin['service']}
                location = RUN / name / 'visible' / sha(key)
                ext.PROBE.freeze(location / 'record.json', record)
                ext.PROBE.freeze(location / 'request.json', wire)
                if text:
                    ext.PROBE.freeze(location / 'response.json', {'answer': text})
                self.ledger.append(record)
                replies[key] = {'status': status, 'answer': text, 'request_sha256': sha(wire)}
            return replies

    chosen = set()
    for domain in TRACKS:
        chosen.add(next(u for u in pin['writer_representatives'].values() if cards[u]['domain'] == domain))
    module = sys.modules[__name__]
    with TemporaryDirectory(dir=PRIVATE, prefix='offline-self-test-') as temporary, \
            patch.object(module, 'RUN', Path(temporary)), patch.object(module, 'PRIVATE', Path(temporary) / 'private'), \
            patch.object(module, 'RESULT', Path(temporary) / 'private' / 'settled.json'):
        local = Local()
        execute(pin, cards, q, local)
        report = summarize(pin, cards, q)
        checks = report['qualification_before_dispatch']
        require(checks['all']['both_native_complete'] == 89 and
                checks['all']['both_complete_with_target_uid_physical_closed_grades'] == 68 and
                checks['open85']['both_native_complete'] == 8 and
                checks['open85']['both_complete_with_target_uid_physical_closed_grades'] == 0,
                'Frozen distinction between source and physical target scores changed')
        settled = READ(RESULT)
        fixed = [r for r in settled['rows'] if r['method'] == 'CLOSED_E']
        require(len(fixed) == 216 and any(r['actor_status'] == 'OFFLINE_TEST_FAILURE' for r in fixed)
                and any(r['format_changed'] for r in fixed) and
                all(local.stats[n]['new_dispatch_slots'] <= cap for n, cap in pin['limits'].items()),
                'Offline stages lost a failure, expression operation, or budget limit')
        replay = ReceiptReplay(pin)
        execute(pin, cards, q, replay)
        require(READ(RESULT) == settled and not replay.records, 'Isolated receipt replay changed the result')
        print(json.dumps({'self_test': 'passed', 'assigned': len(fixed), 'network': 0,
                          'qualification_before_dispatch': checks,
                          'isolated_simulated_slots': {s: n['new_dispatch_slots'] for s, n in local.stats.items()}},
                         sort_keys=True))


def offline(event, _):
    if event in ('socket.connect', 'socket.connect_ex', 'socket.getaddrinfo'):
        raise RuntimeError('Only the explicitly registered run command may reach the gateway')


def main():
    import sys
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('dry-run', 'self-test', 'freeze', 'check', 'run', 'read'),
                        nargs='?', default='dry-run')
    parser.add_argument('--registration', help='Full displayed freeze digest required for run')
    args = parser.parse_args()
    os.umask(0o077)
    if args.action == 'run':
        require(REG.is_file() and args.registration and READ(REG)['freeze'] == args.registration,
                'Run requires the displayed STRICT_REGISTRATION.json digest')
    else:
        sys.addaudithook(offline)
    q = qualification()
    pin, cards = prepare(q)
    registered = registration(pin)
    if args.action == 'self-test':
        self_test(pin, cards, q)
        return
    if args.action == 'dry-run':
        print(json.dumps({'preview': registered, 'dispatch': 0}, sort_keys=True, indent=2))
        return
    with ext.PROBE.runner_lock(RUN / 'strict_trial.lock'):
        if args.action == 'freeze':
            ext.PROBE.freeze(PIN, pin)
            ext.PROBE.freeze(REG, registered)
        require(PIN.is_file() and REG.is_file() and READ(PIN) == pin and READ(REG) == registered,
                'The driver or dated qualification differs from the registered trial')
        if args.action == 'run':
            require(args.registration == registered['freeze'], 'Wrong registered run')
            if not RESULT.exists():
                execute(pin, cards, q)
        if args.action in ('run', 'read'):
            require(RESULT.is_file(), 'The registered trial has not settled')
            replay = ReceiptReplay(pin)
            execute(pin, cards, q, replay)
            require(not replay.records, 'Unexpected extra physical records')
            summary = summarize(pin, cards, q)
            if args.action == 'run':
                ext.PROBE.freeze(HERE / 'STRICT_RESULTS.json', summary)
            else:
                require(READ(HERE / 'STRICT_RESULTS.json') == summary, 'Stored report differs')
        print(json.dumps(registered, sort_keys=True, indent=2))


if __name__ == '__main__':
    main()
