"""Recover the original packet before source projection using local receipts only."""
from pathlib import Path
from unittest.mock import patch
import json
import sys

HERE = Path(__file__).resolve().parent


def use_ids(uses):
    assert set(uses) <= {'influence', 'grounding', 'expression'}
    refs = {
        'influence': list(uses.get('influence', {}).get('positions', {})),
        'grounding': [s if isinstance(s, str) else s['memory_id'] for s in uses.get('grounding', [])],
        'expression': list(uses.get('expression', {}))
    }
    return {name: [int(ref[1:]) for ref in group] for name, group in refs.items()}


def extract(root):
    import run
    from evaluate import exclusion_policy
    cases, _ = run.prepare(root)  # Verifies original writer answer hashes.
    grades = json.loads((HERE/'mixed47.json').read_bytes())
    assert len(cases) == len(grades) == 47
    offline = run.Transport(root, True)
    records = []
    for r in grades:
        i = r['row']
        s = cases[i]
        assert r['route'] == s['route'] and r['labels'] == s['raw']['intent_type']
        # Stop at the writer, after reconstructing the proposal from cached calls.
        with patch.object(exclusion_policy, 'exclusion_writer', lambda w, i, m: w):
            _, _, proposal = run.terminal(s['r'], offline, True)
        packet = s['ev']
        before, after = [[int(m['memory_id'][1:]) for m in ev[0]] for ev in (proposal, packet)]
        assert after == r['arms']['compiled']['seen']
        assert [m for m in proposal[0] if int(m['memory_id'][1:]) in after] == packet[0]
        refs = use_ids(proposal[1])
        assert {k: [i for i in items if i in after] for k, items in refs.items()} == use_ids(packet[1])
        records.append(dict(row=i, before=before, links=refs))
    return records


def check(records, grades, paired):
    from collections import Counter
    refs = {z['row']:z for z in records}
    original = {s['row']:s for s in paired}
    assert len(records) == len(refs) == len(original) == len(paired) == len(grades) == 47
    assert set(refs) == set(original) == {r['row'] for r in grades}
    removed = {k:Counter() for k in ('empty', 'proposal', 'projection', 'retained')}
    route_roles = Counter()
    routes = Counter()
    lost_links = Counter()
    successes = Counter()
    gains = Counter()
    for r in grades:
        i, y = r['row'], r['labels']
        p = original[i]
        assert y == p['roles']
        pre, post = refs[i]['before'], r['arms']['compiled']['seen']
        assert pre == sorted(set(pre)) and set(post) <= set(pre) <= set(range(len(y)))
        assert post == [j for j in pre if j in post]
        empty = r['route'] in ('NATIVE_EMPTY','SHARED_EMPTY','EMPTY_NATIVE')
        assert empty == (not pre) == (not post)
        if r['route'] == 'NATIVE_OPEN':
            assert pre == post == list(range(len(y)))
        routes[r['route']] += 1
        if pre != post:
            assert r['route'] == 'SPECIALIST_COMPACT'
            routes['changed'] += 1
        links = refs[i]['links']
        assert set(links) == {'influence', 'grounding', 'expression'}
        assert set(j for group in links.values() for j in group) <= set(pre)
        for k, group in links.items():
            lost_links[k] += sum(j not in post for j in group)
        for j, c in enumerate(y):
            if j in post:
                stage = 'retained'
            elif j in pre:
                stage = 'projection'
            elif empty:
                stage = 'empty'
            else:
                stage = 'proposal'
            removed[stage][c] += 1
            if stage in ('empty', 'retained'):
                route_roles[r['route'],c] += 1
        # This paired suitability test uses the deployed writer, not the common
        # planned writer used for the role rubric. Join by row and role vector.
        group = 'visible' if any(y[j] == 'C' for j in post) else ('missed' if 'C' in y else 'absent')
        successes[group, 'total'] += 1
        joint = []
        for g in ('glm-5.3-flash', 'deepseek-flash'):
            w,h = (int(p['arms'][k]['orig'][g]) for k in ('writer','withheld'))
            assert w in (0,1) and h in (0,1)
            if empty:
                assert w == h
            successes[group,g,'with'] += w
            successes[group,g,'without'] += h
            successes[group,g,'losses'] += int(w < h)
            joint.append(w-h)
        successes[group,'joint'] += int(joint == [1,1])
        if joint == [1,1]:
            gains[r['route']] += 1
    assert gains == {'SPECIALIST_COMPACT':8, 'NATIVE_OPEN':5, 'KEEP':1}
    assert lost_links == {'influence':8, 'grounding':18, 'expression':6}
    def roles(c):
        return [c[k] for k in 'ABC']
    counts = {k:roles(v) for k,v in removed.items()}
    assert counts == dict(empty=[80,25,4],proposal=[61,4,7],
                          projection=[18,6,1],retained=[45,4,28])
    assert [routes[k] for k in ('NATIVE_EMPTY','SHARED_EMPTY','EMPTY_NATIVE','NATIVE_OPEN',
                               'SPECIALIST_COMPACT','KEEP','changed')] == [13,5,1,7,20,1,10]
    assert route_roles['NATIVE_OPEN','A'] == 31
    assert [route_roles[k,'C'] for k in ('NATIVE_EMPTY','SHARED_EMPTY','EMPTY_NATIVE')] == [2,1,1]
    by_drive = {}
    for k in ('visible','missed','absent'):
        by_drive[k] = [successes[k,'total'],successes[k,'joint']]
        for g in ('glm-5.3-flash', 'deepseek-flash'):
            assert successes[k,g,'losses'] == 0
            by_drive[k] += [successes[k,g,'with'], successes[k,g,'without']]
    assert by_drive == {'visible':[23,14,21,5,19,4], 'missed':[7,0,2,2,1,1], 'absent':[17,0,16,16,14,14]}
    return dict(by_stage=counts, withdrawn_links=dict(lost_links), by_drive=by_drive)


if __name__ == '__main__':
    data = json.loads((HERE/'mixed47.json').read_bytes())
    if (HERE/'paired_grades.json').exists():
        pairs = json.loads((HERE/'paired_grades.json').read_bytes())
    else:
        pairs = json.loads((HERE.parent/'paired_advice_v1/outcomes.json').read_bytes())
    report = HERE/'packet47.json'
    if len(sys.argv)>1:
        trace = extract(Path(sys.argv[1]))
        check(trace, data, pairs)
        if '--write' in sys.argv:
            report.write_text(json.dumps(trace,indent=1)+'\n',encoding='utf8',newline='\n')
        assert trace == json.loads(report.read_bytes())
    print(check(json.loads(report.read_bytes()), data, pairs))
