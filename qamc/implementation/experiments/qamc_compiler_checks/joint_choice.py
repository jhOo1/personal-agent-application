"""Question-level ceilings for serving two profiles from the same draft pool.

Run next to joint_choice.json. Optionally pass --sources paired_advice_v1
to verify row binding and draft fingerprints against the local score files.
Only Python's standard library is needed. No model or network calls.
"""
import argparse
from collections import Counter
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path


HERE = Path(__file__).resolve().parent
ARMS = ['withheld', 'writer', 'double', 'full']
CODES = 'EQBF'
JUDGES = ('glm-5.3-flash', 'deepseek-flash')
BITS = ['GLM_original', 'GLM_alternate', 'DeepSeek_original', 'DeepSeek_alternate']
READINGS = ('GLM', 'DeepSeek', 'intersection')
ROSTER = '53401d2f4997388ca58dac8ab64da1f4f56e38fd4bd6e2f3118f2998cd132c75'


def digest(value):
    wire = json.dumps(value, sort_keys=True, separators=(',', ':')).encode('ascii')
    return sha256(wire).hexdigest()


def extract(folder):
    """Join on original row. Release only local equality patterns and grades."""
    def indexed(name):
        rows = json.loads((Path(folder) / name).read_bytes())
        data = {r['row']: r for r in rows}
        assert len(data) == len(rows) == 47
        return data

    base, extra = indexed('outcomes.json'), indexed('additional.json')
    assert base.keys() == extra.keys()
    assert digest(sorted((i, r['alt'], r['roles']) for i, r in base.items())) == ROSTER
    assert len({x for i, r in base.items() for x in (i, r['alt'])}) == 94
    owners, bound = {}, []
    for i, r in base.items():
        keys, grades = [], []
        for arm in ARMS:
            source = r['arms'][arm]
            key = source['sha256']
            assert len(key) == 64 and int(key, 16) >= 0
            assert owners.setdefault(key, i) == i
            score = source if arm in ('writer', 'withheld') else extra[i][arm]
            bits = ''.join(score[h][g] for g in JUDGES for h in ('orig', 'alt'))
            assert len(bits) == 4 and set(bits) <= {'0', '1'}
            keys.append(key)
            grades.append(bits)
        assert r['qamc']['changed'] == (keys[0] != keys[1])
        bound.append((i, r['alt'], keys, grades))
    # The ordering is independent of file order, profile strings and grades.
    bound.sort(key=lambda item: digest(item[2]))
    compact = []
    for _, _, keys, grades in bound:
        aliases = ''.join(CODES[keys.index(key)] for key in keys)
        compact.append([aliases, *grades])
    return dict(arms=ARMS, bits=BITS, source_sha256=digest(bound), rows=compact)

FINGERPRINT = '3ef3bbc007a4a2f69fca7a7aa3eda7f57a93838ea07796f309a9e1fe29255623'


def decode(data):
    """Interpret identical-draft aliases once per question, checking all grades."""
    assert digest(data) == FINGERPRINT, 'Data, field order or question ordering changed'
    assert data['arms'] == ARMS and data['bits'] == BITS and len(data['rows']) == 47
    for aliases, *grades in data['rows']:
        assert len(aliases) == len(grades) == len(CODES)
        row = {}
        for i, (key, bits) in enumerate(zip(aliases, grades)):
            first = CODES.index(key)
            assert first <= i and aliases[first] == key and grades[first] == bits
            assert len(bits) == 4 and set(bits) <= {'0', '1'}
            glm, ds = tuple(map(int, bits[:2])), tuple(map(int, bits[2:]))
            # Require the same draft to pass both judges before any maximization.
            row[CODES[i]] = (glm, ds, tuple(x & y for x, y in zip(glm, ds)))
        yield row


def attainable(row, pool, judge):
    """T allows a draft per profile. C requires a single draft for both."""
    pairs = [row[k][judge] for k in pool]
    t = int(all(any(column) for column in zip(*pairs)))
    c = int(any(all(pair) for pair in pairs))
    assert 0 <= c <= t
    return t, c


def pools(rows):
    out = {}
    for n in range(1, len(CODES) + 1):
        for subset in combinations(CODES, n):
            key = ''.join(subset)
            values = [[attainable(r, key, j) for j in range(3)] for r in rows]
            totals = {}
            for j, name in enumerate(READINGS):
                t, c = map(sum, zip(*(entry[j] for entry in values)))
                totals[name] = [t, c, t-c]
            # This requires a gap for each judge. It differs from computing
            # the gap on the intersection of their accepted answer sets.
            totals['gap_both_judges'] = sum(all(t > c for t, c in x[:2]) for x in values)
            out[key] = totals
    return out


def expansion(rows):
    """Track the same questions as the pool grows from EQ to EQBF."""
    out = {}
    for j, name in enumerate(READINGS):
        # T+C encodes infeasible (0), split only (1), shared feasible (2).
        moves = Counter((sum(attainable(r, 'EQ', j)), sum(attainable(r, CODES, j)))
                        for r in rows)
        assert all(old <= new for old, new in moves)
        out[name] = [[moves[x, y] for y in range(3)] for x in range(3)]
    return out


def gain_panel(rows):
    """Freeze the original-user Q-versus-E gains before expanding the pool."""
    result = {}
    for j, name in enumerate((*READINGS[:2], 'both_judges')):
        judges = (j,) if j < 2 else (0, 1)
        # Both must reject E and both must accept Q on the original profile.
        # Failure of E under an intersection score is insufficient.
        gains = [r for r in rows if all(r['Q'][g][0] > r['E'][g][0] for g in judges)]
        common = {pool: sum(attainable(r, pool, j)[1] for r in gains)
                  for pool in ('Q', 'B', 'F', 'QF', CODES)}
        jointly_helped = sum(all(r['Q'][g][1] > r['E'][g][1] for g in judges) for r in gains)
        already_ok = sum(all(r['Q'][g][1] == r['E'][g][1] == 1 for g in judges) for r in gains)
        result[name] = dict(gains=len(gains), shared_answer=common, both_profiles_gain=jointly_helped,
                            alternate_accepts_both_drafts=already_ok)
    return result


def report(folder=HERE, sources=None):
    data = json.loads((Path(folder) / 'joint_choice.json').read_bytes())
    if sources is not None:
        assert extract(sources) == data, 'Local row links, answers or grades differ'
    rows = list(decode(data))
    multiplicity = Counter(len(set(row[0])) for row in data['rows'])
    assert multiplicity == {2: 6, 3: 31, 4: 10}
    scores, gains, moves = pools(rows), gain_panel(rows), expansion(rows)
    assert scores['EQ']['intersection'] == [32, 28, 4]
    assert [scores[CODES][key] for key in READINGS] == [[47, 44, 3], [43, 42, 1], [43, 41, 2]]
    assert scores[CODES]['gap_both_judges'] == 1
    assert moves['intersection'] == [[4, 1, 10], [0, 1, 3], [0, 0, 28]]
    assert gains['both_judges'] == dict(gains=14, shared_answer=dict(Q=10, B=7, F=8, QF=13, EQBF=13),
                                        both_profiles_gain=0, alternate_accepts_both_drafts=8)
    return dict(n=len(rows), arms=dict(zip(CODES, ARMS)), distinct_drafts_per_question=dict(multiplicity),
                axes=['T', 'C', 'T-C'], pools=scores, original_gains=gains,
                transition_order=['infeasible', 'split_only', 'shared'], EQ_to_EQBF=moves)


def display(result):
    print('E withheld, Q QAMC, B both controls off, F plain full history')
    print('T separate choices, C shared choice, gap T-C. All counts out of', result['n'])
    print('Intersection requires both graders to pass each draft/profile cell.')
    print('Last column counts questions with T-C = 1 under each grader separately.')
    print('Pool        GLM       DeepSeek    Intersection   Gap both')
    for pool, values in result['pools'].items():
        cells = ['/'.join(map(str, values[j])) for j in READINGS]
        print(f"{pool:5} {cells[0]:>10} {cells[1]:>12} {cells[2]:>14} {values['gap_both_judges']:>10}")
    print('Original-profile gains for Q over E. Shared-answer counts use each indicated pool.')
    for judge, values in result['original_gains'].items():
        print(judge, json.dumps(values))
    print('Rows EQ, columns EQBF. Both axes in order', ', '.join(result['transition_order']))
    for judge, values in result['EQ_to_EQBF'].items():
        print(judge, values)


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Enable assertions to verify the frozen data.')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--sources', type=Path, help='optional local paired_advice_v1 directory')
    parser.add_argument('--json', action='store_true', help='print machine-readable counts')
    args = parser.parse_args()
    result = report(sources=args.sources)
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        display(result)
