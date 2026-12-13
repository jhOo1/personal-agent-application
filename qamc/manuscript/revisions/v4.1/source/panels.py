"""Replay the constructed-profile comparison. Requires only panels.json.

Each question groups four ordered label vectors (A, B, C, D profiles).
A/B/C within a vector mean Ignore/Support/Drive. Visibility masks use the
same four positions. Four writer arms are stored in each plan condition:
Empty, Full, Prior Drive, Compiled. Each ten-character value concatenates
two sets of four use bits and a suitability bit, GLM then DeepSeek. A dash
denotes a missing grade. Gate uses Full where Compiled exposes a record.

A table row gives the arm, then suitable and exact counts for GLM, then
suitable and exact counts for DeepSeek. Missing grades earn zero. Optional
historical rechecks are applied only to the planned sensitivity tables.
"""
from collections import Counter
from pathlib import Path
import json

HERE = Path(__file__).resolve().parent
ARMS = ('Empty', 'Full', 'Gate', 'Prior Drive', 'Compiled')
JUDGES = ('GLM', 'DeepSeek')


def profiles(folder=HERE, screened=False, role=None):
    data = json.loads((Path(folder) / 'panels.json').read_bytes())
    assert len(data) == 20 and sum(q['overlap'] for q in data) == 1
    result = []
    for number, q in enumerate(data):
        assert len(q['rows']) == 4
        for tag, r, sorted_roles in zip('ABCD', q['rows'], ('AAAA', 'AAAB', 'AAAC', 'AABC')):
            assert ''.join(sorted(r['labels'])) == sorted_roles
            assert all(len(r[k]) == 4 and set(r[k]) <= set('01') for k in ('visible', 'prior'))
            for plan in ('planned', 'no_plan'):
                assert len(r[plan]) == 4
                for cell in r[plan]:
                    assert len(cell) == 10 and set(cell) <= set('01-')
                    for i in (0, 5):
                        assert '-' not in cell[i:i+4] or cell[i:i+4] == '----'
            if screened and (q['overlap'] or tag == 'D'):
                continue
            if role is None or tag == role:
                result.append(dict(r, question=number, tag=tag))
    return result


def value(row, arm, judge, planned=True, recheck=False):
    opened = '1' in row['visible']
    index = {'Empty': 0, 'Full': 1, 'Gate': int(opened), 'Prior Drive': 2, 'Compiled': 3}[arm]
    cell = row['planned' if planned else 'no_plan'][index]
    if planned and recheck:
        cell = row.get('recheck', {}).get(str(index), cell)
    i = 5*judge
    uses = cell[i:i+4]
    gold = ''.join('0' if c == 'A' else '1' for c in row['labels'])
    suitable, exact = int(cell[i+4] == '1'), int(uses == gold)
    return suitable, exact, suitable*exact, uses


def table(rows, planned=True, recheck=False):
    return [[arm] + [sum(value(r, arm, j, planned, recheck)[k] for r in rows)
                     for j in range(2) for k in range(2)] for arm in ARMS]


def paired(rows, control, recheck=False):
    """Compiled minus control. Each question contributes its sum over profiles."""
    def contrast(vals):
        return dict(wins=sum(x > 0 for x in vals), ties=vals.count(0),
                    losses=sum(x < 0 for x in vals), net=sum(vals))

    out = {}
    for j, judge in enumerate(JUDGES):
        out[judge] = {}
        for k, endpoint in enumerate(('suitable', 'exact', 'both')):
            by_q = Counter()
            delta = []
            for r in rows:
                v = value(r, 'Compiled', j, recheck=recheck)[k] - value(r, control, j, recheck=recheck)[k]
                by_q[r['question']] += v
                delta.append(v)
            out[judge][endpoint] = dict(profiles=contrast(delta), questions=contrast(list(by_q.values())))
    return out


def role_panel(rows):
    """Count actual expression of the applicable roles and avoidance of all Ignore items."""
    assert len(rows) == 20
    out = {}
    for arm in ARMS:
        entry = {}
        for j, judge in enumerate(JUDGES):
            hits = Counter()
            for r in rows:
                suitable, exact, both, use = value(r, arm, j, recheck=True)
                assert '-' not in use
                hits.update(suitable=suitable, exact=exact, both=both,
                            avoid_all_ignore=int(all(v == '0' for c,v in zip(r['labels'], use) if c == 'A')))
                for c, v in zip(r['labels'], use):
                    if c in 'BC':
                        hits['support' if c == 'B' else 'drive'] += int(v)
            entry[judge] = dict(hits)
        out[arm] = entry
    return out


def report(folder=HERE):
    rows = profiles(folder)
    sample = profiles(folder, screened=True)
    assert len(rows) == 80 and len(sample) == 57
    return dict(planned=table(rows), no_plan=table(rows, planned=False),
                rechecked=table(rows, recheck=True), screened57=table(sample, recheck=True),
                paired57={k: paired(sample, k, True) for k in ARMS[:-1]},
                roles={k: role_panel(profiles(folder, role=k)) for k in 'ABCD'})


if __name__ == '__main__':
    print(json.dumps(report(), indent=2))
