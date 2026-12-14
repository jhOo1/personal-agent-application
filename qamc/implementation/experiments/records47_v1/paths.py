"""Retrospective decomposition on the fixed 47-question panel. No inference."""
from collections import Counter, defaultdict
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def classify(row):
    roles = row['labels']
    before = set(row['arms']['drive']['seen'])
    after = set(row['arms']['compiled']['seen'])
    add = ''.join(sorted(roles[i] for i in after - before))
    remove = ''.join(sorted(roles[i] for i in before - after))
    if not add and not remove:
        return 'same'
    if set(add) == {'A'} and not remove:
        return 'adds_ignore_only'
    if not add and remove == 'C':
        return 'drops_one_drive_only'
    return 'other'


def audit(ledger, original):
    ix = {r['row']: r for r in original}
    assert len(ix) == len(original) == len(ledger) == 47
    assert ix.keys() == {row[0] for row in ledger}
    split = defaultdict(list)
    tape = []
    for i, size, same, grades in ledger:
        original = ix[i]
        assert size == len(original['labels'])
        category = classify(original)
        if category == 'same':
            assert all(v[1] == v[2] for v in grades)
        split[category].append(grades)
        tape.append([size, same, category, grades])
    assert [len(split[s]) for s in ('same','adds_ignore_only','drops_one_drive_only','other')] == [28,8,5,6]
    return tape


def report(tape):
    summary = {}
    for j, judge in enumerate(('Qwen','GLM')):
        rows = [g[j] for _, _, _, g in tape if g[j][2] is not None]
        deltas = []
        for first, second in ((1,2),(2,0)):
            delta = Counter(row[second][1]-row[first][1] for row in rows)
            deltas.append([delta[1], delta[0], delta[-1]])
        summary[judge] = {
            'n': len(rows),
            'whole_P_R_C': [sum(row[a][1] for row in rows) for a in (1,2,0)],
            'step_wins_ties_losses': deltas,
        }
        for category in sorted(set(row[2] for row in tape)):
            sample = [g[j] for _, _, k, g in tape if k == category and g[j][2] is not None]
            summary[judge][category] = [len(sample)] + [sum(row[a][1] for row in sample) for a in (1,2,0)]
    return summary


if __name__ == '__main__':
    ledger = json.loads((ROOT/'grades.json').read_bytes())
    source = json.loads((ROOT.parent/'mixed_prior_v1/mixed47.json').read_bytes())
    print(json.dumps(report(audit(ledger, source)), indent=2))
