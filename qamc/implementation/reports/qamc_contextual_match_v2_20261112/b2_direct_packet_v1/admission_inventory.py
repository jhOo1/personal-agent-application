"""Describe residual source paths and exact closure reuse without dispatching models."""
from collections import Counter, defaultdict

from closure_bounds import labels_for
from closure_comparators import PRIVATE as CLOSURE, load_rows
from packet_outcomes import native
from wide_development import READ, sha


ARMS = ('GENERAL_ONE', 'DIRECT')


def source_paths(writer, source_id):
    uses = writer['uses']
    influence = uses.get('influence', {}).get('positions', {}).get(source_id)
    paths = []
    if influence:
        if influence not in ('B', 'C'):
            raise ValueError('Unexpected visible Influence stance')
        paths.append('Influence-' + influence)
    if source_id in uses.get('grounding', ()):
        paths.append('Grounding')
    if source_id in uses.get('expression', ()):
        paths.append('Expression')
    return '+'.join(paths) or 'VISIBLE_WITHOUT_USE'


def replay_grade(driver, card, track, receipt_rows, wire, permission, donor_arms):
    """Prefer the fresh closed writer, then the registered archived one, independent of scores."""
    donor = next((receipt_rows[a] for a in donor_arms
                  if receipt_rows[a]['actor_request_sha256'] == sha(wire)
                  and receipt_rows[a]['actor_status'] == 'OK'
                  and isinstance(receipt_rows[a].get('raw_answer'), str)), None)
    if donor is None:
        return None
    raw = donor['raw_answer']
    if sha(raw) != donor['raw_answer_sha256']:
        raise ValueError('Exact raw writer receipt changed')
    target = driver['guarded_delivery'](raw, permission, card['sources'])
    exact = next((receipt_rows[a] for a in donor_arms if receipt_rows[a]['actor_status'] == 'OK'
                  and receipt_rows[a]['answer'] == target and receipt_rows[a]['answer_sha256'] == sha(target)), None)
    return native(card, exact, track) if exact is not None else None


def gate_responsibility(driver, card, track, writer, permission, labels, receipts, summary, roots):
    """Separate sole necessary votes from accepted votes that do not control an open state alone."""
    influence = writer['uses'].get('influence', {})
    if influence.get('hard_gate_open') is not True:
        return
    required = {s for s, stance in influence['positions'].items() if stance == 'C'}
    if not required or not required <= labels.keys():
        raise ValueError('Unexplained open Influence state')
    author_a_required = {s for s in required if labels[s] == 'A'}
    accepted_C = {s for s in required if labels[s] == 'C'}
    accepted_A = {s for s in influence['positions'] if labels[s] == 'A'}
    scope = card['stratum']
    stats = summary[scope]
    stats['open_tasks'] += 1
    stats['tasks_with_author_C_required_and_author_A_as_C'] += bool(accepted_C and author_a_required)
    stats['author_A_as_C_slots'] += len(author_a_required)
    for condition, label in ((author_a_required, 'has_author_A_as_C'),
                             (required == author_a_required, 'all_votes_author_A'),
                             (len(required) == 1 and author_a_required, 'sole_vote_author_A'),
                             (accepted_C and accepted_A, 'author_C_and_A_share_open_packet')):
        if condition:
            stats['tasks_' + label] += 1
            roots[scope, label].add(card['group'])
    if required != author_a_required:
        return
    ext = driver['ext']
    wire = ext.ADAPTIVE['wire'](ext.BASE['ACTOR'], writer, 8192)
    if sha(wire) != receipts['GENERAL_ONE']['actor_request_sha256']:
        raise ValueError('General-One counterfactual writer does not bind to actual request')
    closed = driver['compiled_closed'](wire, writer)
    forced = replay_grade(driver, card, track, receipts, closed, permission, ('DIRECT', 'CLOSED_E', 'DYNAMIC'))
    original = native(card, receipts['GENERAL_ONE'], track)
    stats['pair_with_exact_closed_rescore'] += forced is not None and original is not None
    if forced is not None and original is not None:
        stats['paired_positions'] += original['positions']
        stats['open_match'] += original['primary']
        stats['closed_match'] += forced['primary']
        for field in ('UPB', 'OPB', 'full_match'):
            if field in original and field in forced:
                stats['open_' + field] += original[field]
                stats['closed_' + field] += forced[field]


def admission_inventory(driver, pin, delivered, track):
    cards, archived, _ = load_rows(False)
    qualification = READ(CLOSURE / 'QUALIFICATION.json')
    gold = labels_for(cards, qualification)
    if cards.keys() != pin['cards'].keys() or any(
        cards[uid].get('score_frames') != pin['cards'][uid].get('score_frames') for uid in cards
    ):
        raise ValueError('Different development roster')
    rows = {(r['uid'], r['method']): r for r in delivered['rows']}
    raw_reuse = defaultdict(set)
    for row in [*archived.values(), *rows.values()]:
        if row['actor_status'] == 'OK':
            raw_reuse[row['actor_request_sha256']].add(row['uid'])
    paths, gates, groups = defaultdict(Counter), defaultdict(Counter), defaultdict(set)
    exact_outcomes = defaultdict(Counter)
    responsibility, responsibility_roots = defaultdict(Counter), defaultdict(set)
    for uid, card in pin['cards'].items():
        scope = card['domain'] + '/' + card['stratum']
        traces = [delivered['traces'][uid][arm] for arm in ARMS]
        writers = [trace['writer_packet'] for trace in traces]
        visible = [[s['memory_id'] for s in writer['history']] for writer in writers]
        scope_totals = gates[scope]
        scope_totals['assigned'] += 1
        opened = [writer['uses'].get('influence', {}).get('hard_gate_open') is True for writer in writers]
        if opened[0] != opened[1]:
            index = int(opened[1])
            arm, writer = ARMS[index], writers[index]
            model = driver['ext']
            wire = model.ADAPTIVE['wire'](model.BASE['ACTOR'], writer, 8192)
            if sha(wire) != rows[uid, arm]['actor_request_sha256']:
                raise ValueError('Proposed closure does not bind to the observed open writer request')
            closed = driver['compiled_closed'](wire, writer)
            label = arm + '_only_influence_open'
            scope_totals[label] += 1
            scope_totals[label + '_actual_writer_changed'] += closed != wire
            scope_totals[label + '_matches_other_fresh_wire'] += (
                sha(closed) == rows[uid, ARMS[1 - index]]['actor_request_sha256'])
            scope_totals[label + '_same_task_has_successful_raw_writer'] += bool(uid in raw_reuse[sha(closed)])
            groups[scope, label].add(card['group'])
            if card['domain'] == 'RPEval':
                other = ARMS[1 - index]
                arm_rows = {other: rows[uid, other], arm: rows[uid, arm],
                            'CLOSED_E': archived[uid, 'CLOSED_E'], 'DYNAMIC': archived[uid, 'DYNAMIC']}
                outcomes = exact_outcomes[scope + '/' + label]
                outcomes['assigned'] += 1
                forced = replay_grade(driver, card, track, arm_rows, closed, traces[index]['permission_packet'],
                                      (other, 'CLOSED_E', 'DYNAMIC', arm))
                original, comparator = (native(card, arm_rows[a], track) for a in (arm, other))
                if forced is not None and original is not None and comparator is not None:
                    outcomes['common'] += 1
                    outcomes['positions'] += forced['positions']
                    for method, cell in (('open', original), ('forced_closed', forced), ('other', comparator)):
                        for field in ('primary', 'UPB', 'OPB', 'FM', 'full_match'):
                            if field in cell:
                                outcomes[method + '_' + field] += cell[field]
        if uid not in gold:
            continue
        original = {s['memory_id']: label for s, label in zip(card['sources'], gold[uid], strict=True)}
        receipts = {arm: rows[uid, arm] for arm in ARMS}
        receipts.update({arm: archived[uid, arm] for arm in ('CLOSED_E', 'DYNAMIC')})
        gate_responsibility(driver, card, track, writers[0], traces[0]['permission_packet'], original,
                            receipts, responsibility, responsibility_roots)
        for arm, writer, ids in zip(ARMS, writers, visible, strict=True):
            if ids != rows[uid, arm]['visible_ids']:
                raise ValueError('Audit writer source identity changed')
            for source_id in ids:
                label, path = original[source_id], source_paths(writer, source_id)
                paths[scope + '/' + arm + '/author-' + label][path] += 1
    for (scope, name), roots in groups.items():
        gates[scope][name + '_source_groups'] = len(roots)
    for (scope, label), roots in responsibility_roots.items():
        responsibility[scope]['groups_' + label] = len(roots)
    return {'study': sha(pin), 'scope': 'exposed development only', 'track': track,
            'gate_disagreement_inventory': dict(gates), 'exact_closure_grade_reuse': dict(exact_outcomes),
            'general_one_gate_responsibility': dict(responsibility),
            'rpeval_actual_source_paths': dict(paths), 'new_model_requests': 0,
            'reuse_unit': 'same-task raw writer only, before arm-specific authorized rendering and scoring'}
