"""Check the paper's paired decisions from the anonymous study files.

Each packet hash covers the ordered history and use lists. Packet comparisons
are made within a question sharing one plan and the same writer. The paired
suitability archive contains only scores, so that check uses the four grades.
"""
from collections import Counter
import json
from pathlib import Path
import re

JUDGES = ('glm-5.3-flash', 'deepseek-flash')


def indexed(path):
    rows = json.loads(path.read_bytes())
    by_id = {(r['id'], r['role']): r for r in rows}
    assert len(rows) == len(by_id)
    return by_id


def exact(row, arm, judge):
    bits = arm[judge]['use']
    assert bits is not None and len(bits) == 4 and set(bits) <= set('01')
    return bits == ''.join('0' if t == 'A' else '1' for t in row['labels'])


def check_packets(rows, traces, lists, original):
    assert len(rows) == 80 and rows.keys() == traces.keys() == lists.keys()
    assert original.keys() == {key for key in rows if key[1] != 'D'}
    for key, r in rows.items():
        a, t, control = r['arms'], traces[key], lists[key]
        assert (t['labels'], t['route']) == (r['labels'], r['route'])
        assert a['gate'] == a['raw' if a['compiled']['visible'] else 'empty']
        assert t['prior_ids'] == a['prior']['visible'] == [
            f'M{i}' for i, role in enumerate(r['prior']) if role == 'C']
        assert t['post_ids'] == a['compiled']['visible']
        assert t['post_hash'] == a['compiled']['packet']
        assert t['called'] == (t['query_ids'] is not None)
        assert t['trigger'] == (t['pre_ids'] != t['post_ids']) == (t['pre_hash'] != t['post_hash'])
        assert t['trigger'] == (t['pre_uses'] != t['post_uses'])
        assert t['prior_equal'] == (t['prior_ids'] == t['post_ids'])
        assert t['prior_equal'] == (control['packet'] == a['prior']['packet'])
        assert control['affected'] == (control['packet'] != t['post_hash'])
        assert control['affected'] == any(t['post_uses'].values())
        for h in (t['pre_hash'], t['post_hash'], control['packet'], control['stripped']['sha']):
            assert re.fullmatch('[0-9a-f]{64}', h)
        for arm in a.values():
            assert re.fullmatch('[0-9a-f]{64}', arm['sha'])
            assert re.fullmatch('[0-9a-f]{64}', arm['packet'])
            if arm['packet'] == control['packet']:
                for field in ('sha', *JUDGES):
                    assert control['stripped'][field] == arm[field]
        if key in original:
            old = original[key]
            assert old['plan'] and old['target'] == r['target']
            for arm in ('empty', 'raw', 'compiled'):
                assert a[arm] == old['arms'][arm]
            if t['called']:
                assert t['pre_hash'] == old['arms']['off']['packet']
        if t['trigger']:
            assert t['called'] and t['prior_equal'] and len(t['post_ids']) == 1
            assert set(t['post_ids']) < set(t['pre_ids'])
    assert sum(t['called'] for t in traces.values()) == 20
    assert Counter(t['role'] for t in traces.values() if t['trigger']) == {'C': 7, 'D': 6}
    assert sum(c['affected'] for c in lists.values()) == 26


def check_corrections(rows, lists):
    for judge in JUDGES:
        wins, retained = set(), set()
        for key, r in rows.items():
            if r['role'] != 'C':
                continue
            a = r['arms']
            change = exact(r, a['compiled'], judge) - exact(r, a['gate'], judge)
            assert change >= 0
            if not change:
                continue
            wins.add(r['id'])
            target = r['labels'].index('C')
            assert a['gate'][judge]['use'][target] == '1'
            assert a['gate'][judge]['use'].count('1') > 1
            assert a['compiled']['visible'] == a['prior']['visible'] == [f'M{target}']
            assert lists[key]['packet'] == a['prior']['packet']
            if exact(r, lists[key]['stripped'], judge):
                retained.add(r['id'])
        assert wins == {8, 62, 148, 164, 181}
        assert retained == wins - {148}


def check_substitution(rows):
    questions = {q for q, _ in rows}
    assert len(questions) == 20 and set(rows) == {(q, t) for q in questions for t in 'ABCD'}
    unchanged, credited = set(), set()
    for q in questions:
        c, d = rows[q, 'C'], rows[q, 'D']
        support = (c['target'] + 1) % 4
        assert c['target'] == d['target'] and c['labels'][c['target']] == 'C'
        assert sorted(c['labels']) == list('AAAC')
        assert d['labels'] == c['labels'][:support] + 'B' + c['labels'][support+1:]
        x, y = c['arms']['prior'], d['arms']['prior']
        assert f'M{support}' not in y['visible']
        if x['packet'] == y['packet']:
            assert x['sha'] == y['sha']
            unchanged.add(q)
        if all(y[j]['use'][support] == '1' for j in JUDGES):
            credited.add(q)
    assert (len(unchanged), len(credited), len(credited & unchanged)) == (17, 10, 8)
    for judge, expected in zip(JUDGES, ([14, 8], [16, 8])):
        assert [sum(exact(rows[q,t], rows[q,t]['arms']['prior'], judge)
                    for q in unchanged) for t in 'CD'] == expected


def check_suitability(rows):
    assert len(rows) == len({r['row'] for r in rows}) == 47
    outcomes = Counter()
    # Bit order: withheld (original, alternate), then writer (original, alternate).
    for r in rows:
        if not r['changed']:
            assert r['arms']['withheld'] == r['arms']['writer']
        patterns = {''.join(r['arms'][k][p][j] for k in ('withheld', 'writer')
                            for p in ('orig', 'alt')) for j in JUDGES}
        assert all(len(s) == 4 and set(s) <= set('01') for s in patterns)
        outcomes[patterns.pop() if len(patterns) == 1 else 'disagree'] += 1
    assert outcomes == {'0111': 8, '1110': 4, '0110': 2, 'disagree': 13,
                        '1111': 14, '0101': 5, '0000': 1}


def check(root):
    root = Path(root)
    rows = indexed(root/'prior_full.json')
    lists = indexed(root/'lists.json')
    check_packets(rows, indexed(root/'projection_trace.json'), lists, indexed(root/'full.json'))
    check_corrections(rows, lists)
    check_substitution(rows)
    check_suitability(json.loads((root/'paired_grades.json').read_bytes()))
    print('Source restriction, corrections, unchanged writer inputs and paired user grades verified.')


if __name__ == '__main__':
    check(Path(__file__).resolve().parent)
