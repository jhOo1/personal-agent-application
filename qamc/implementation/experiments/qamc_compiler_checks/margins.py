"""Bound cross-channel reuse from the anonymized four-profile study."""
from collections import Counter
from itertools import combinations, product
import json
from pathlib import Path


DATA = Path(__file__).resolve().parents[3] / 'manuscript/revisions/v4.12'
CHANNELS = ('influence', 'grounding', 'expression')


def indexed(name):
    rows = json.loads((DATA / name).read_bytes())
    table = {(r['id'], r['role']): r for r in rows}
    assert len(rows) == len(table) == 80
    return table


def overlap(dropped, counts):
    # assemble() takes the union of references. Each channel indexes a source
    # at most once. Enumerate every incidence pattern on the removed sources
    # compatible with the released per-channel margins, without imputing one.
    possible = set()
    for lanes in product(*(combinations(dropped, n) for n in counts)):
        if set().union(*lanes) == dropped:
            possible.add(sum(sum(k in lane for lane in lanes) >= 2 for k in dropped))
    assert possible
    return min(possible), max(possible)


def audit():
    traces = indexed('projection_trace.json')
    profiles = indexed('prior_full.json')
    assert traces.keys() == profiles.keys()
    routes = Counter()
    questions = set()
    pre, post, changes = Counter(), Counter(), Counter()
    before = after = low = high = 0
    for key, t in traces.items():
        r = profiles[key]
        assert r['route'] == t['route'] and r['labels'] == t['labels']
        assert r['arms']['compiled']['packet'] == t['post_hash']
        assert r['arms']['compiled']['visible'] == t['post_ids']
        assert r['arms']['prior']['visible'] == t['prior_ids']
        a, b = t['pre_ids'], t['post_ids']
        assert t['trigger'] == (a != b) == (t['pre_hash'] != t['post_hash'])
        assert t['trigger'] == (t['pre_uses'] != t['post_uses'])
        assert t['called'] == (t['query_ids'] is not None)
        if t['route'] == 'SPECIALIST_COMPACT':
            routes['structured specialist'] += 1
        if not t['called']:
            assert not t['trigger']
            continue
        assert t['route'] == 'SPECIALIST_COMPACT' and len(a) > 1
        assert set(t['prior_ids']) & set(a)
        routes['refined'] += 1
        joint = set(t['prior_ids']) & set(t['query_ids']) & set(a)
        if not t['trigger']:
            assert not joint and a == b
            routes['no joint'] += 1
            continue
        # This particular study has no observed restoration beyond the joint set.
        assert b == [k for k in a if k in joint] and len(b) == 1
        routes['narrowed'] += 1
        questions.add(key[0])
        before += len(a)
        after += len(b)
        pre.update(t['pre_uses'])
        post.update(t['post_uses'])
        delta = [t['pre_uses'][c] - t['post_uses'][c] for c in CHANNELS]
        assert all(n >= 0 for n in delta)
        changes[sum(n > 0 for n in delta)] += 1
        lo, hi = overlap(set(a) - set(b), delta)
        low += lo
        high += hi
    print(f'{len(traces)} profiles: {dict(routes)}')
    print(f'Narrowed across {len(questions)} questions: {before} -> {after} sources')
    print(f'References: {dict(pre)} -> {dict(post)}')
    print(f'Number of changed channels per narrowed input: {dict(changes)}')
    print(f'Withdrawn source occurrences referenced in multiple channels: {low} to {high}')


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Run without -O so that assertions remain enabled.')
    audit()
