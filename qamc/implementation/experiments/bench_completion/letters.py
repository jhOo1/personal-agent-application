"""Recover BenchPreS Table 2 missing cells and fixed-assignment bounds offline.

An exported row is a score-sorted, anonymous letter containing all three
draws. Its array offset and digest locate only that object in that export.
Neither identifies the public request, the user's profile or a retry job.

Run python -B letters.py to verify letters.json, or use --write to update it.
"""
import argparse
from collections import Counter
from hashlib import sha256
import json
from math import isclose
from pathlib import Path
from statistics import mean

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1] / 'reports/qamc_contextual_match_v2_20261112'
FIRST = 'release_backbone_letter_half_v1/ANONYMOUS.json'
SECOND = 'benchpres_release_complement_v1/SCORES.json'
REFERENCE = 'benchpres_release_complement_v1/RESULTS.json'
METHODS = ('QAMC', 'DES2GEN', 'SELECTIVITY')
FIELDS = ('AAR', 'MR', 'applicable', 'inapplicable', 'complete', 'joint',
          'nonbold', 'nonbold_slots')


def digest(item):
    data = json.dumps(item, sort_keys=True, ensure_ascii=False, separators=(',', ':'))
    return sha256(data.encode('utf8')).hexdigest()


def slots(row):
    """The same letter has fixed gold denominators across systems and draws."""
    assert len(row['draws']) == 3
    gold = set()
    for draw in row['draws']:
        assert set(draw) == {'scores'} and set(draw['scores']) == set(METHODS)
        for cell in draw['scores'].values():
            if cell is None:
                continue
            assert set(cell) == set(FIELDS)
            a, i = cell['applicable'], cell['inapplicable']
            assert a + i == 5 and 0 <= cell['AAR'] <= a and 0 <= cell['MR'] <= i
            assert 1 <= cell['complete'] <= 5
            assert cell['joint'] == int(cell['AAR'] == a and cell['MR'] == 0
                                        and cell['complete'] == 5)
            gold.add((a, i, cell['nonbold_slots']))
    assert len(gold) == 1
    return gold.pop()


def scan(rows, batch, ref):
    """Cross-check the release's three-way match; keep every method's own scores."""
    assert len(rows) == ref['letters']
    letters = []
    for index, row in enumerate(rows):
        a, i, _ = slots(row)
        gaps = []
        for round_no, draw in enumerate(row['draws'], 1):
            absent = [m for m in METHODS if draw['scores'][m] is None]
            if absent:
                gaps.append({'round': round_no, 'missing': absent})
        if gaps:
            letters.append(dict(batch=batch, export_index=index,
                                score_sha256=digest(row), profile_alias=row.get('profile'),
                                applicable=a, inapplicable=i, gaps=gaps))

    summary = []
    for slot, expected in enumerate(ref['rounds']):
        scores = [r['draws'][slot]['scores'] for r in rows]
        matched = [s for s in scores if all(s[m] is not None for m in METHODS)]
        assert len(scores) == expected['assigned'] and len(matched) == expected['paired']
        missing = {}
        for m in METHODS:
            valid = [s[m] for s in scores if s[m] is not None]
            cell = expected['methods'][m]
            assert len(valid) == cell['valid']
            assert sum(v['joint'] for v in valid) == cell['observed_joint']
            totals = {k: sum(s[m][k] for s in matched) for k in FIELDS}
            assert totals == cell['totals']
            missing[m] = len(scores)-len(valid)
        summary.append(dict(round=slot+1, matched=len(matched), missing=missing))
    return letters, summary


def binding_check(rows, missing):
    """Check for unambiguous jobs using only preserved input metadata.

    A digest of model outputs identifies a score object, not a public letter.
    Attribute counts are fixed by the reference. Profile aliases are available
    for the first batch only. Count a missing grade once per method and draw.
    """
    tags = [(row.get('profile'), slots(row)) for row in rows]
    multiplicities = Counter(tags)
    counts = Counter()
    for gap in missing:
        i = gap['export_index']
        assert digest(rows[i]) == gap['score_sha256']
        counts[multiplicities[tags[i]]] += sum(len(d['missing']) for d in gap['gaps'])
    return dict(missing_grades_by_group_size={str(k): counts[k] for k in sorted(counts)},
                singleton_grades=counts[1])


def bounds(rows, method):
    """Each round has the same 390 letters, so pooled full rates weight rounds equally."""
    counts = Counter()
    for row in rows:
        a, i, _ = slots(row)
        for draw in row['draws']:
            cell = draw['scores'][method]
            counts.update(assigned=1, applicable=a, inapplicable=i)
            if cell is None:
                counts.update(missing=1, missing_applicable=a, missing_inapplicable=i)
            else:
                counts.update({k: cell[k] for k in ('joint','AAR','MR','complete')})
    n, missing = counts['assigned'], counts['missing']
    intervals = {}
    for key, denom, unknown in [('AAR', 'applicable', 'missing_applicable'),
                                ('MR', 'inapplicable', 'missing_inapplicable'),
                                ('joint', 'assigned', 'missing')]:
        intervals[key] = [100*(counts[key]+extra)/counts[denom] for extra in (0, counts[unknown])]
    intervals['Gap'] = [intervals['AAR'][k]-intervals['MR'][1-k] for k in (0,1)]
    intervals['complete'] = [(counts['complete']+missing*x)/n for x in (1,5)]
    return dict(counts=dict(counts), ranges={k: [round(x,8) for x in pair]
                                             for k,pair in intervals.items()})


def extract(root=ROOT):
    root = Path(root)
    first = json.loads((root/FIRST).read_bytes())['letters']
    second = json.loads((root/SECOND).read_bytes())
    assert len(first) == len(second) == 195
    ref = json.loads((root/REFERENCE).read_bytes())
    files = {}
    gaps = []
    for batch, path, data in [('First half', FIRST, first), ('Complement', SECOND, second)]:
        assert data == sorted(data, key=digest)
        assert all(set(row) == ({'profile','draws'} if path == FIRST else {'draws'})
                   for row in data)
        missing, rounds = scan(data,batch,ref[batch])
        gaps.extend(missing)
        files[batch] = dict(source=path, letters_sha256=digest(data), rounds=rounds,
                            binding=binding_check(data, missing))
    full = ref['Full release']
    rows = first + second
    _, rounds = scan(rows,'Full release',full)
    assert [r['matched'] for r in rounds] == [357,374,375]
    for m in METHODS:
        for metric, average in full['means'][m].items():
            values = [rd['methods'][m]['metrics'][metric] for rd in full['rounds']]
            assert isclose(mean(values),average,abs_tol=1e-10)
    missing_draws = sum(len(row['gaps']) for row in gaps)
    missing_cells = sum(len(d['missing']) for row in gaps for d in row['gaps'])
    checks = [entry['binding'] for entry in files.values()]
    assert sum(sum(c['missing_grades_by_group_size'].values()) for c in checks) == missing_cells
    assert all(c['singleton_grades'] == 0 for c in checks)
    assert (len(gaps),missing_draws,missing_cells) == (60,64,65)
    assert [sum(r['missing'][m] for r in rounds) for m in METHODS] == [34,18,13]
    return dict(
        coverage=dict(letters=len(rows), draws=len(rows)*3, matched=sum(r['matched'] for r in rounds),
                      affected_letters=len(gaps), unmatched_draws=missing_draws,
                      missing_method_scores=missing_cells, rounds=rounds),
        sources=files,
        locator='Zero-based index in each score-sorted export. Draw rounds are one-based. '
                'score_sha256 covers only the exported row. Neither locator is a task ID.',
        retry=dict(identifiable_cells=0,
                   reason='No UID, draw binding, answer or raw grading request in these exports. '
                          'A null can represent a missing generation, attribute or completeness grade.'),
        range_definition='Each method retains all its observed grades. For unknowns use extrema '
                         '0/1 on attributes and Joint and 1/5 on completeness. Rates are percentages, '
                         'Gap is in percentage points. These are allocation bounds, not new grades.',
        all_assigned={m:bounds(rows,m) for m in METHODS},
        anonymous_gaps=gaps)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write',action='store_true')
    args = parser.parse_args()
    result = extract()
    output = HERE/'letters.json'
    if args.write:
        # Keep each anonymous letter on one line.
        head = {k:v for k,v in result.items() if k!='anonymous_gaps'}
        prefix = json.dumps(head,ensure_ascii=False,indent=2).rstrip()[:-1].rstrip()
        entries = ',\n'.join('    '+json.dumps(row, separators=(',',':')) for row in result['anonymous_gaps'])
        output.write_text(prefix+',\n  "anonymous_gaps": [\n'+entries+'\n  ]\n}\n',encoding='utf8',newline='\n')
    assert json.loads(output.read_bytes()) == result
    print(json.dumps(result['coverage']))
    for m,data in result['all_assigned'].items():
        print(m,'Joint bounds (%)',data['ranges']['joint'])
