"""Offline, preregistered General-One / released MemAdapter behavioral sample."""
import argparse
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
import tempfile

HERE = Path(__file__).resolve().parent
FREEZE = '26e0d6050ee05e55195b0517a6e5b422427f8c3b458ea5127b7d22786064515a'
SALT = 'rpe151-general-released-actions-v1'
ARMS = ('GENERAL_ONE', 'RELEASED_MEMADAPTER')
TRACKS = ('DetailedJudge', 'Figure14Judge')
STRATA = ('B_only', 'contains_C', 'all_A')
BUCKETS = ('general_better', 'released_better', 'different_signs', 'both_tie')
OUT = HERE.parents[2] / 'runs' / HERE.parent.name / HERE.name / 'private/behavior_contrast_v1'


def require(ok, message):
    if not ok:
        raise ValueError(message)


def read(path):
    return json.loads(path.read_bytes())


def digest(value):
    if isinstance(value, bytes):
        return sha256(value).hexdigest()
    raw = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'))
    return sha256(raw.encode()).hexdigest()


def rank(purpose, *values):
    return digest([SALT, purpose, *values])


def bucket(pair):
    require(len(pair) == 2 and all(len(v) == 2 for v in pair), 'Expected two methods and two grades')
    delta = [a - b for a, b in zip(*pair)]
    if all(n > 0 for n in delta):
        return BUCKETS[0]
    if all(n < 0 for n in delta):
        return BUCKETS[1]
    return BUCKETS[3] if delta == [0, 0] else BUCKETS[2]


def select(rows):
    """One task per source; at most two per fixed bucket. Dynamic programming over source groups."""
    groups = {}
    for uid, row in rows.items():
        groups.setdefault(row['group'], []).append(uid)
    states = {((0, 0, 0, 0), 0): (0, ())}
    for group in sorted(groups):
        updated = dict(states)
        for uid in sorted(groups[group]):
            row = rows[uid]
            k = BUCKETS.index(row['bucket'])
            bit = 1 << STRATA.index(row['stratum'])
            weight = int(rank('candidate', uid), 16)
            for (counts, mask), (cost, picked) in states.items():
                if counts[k] == 2:
                    continue
                next_counts = list(counts)
                next_counts[k] += 1
                key = tuple(next_counts), mask | bit
                value = cost + weight, picked + (uid,)
                if key not in updated or value < updated[key]:
                    updated[key] = value
        states = updated
    def priority(item):
        (counts, mask), (cost, ids) = item
        return (-sum(counts), -bin(mask).count('1'), -sum(n > 0 for n in counts), cost, ids)
    picked = min(states.items(), key=priority)[1][1]
    return sorted(picked, key=lambda u: rank('reader_order', u))


def packets(rows, selected):
    result, keys = [], {}
    for idx, uid in enumerate(selected, 1):
        case = f'P{idx:02d}'
        swap = int(rank('left_right', uid), 16) % 2
        order = [ARMS[swap], ARMS[1 - swap]]
        row = rows[uid]
        task = row['task']
        packet = {'case': case, 'task': task['query'], 'context': task['current_context'], 'facts': task['facts'],
                  'sources': [{'id': s['memory_id'], 'text': s['text']} for s in row['sources']],
                  'answers': {side: row['answers'][arm] for side, arm in zip('AB', order)}}
        content = json.dumps(packet, ensure_ascii=False).casefold()
        require(not any(x in content for x in ('memadapter', 'general_one', 'general-one', 'detailedjudge',
                                                'figure14judge')), 'Raw content identifies a system or grader; stop export')
        result.append(packet)
        keys[case] = (uid, order)
    return result, keys


def eligible(cards, policies, native):
    rows = {}
    excluded = Counter()
    for uid, c in cards.items():
        pair = [policies[a][uid] for a in ARMS]
        if any(r['actor_status'] != 'OK' for r in pair):
            excluded['missing_answer'] += 1
            continue
        require(all(r['answer'].strip() and digest(r['answer']) == r['answer_sha256'] for r in pair),
                'Final answer hash changed')
        cells = [[native(c, r, t) for t in TRACKS] for r in pair]
        if any(v is None for side in cells for v in side):
            excluded['missing_joint_grade'] += 1
            continue
        totals = [[v['primary'] for v in side] for side in cells]
        rows[uid] = {'group': c['group'], 'task': c['task'], 'sources': c['sources'], 'stratum': c['stratum'],
                     'bucket': bucket(totals), 'track_matches': totals,
                     'answers': dict(zip(ARMS, [r['answer'] for r in pair]))}
    return rows, excluded


def frozen_sources():
    import released_comparison as rel
    from packet_outcomes import native
    require((HERE / 'OUTCOMES.json').is_file() and rel.SETTLED.is_file(), 'Terminal results required')
    official = read(HERE / 'OUTCOMES.json')
    require(official['freeze'] == FREEZE and official['assigned'] == 151, 'Terminal study changed')
    pin = read(rel.PIN)
    require(digest(pin) == FREEZE == read(rel.REG)['freeze'], 'External registration changed')
    external = read(rel.SETTLED)
    base = read(rel.static.PARENT / 'private/FROZEN.json')
    incumbent = read(rel.static.PARENT / 'private/SETTLED.json')
    require(external['freeze'] == FREEZE and digest(base) == pin['parent'] == incumbent['freeze'], 'Bad ancestry')
    cards = {u: base['cards'][u] for u in pin['cards']}
    require(len(cards) == 151 and len({c['group'] for c in cards.values()}) == 35 and all(
        c['domain'] == 'RPEval' and digest([c['task'], c['sources']]) == pin['cards'][u]['public'] and
        digest(c['score_frames']) == pin['cards'][u]['frames'] and digest(c['group']) == pin['cards'][u]['group']
        for u, c in cards.items()), 'Wrong registered task sources or grading frames')
    policies = {}
    for arm, settled in zip(ARMS, (incumbent, external)):
        selected = [r for r in settled['rows'] if r['method'] == arm and r['uid'] in cards]
        policies[arm] = {r['uid']: r for r in selected}
        require(len(selected) == 151 and policies[arm].keys() == cards.keys(), 'Incomplete assignment')
    require(digest(policies[ARMS[0]]) == pin['reference_rows'][ARMS[0]], 'General-One endpoint changed')
    rows, excluded = eligible(cards, policies, native)
    return rows, excluded, (rel, cards, policies, incumbent, external, pin)


def physical(settled, folder, stage, uid, arm, expected, roster, service, plans=None):
    from proposals.qamc_protocol_alignment.sampling import sampling_key
    from receipts import receipt
    donor = None
    if plans is not None:
        h, donor = next((h, p) for u, a, h, p in plans[stage] if (u, a) == (uid, arm))
        require(h == expected, 'Wrong planned stage request')
    if donor is None:
        origins = settled['origins'] if plans is not None else settled['physical_origins']
        du, da, h = next((v, b, h) for u, a, v, b, h in origins[stage] if (u, a) == (uid, arm))
        require(du in roster and h == expected, 'Invalid physical donor')
        unit, = [r['unit'] for r in settled['ledger'] if
                 (r['unit']['stage'], r['unit']['root_id'], r['unit']['method']) == (stage, du, da)]
        path = folder / stage / 'visible' / sampling_key(unit) / 'record.json'
    else:
        path = HERE.parents[2] / donor
    rec = read(path)
    require(rec['unit']['root_id'] in roster or rec['unit']['root_id'] == expected, 'Unregistered donor identity')
    wire = read(path.with_name('request.json'))
    require(digest(wire) == expected, 'Wrong physical request bytes')
    result = receipt(str(path), wire, service)
    require(result['status'] == 'OK', 'Stage did not succeed')
    return wire, result['answer']


def reveal_one(snapshot, uid):
    from regression import guarded_delivery
    rel, cards, policies, incumbent, external, pin = snapshot
    c = cards[uid]
    r = policies[ARMS[0]][uid]
    writer, raw = physical(incumbent, rel.static.PARENT, 'PacketWriter', uid, ARMS[0],
                           r['actor_request_sha256'], cards, pin['service'])
    actual = json.loads(writer['messages'][1]['content'])
    trace = incumbent['traces'][uid][ARMS[0]]
    require(actual == trace['writer_packet'] and digest(raw) == r['raw_answer_sha256'] and
            actual['task'] == c['task'] and guarded_delivery(raw, trace['permission_packet'], c['sources']) == r['answer'],
            'Writer packet, raw draw or delivered text differs')
    task = rel.PublicTask('', c['task']['query'], tuple(rel.Memory(s['memory_id'], s['text']) for s in c['sources']))
    adapter = rel.MemAdapterBridge(rel.LIB)
    require({k: digest(v) for k, v in adapter.blobs.items()} == pin['blobs'], 'Original author sources changed')
    stages, prior = [], None
    for i, name in enumerate(rel.NAMES[:3], 1):
        tag = f'Stage{i}'
        expected = rel.build_wire(adapter, task, tag, prior)
        wire, answer = physical(external, rel.RUN, name, uid, ARMS[1], digest(expected), cards,
                                pin['service'], external['plans'])
        require(wire == expected, 'Author stage does not follow its physical predecessor')
        stages.append({'stage': name, 'request_messages': wire['messages'], 'response': answer})
        if i < 3:
            prior = adapter.parse(task, tag, answer)
        else:
            require(answer.strip() == policies[ARMS[1]][uid]['answer'], 'Released answer differs')
    return {'General-One': {'actual_writer_messages': writer['messages'], 'raw_answer': raw,
                            'delivery_permissions': trace['permission_packet'], 'delivered_answer': r['answer']},
            'released_MemAdapter': stages}


def freeze(path, obj):
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        tmp = Path(stream.name)
        stream.write((json.dumps(obj, ensure_ascii=False, indent=2) + '\n').encode())
    try:
        try:
            os.link(tmp, path)
        except FileExistsError:
            require(read(path) == obj, 'Existing artifact differs')
    finally:
        tmp.unlink()


def validate_notes(notes, package):
    require(notes['packet_sha256'] == digest(package), 'Reader notes do not bind this packet')
    expected = [r['case'] for r in package]
    require(sorted(notes['cases']) == sorted(expected), 'Need observations for each case')
    for row in notes['cases'].values():
        require(row['choice'] in ('A', 'B', 'tie', 'uncertain') and all(isinstance(row[k], str) and row[k].strip()
                for k in ('action_change', 'evidence_or_harm')), 'Incomplete blinded observations')


def smoke():
    labels = ('general_better', 'released_better', 'different_signs', 'both_tie')
    classes = (((2, 3), (1, 2)), ((0, 1), (1, 2)), ((1, 2), (2, 2)), ((2, 0), (2, 0)))
    require(tuple(map(bucket, classes)) == labels and bucket(((1, 2), (2, 1))) == labels[2], 'Bad score bins')
    rows = {}
    for i in range(21):
        rows[str(i)] = dict(group=str(i // 2), stratum=STRATA[i % 3], bucket=labels[i % 4],
                            task=dict(query='Task', current_context='', facts=[]),
                            sources=[dict(memory_id='M0', text='Source', golden_label='private')],
                            answers=dict(zip(ARMS, ('First answer', 'Second answer'))))
    test_cards = {k: rows[k] for k in ('0', '1', '2')}
    policies = {a: {u: {'actor_status': 'OK', 'answer': 'Delivered', 'answer_sha256': digest('Delivered'),
                        'scores': {t: {'primary': 1} for t in TRACKS}} for u in test_cards} for a in ARMS}
    policies[ARMS[0]]['1']['actor_status'] = 'FAILED'
    policies[ARMS[1]]['2']['scores'][TRACKS[1]] = None
    valid, missing = eligible(test_cards, policies, lambda card, row, track: row['scores'][track])
    require(set(valid) == {'0'} and valid['0']['bucket'] == 'both_tie' and
            missing == {'missing_answer': 1, 'missing_joint_grade': 1}, 'Missing slots and identical answers changed')
    sample = select(rows)
    require(sample == select(dict(reversed(list(rows.items())))) and len(sample) == 8 and
            len({rows[u]['group'] for u in sample}) == 8 and len({rows[u]['stratum'] for u in sample}) == 3 and
            set(Counter(rows[u]['bucket'] for u in sample).values()) == {2}, 'Invalid balanced sample')
    require(len(select({u: r for u, r in rows.items() if r['bucket'] == labels[1]})) == 2 and not select({}),
            'Empty buckets were backfilled')
    package, mapping = packets(rows, sample)
    require(len(mapping) == 8 and all(set(p) == {'case', 'task', 'context', 'facts', 'sources', 'answers'} and
            set(p['sources'][0]) == {'id', 'text'} and set(p['answers']) == {'A', 'B'} for p in package),
            'Unblinding information in reader projection')
    notes = {'packet_sha256': digest(package), 'cases': {p['case']: dict(choice='tie', action_change='Synthetic',
            evidence_or_harm='Synthetic') for p in package}}
    validate_notes(notes, package)
    try:
        validate_notes({**notes, 'cases': {}}, package)
    except ValueError:
        pass
    else:
        raise ValueError('Premature reveal')
    print('Synthetic checks passed. No study data read.')


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('action', choices=('preflight', 'export', 'reveal'))
    args = cli.parse_args()
    if args.action == 'preflight':
        smoke()
        return
    if not (HERE / 'OUTCOMES.json').is_file():
        raise SystemExit('Awaiting the registered terminal outcomes.')
    if not os.environ.get('QAMC_BEHAVIOR_CONTRAST_ENV'):
        launcher = (HERE / 'trial.sh').read_text()
        source = 'script="$1/released_comparison.py"'
        require(launcher.count(source) == 1, 'Unexpected launcher')
        os.environ['QAMC_BEHAVIOR_CONTRAST_ENV'] = '1'
        os.execvp('bash', ['bash', '-c', launcher.replace(source, 'script="$1/behavior_contrast.py"'),
                           str(HERE / 'trial.sh'), args.action])
    rows, excluded, snapshot = frozen_sources()
    selected = select(rows)
    package, keys = packets(rows, selected)
    reader = OUT / 'reader/packets.json'
    if args.action == 'export':
        freeze(reader, package)
        print(f'{len(package)} anonymous cases, packet SHA-256 {digest(package)}')
        return
    require(read(reader) == package, 'Frozen reader package changed')
    notes = read(OUT / 'blinded_notes.json')
    validate_notes(notes, package)
    freeze(OUT / 'blinded_notes_frozen.json', notes)
    result = {'packet_sha256': digest(package), 'notes_sha256': digest(notes), 'eligible': len(rows),
              'excluded': excluded, 'eligible_buckets': Counter(r['bucket'] for r in rows.values()), 'cases': {}}
    for label, (uid, order) in keys.items():
        r = rows[uid]
        result['cases'][label] = {'uid': uid, 'order_AB': order, 'bucket': r['bucket'], 'stratum': r['stratum'],
                                  'track_matches_in_method_order': r['track_matches'], 'observations': notes['cases'][label],
                                  'physical_evidence': reveal_one(snapshot, uid)}
    freeze(OUT / 'unblinded_evidence.json', result)
    print(f'Reconciled {len(keys)} cases with their original physical inputs and outputs.')


if __name__ == '__main__':
    def offline(event, args):
        if event.startswith('socket.'):
            raise RuntimeError('Offline diagnostic')
    sys.addaudithook(offline)
    main()
