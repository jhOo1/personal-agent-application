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


def bsp(row, pool, judge):
    """Baseline, best shared draft and per-profile choices, in accepted profiles."""
    if 'E' not in pool:
        raise ValueError('The shared and separate candidate pools must include the baseline')
    pairs = [row[k][judge] for k in pool]
    baseline = sum(row['E'][judge])
    shared = max(map(sum, pairs))
    separate = sum(map(max, zip(*pairs)))
    assert 0 <= baseline <= shared <= separate <= 2
    # For two binary judgments, serving one profile has the same feasibility
    # under either choice rule. Only the second profile can produce a gap.
    some = int(any(any(pair) for pair in pairs))
    t, c = attainable(row, pool, judge)
    assert (shared, separate) == (some + c, some + t)
    assert separate - shared == t - c
    return baseline, shared, separate, shared - baseline, separate - shared


def decomposition(rows, data, pool_keys):
    """Compare all fixed pools containing E, then match distinct draft counts."""
    def totals(sample, pool):
        return {name: list(map(sum, zip(*(bsp(r, pool, j) for r in sample))))
                for j, name in enumerate(READINGS)}

    def count(record, pool):
        return len({record[0][CODES.index(k)] for k in pool})

    fixed, matched = {}, {}
    for n in range(1, 5):
        keys = [k for k in pool_keys if 'E' in k and len(k) == n]
        for pool in keys:
            histogram = Counter(count(record, pool) for record in data['rows'])
            fixed[pool] = dict(distinct=dict(sorted(histogram.items())), **totals(rows, pool))
        if n in (2, 3):
            # Use the same questions for every pool of this size. Eligibility
            # depends only on answer fingerprints, never on suitability.
            sample = [r for r, record in zip(rows, data['rows'])
                      if all(count(record, k) == n for k in keys)]
            matched[str(n)] = dict(n=len(sample), pools={k: totals(sample, k) for k in keys})
    return fixed, matched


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
    fixed, matched = decomposition(rows, data, scores)
    assert [matched[n]['n'] for n in ('2', '3')] == [28, 10]
    assert [fixed['EQ'][j] for j in READINGS] == [[67, 80, 83, 13, 3], [57, 70, 74, 13, 4],
                                                  [56, 69, 73, 13, 4]]
    assert [fixed[CODES][j] for j in READINGS] == [[67, 91, 94, 24, 3], [57, 88, 89, 31, 1],
                                                     [56, 87, 89, 31, 2]]
    assert all(fixed[k][j][-1] == scores[k][j][-1] for k in fixed for j in READINGS)
    assert scores['EQ']['intersection'] == [32, 28, 4]
    assert [scores[CODES][key] for key in READINGS] == [[47, 44, 3], [43, 42, 1], [43, 41, 2]]
    assert scores[CODES]['gap_both_judges'] == 1
    assert moves['intersection'] == [[4, 1, 10], [0, 1, 3], [0, 0, 28]]
    assert gains['both_judges'] == dict(gains=14, shared_answer=dict(Q=10, B=7, F=8, QF=13, EQBF=13),
                                        both_profiles_gain=0, alternate_accepts_both_drafts=8)
    return dict(n=len(rows), arms=dict(zip(CODES, ARMS)), distinct_drafts_per_question=dict(multiplicity),
                axes=['T', 'C', 'T-C'], pools=scores, original_gains=gains,
                bsp_axes=['B', 'S', 'P', 'S-B', 'P-S'], bsp=fixed, matched_distinct=matched,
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
    print('B/S/P/S-B/P-S in accepted profiles. Baseline B always uses E.')
    print('Pool                GLM             DeepSeek          Intersection')
    for k, sample in [('all', dict(n=result['n'], pools=result['bsp'])),
                      *result['matched_distinct'].items()]:
        group = 'All questions' if k == 'all' else f'Exactly {k} distinct drafts in every listed pool'
        print(group, '-', sample['n'], 'questions,', 2*sample['n'], 'profiles')
        for pool, values in sample['pools'].items():
            cells = ['/'.join(map(str, values[j])) for j in READINGS]
            print(f"{pool:5} {cells[0]:>18} {cells[1]:>20} {cells[2]:>21}")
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
