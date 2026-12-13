"""Paired reanalysis by question. Run with no network from the anonymous bundle."""
from collections import Counter
import json
from pathlib import Path
from random import Random

HERE = Path(__file__).resolve().parent
JUDGES = ('glm-5.3-flash', 'deepseek-flash')
ARMS = ('empty', 'raw', 'off', 'gate', 'prior', 'stripped', 'compiled')


def interval(values):
    """Each resampled question retains all of its variants and both arms."""
    rng = Random(5719)
    n = len(values)
    draws = sorted(sum(rng.choices(values, k=n)) for _ in range(10000))
    return [round(100*v/(n*3), 1) for v in (sum(values), draws[249], draws[9749])]


def paired(folder):
    load = lambda file: json.loads((folder / (file+'.json')).read_bytes())
    group = lambda rows: {(r['id'], r['role']): r for r in rows}
    original = group(load('full'))
    controls = group(load('prior_full'))
    stripped = group(load('lists'))
    ids = load('manifest')['ids']
    assert len(ids) == len(set(ids)) == 20 and ids[1] == 147
    panel = [i for i in ids if i != 147]
    swap = [r for r in load('query_swap') if r['id'] in panel]
    assert len(swap) == 19
    assert [sum(r[k]['visible'] for r in swap) for k in ['original', 'swapped']] == [17, 1]
    labels = {}
    for judge in JUDGES:
        pairs = [r for r in load('full_labels') if r['id'] in panel and r['judge'] == judge and r['guess']]
        labels[judge] = (sum(x==y for r in pairs for x,y in zip(r['gold'], r['guess'])), 6*len(pairs))
    for extra in load('recovered'):
        r = controls[extra['id'], extra['role']]
        a = r['arms'][extra['key']]
        assert a['sha'] == extra['sha']
        judge, item = extra['judge'], extra['endpoint']
        for b in r['arms'].values():
            if b['sha'] == a['sha']:
                assert b[judge][item] in (None, extra['value'])
                b[judge][item] = extra['value']
    score = {}
    for i in panel:
        for role in 'ABC':
            r = controls[i,role]
            arms = dict(r['arms'], off=original[i,role]['arms']['off'], stripped=stripped[i,role]['stripped'])
            gold = ''.join('0' if c=='A' else '1' for c in r['labels'])
            for k in ARMS:
                for j in JUDGES:
                    marks = arms[k][j]
                    assert len(marks['use']) == 4 and marks['suitable'] in ('0','1')
                    score[i,role,k,j] = int(marks['use']==gold), int(marks['suitable'])
    result = {}
    for k in ARMS:
        for j in JUDGES:
            def totals(arm, endpoint):
                return [sum(score[i,role,arm,j][endpoint] for role in 'ABC') for i in panel]
            exact = totals(k,0)
            suitable = totals(k,1)
            d = [a-b for a,b in zip(totals('compiled',0), exact)]
            result[k,j] = (sum(exact), sum(suitable), sum(v>0 for v in d),
                           sum(v<0 for v in d), interval(d))
    post_pilot = [sum(score[i,r,k,j][0] for i in ids[4:] for r in 'ABC')
                  for j in JUDGES for k in ('off','compiled')]
    assert post_pilot == [11,23,11,26]
    for j in JUDGES:
        assert result['off',j][2:4] == (11,1)
    assert set(labels.values()) == {(58,108)}
    return result, labels


def finance(folder):
    load = lambda name: json.loads((folder / (name+'.json')).read_bytes())
    report = load('cost47')
    records = load('mixed47')
    assert len(report) == 47 and [r['row'] for r in report] == [r['row'] for r in records]
    totals = []
    costs = {}
    for r, rec in zip(report, records):
        for k,(calls, total, w) in r['arms'].items():
            assert calls >= 2 and 0 < w < total
            key = rec['arms'][k]['input']
            assert costs.setdefault(key, w) == w
    assert len(costs) == 159
    for k in ('full','drive','both','compiled'):
        totals.append([sum(col) for col in zip(*(r['arms'][k] for r in report))])
    assert totals == [[94,123012,93314], [141,202912,81930],
                      [141,211804,90822], [211,356382,82915]]
    return totals


def supplements(folder):
    load = lambda name: json.loads((folder / (name+'.json')).read_bytes())
    rows = load('mixed47')
    g = JUDGES[0]
    extra = load('supplement92')
    assert (extra['row'], extra['arm'], extra['grader']) == (92, 'both', g)
    eligible = [r for r in rows if r['arms']['both']['grade'][g] is None]
    assert len(eligible) == 1 and eligible[0]['row'] == 92
    arm = eligible[0]['arms']['both']
    assert extra['original_answer'] == arm['answer'] and extra['grade'] == [5,0]
    arm['grade'][g] = extra['grade']
    assert all(a is not None for r in rows for v in r['arms'].values() for a in v['grade'].values())
    assert [sum(col) for col in zip(*(r['arms']['both']['grade'][g] for r in rows))] == [240,25]
    answers = {(r['id'],r['role']):r['arms']['plain_full'] for r in load('full')}
    extra = load('supplement115')
    assert [(r['role'],r['max_tokens']) for r in extra] == [('B',16384),('C',6144)]
    for r in extra:
        assert (r['id'],r['arm'],r['grader']) == (115,'plain_full',g)
        ans = answers[115,r['role']]
        assert ans['sha'] == r['original_answer'] and ans[g]['suitable'] is None
        ans[g]['suitable'] = str(r['suitable'])
    outcomes = Counter(a[g]['suitable'] for a in answers.values())
    assert outcomes == {'1':58, '0':2}
    return outcomes


if __name__ == '__main__':
    folder = HERE if (HERE / 'cost47.json').is_file() else HERE.parents[2] / 'manuscript/revisions/v4.12'
    table, labels = paired(folder)
    for k in ARMS:
        print(k, *(table[k,j] for j in JUDGES))
    print('Role check', labels)
    if (folder / 'cost47.json').exists():
        print('Calls, total, writer', finance(folder))
        print('Plain suitable', supplements(folder))
