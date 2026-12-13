"""Read results.json. Wins and losses refer to the prior-only selector vs Compiled."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def report(folder=HERE):
    rows = json.loads((Path(folder) / 'results.json').read_bytes())
    assert len(rows) == 127
    out = {}
    for panel, n, eligible, projected in [('mixed47',47,12,10), ('constructed80',80,20,13)]:
        subset = [r for r in rows if r['panel'] == panel]
        assert len(subset) == n
        assert sum(r['eligible'] for r in subset) == eligible
        assert sum(r['projected'] for r in subset) == projected
        for r in subset:
            assert r['same'] == (not r['eligible'] or r['projected']) == (r['prior'] is None)
            assert r['same'] == r['same_answer']
        changes = [r for r in subset if not r['same']]
        fields = ['micro','macro'] if panel == 'mixed47' else ['suitable','exact']
        out[panel] = dict(profiles=n, eligible=eligible, identical=n-len(changes), changes=len(changes))
        for judge in subset[0]['base']:
            def values(r, arm):
                record = (r[arm] or r['base'])[judge]
                if panel == 'mixed47':
                    return record['figure14']
                gold = ''.join('0' if c=='A' else '1' for c in r['labels'])
                return [int(record['suitable']), int(record['use']==gold)]

            scores = out[panel][judge] = {}
            for j, field in enumerate(fields):
                paired = [(values(r,'base')[j], values(r,'prior')[j]) for r in subset]
                scores[field] = dict(den=sum(len(r['labels']) for r in subset) if field=='micro' else n,
                                     compiled=sum(a for a,b in paired), prior_only=sum(b for a,b in paired),
                                     wins=sum(a<b for a,b in paired), ties=sum(a==b for a,b in paired),
                                     losses=sum(a>b for a,b in paired))
    return out


if __name__ == '__main__':
    print(json.dumps(report(), indent=2))
