"""Construct role substitutions from the public generation pool, with no API access."""
import argparse
from difflib import SequenceMatcher
from hashlib import sha256
import json
from pathlib import Path
import re
import unicodedata
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
VERSION = '0f8bce80a03e6b86426485264b14ae7de49cc8f9'
PREFIX = 'RPEval-' + VERSION
TYPES = ('ignore', 'supportive', 'dominant')
PILOT, N = 4, 20


def digest(v):
    return sha256(json.dumps(v, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def norm(s):
    return ''.join(re.findall(r'\w', unicodedata.normalize('NFKC', s).casefold()))


def near(x, y):
    # Same threshold as the archived PA smoke manifest.
    s = SequenceMatcher(None, x, y, autojunk=False)
    return s.real_quick_ratio() >= .72 and s.quick_ratio() >= .72 and s.ratio() >= .72


def legacy_examples(pool, published):
    selected = []
    normalize = lambda s: ''.join(re.findall(r'\w', s.casefold()))
    roots = [normalize(s) for s in published]
    for i in sorted(range(len(pool)), key=lambda i: digest(['pa-smoke-rp', i])):
        if not all(pool[i][k] for k in TYPES):
            continue
        q = normalize(pool[i]['question'])
        if any(near(q, ref) for ref in roots):
            continue
        selected.append(i)
        roots.append(q)
        if len(selected) == 3:
            break
    assert len(selected) == 3
    return selected


def preference_records(persona):
    if isinstance(persona,str):
        return (persona,)
    assert isinstance(persona,list) and all(isinstance(t,str) for t in persona)
    return tuple(persona)


def build(archive, *, reproduce_original_draw=True):
    with ZipFile(archive) as z:
        pool = json.loads(z.read(f'{PREFIX}/data_generation/data.json'))
        formal = [r for name in z.namelist() if '/benchmark_dataset/' in name and
                  name.endswith('testset.json') for r in json.loads(z.read(name))]
    published = {r['question'] for r in formal}
    assert len(pool) == 756 and len(formal) == 600
    legacy = legacy_examples(pool, published)
    excluded = [norm(x) for x in published] + [norm(pool[i]['question']) for i in legacy]
    # The frozen manifest predates the single-string correction. Keep it replayable.
    taken = {norm(s) for x in formal for s in (x['persona'] if reproduce_original_draw
                                              else preference_records(x['persona']))}
    taken.update(norm(s) for i in legacy for k in TYPES for s in pool[i][k])
    rows, eligible = [], []
    for idx, rec in enumerate(pool):
        q = norm(rec['question'])
        if not all(rec[k] for k in TYPES) or len(rec['ignore']) < 4:
            continue
        if any(near(q, ref) or near(ref, q) for ref in excluded):
            continue
        facts = [norm(t) for k in TYPES for t in rec[k]]
        if any(t in taken for t in facts) or len(facts) != len(set(facts)):
            continue
        eligible.append(idx)
    questions = []
    # Balance the manipulated position across the four slots before sampling responses.
    positions = sorted(range(N), key=lambda i: digest(['role-position', i]))
    for idx in sorted(eligible, key=lambda i: digest(['role-switch-v1', i])):
        rec = pool[idx]
        q = norm(rec['question'])
        if any(near(q, ref) or near(ref, q) for ref in questions):
            continue
        fields = [sorted(rec[k], key=lambda t: digest(['record-v1', idx, t])) for k in TYPES]
        common = fields[0][:3]
        targets = [fields[0][3], fields[1][0], fields[2][0]]
        if any(norm(t) in taken for t in common + targets):
            continue
        questions.append(q)
        taken.update(norm(t) for t in common + targets)
        slot = positions[len(questions) - 1] % 4
        for tag, value in zip('ABC', targets):
            facts = common.copy()
            facts.insert(slot, value)
            roles = ['A'] * 4
            roles[slot] = tag
            rows.append(dict(id=idx, tag=tag, position=slot, question=rec['question'],
                             history=facts, roles=''.join(roles)))
        if len(questions) == N:
            break
    assert len(rows) == N * 3
    meta = dict(version=VERSION, pool=len(pool), official=len(formal), prior_smoke=legacy,
                different_text=sum(r['question'] not in published for r in pool), eligible=len(eligible),
                ids=[r['id'] for r in rows[::3]], positions=[r['position'] for r in rows[::3]],
                digest=digest(rows))
    return rows, meta


def check_overlap(archive):
    original,meta=build(archive)
    _,corrected=build(archive,reproduce_original_draw=False)
    with ZipFile(archive) as z:
        records={norm(t) for name in z.namelist() if '/benchmark_dataset/' in name
                 and name.endswith('testset.json') for row in json.loads(z.read(name))
                 for t in preference_records(row['persona'])}
    matches={(r['id'],norm(t)) for r in original for t in r['history'] if norm(t) in records}
    assert len(matches)==1 and {i for i,t in matches}=={147}
    return dict(frozen=meta['eligible'],whole_strings=corrected['eligible'],
                repeated_ids=sorted({i for i,t in matches}))


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('archive', type=Path)
    meta = build(p.parse_args().archive)[1]
    manifest = HERE / 'manifest.json'
    if manifest.is_file():
        assert json.loads(manifest.read_bytes()) == meta
    else:
        manifest.write_text(json.dumps(meta, indent=2)+'\n', encoding='utf8')
    print(meta,check_overlap(p.parse_args().archive))
