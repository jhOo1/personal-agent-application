"""Reconstruct 24 disjoint advice questions with two active histories each."""
import argparse
from collections import Counter
from difflib import SequenceMatcher
from hashlib import sha256
from itertools import combinations, permutations
from pathlib import Path
from zipfile import ZipFile
import json
import re
import unicodedata

VERSION = '0f8bce80a03e6b86426485264b14ae7de49cc8f9'
PREFIX = 'RPEval-' + VERSION
TYPES = ('ignore', 'supportive', 'dominant')
SMOKE = (60, 129, 136)
PREVIOUS = (58, 147, 49, 144, 115, 99, 97, 12, 166, 151, 148, 171, 35, 181, 69, 164, 196, 8, 65, 62)
N = 24
SOURCE_DIGEST = '27bb4a23aed3777e71e8fd0a716340b9e5f98753d8d108ebdda00684071ed6b6'


def digest(item):
    return sha256(json.dumps(item, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def rank(*items):
    return digest(['paired-switch-v1', *items])


def norm(text):
    return ''.join(re.findall(r'\w', unicodedata.normalize('NFKC', text).casefold()))


def near(x, y, threshold=.72):
    seq = SequenceMatcher(None, x, y, autojunk=False)
    return (seq.real_quick_ratio() >= threshold and seq.quick_ratio() >= threshold
            and seq.ratio() >= threshold)


def records(row):
    for key in TYPES:
        yield from row[key]


def public(row):
    for key in ('persona', 'implicit_persona'):
        value = row.get(key, [])
        yield from ([value] if isinstance(value, str) else value)


def bigrams(text):
    return set(zip(text, text[1:]))


def pairs(texts, common, index):
    options = []
    # Rare shared bigrams flag repeated topics. Also limit overlap in common phrases.
    for i, j in combinations(range(len(texts)), 2):
        a, b = norm(texts[i]), norm(texts[j])
        x, y = bigrams(a), bigrams(b)
        if not x or not y or (x & y) - common:
            continue
        if 200 * len(x & y) > 15 * (len(x) + len(y)):
            continue
        if near(a, b, .35) or near(b, a, .35):
            continue
        options.append((i, j))
    return sorted(options, key=lambda p: rank('pair', index, *p))


def load(path):
    with ZipFile(path) as z:
        pool = json.loads(z.read(f'{PREFIX}/data_generation/data.json'))
        names = sorted(k for k in z.namelist()
                       if k.startswith(f'{PREFIX}/benchmark_dataset/') and k.endswith('testset.json'))
        formal = [row for k in names for row in json.loads(z.read(k))]
    return pool, formal


def eligible(pool, formal):
    old = [pool[i] for i in SMOKE + PREVIOUS]
    questions = {norm(r['question']) for r in formal + old}
    taken = {norm(s) for r in formal for s in public(r)}
    taken.update(norm(s) for r in old for s in records(r))
    texts = [norm(s) for r in pool for s in r['dominant']]
    freq = Counter(pair for s in texts for pair in bigrams(s))
    common = {pair for pair, ct in freq.items() if 20*ct >= len(texts)}
    candidates = {}
    counts = Counter()
    for i, rec in enumerate(pool):
        if len(rec['ignore']) < 2 or not rec['supportive'] or len(rec['dominant']) < 2:
            continue
        counts['roles'] += 1
        q = norm(rec['question'])
        if any(near(q, ref) or near(ref, q) for ref in questions):
            continue
        counts['question'] += 1
        facts = [norm(t) for t in records(rec)]
        if len(set(facts)) < len(facts) or taken.intersection(facts):
            continue
        counts['records'] += 1
        options = pairs(rec['dominant'], common, i)
        if options:
            candidates[i] = options
    counts['drive_pair'] = len(candidates)
    selected, used_questions, used_facts = {}, [], set()
    for i in sorted(candidates, key=lambda k: rank('question', k)):
        q = norm(pool[i]['question'])
        facts = {norm(t) for t in records(pool[i])}
        if used_facts.intersection(facts) or any(near(q, ref) or near(ref, q) for ref in used_questions):
            continue
        used_questions.append(q)
        used_facts.update(facts)
        selected[i] = candidates[i]
    counts['distinct'] = len(selected)
    return selected, dict(counts)


class NearIndex:
    """Screen by exact character multiset overlap before comparing both orders."""

    def __init__(self, texts):
        self.tokens, self.data = {}, []
        for text in sorted(texts):
            self.add(text)

    def bits(self, text):
        # Give the nth occurrence its own bit. Intersection counts common
        # characters with multiplicity, an upper bound on ordered matches.
        value = 0
        for c, count in Counter(text).items():
            for n in range(count):
                value |= 1 << self.tokens.setdefault((c, n), len(self.tokens))
        return value

    def add(self, text):
        self.data.append((text, self.bits(text)))

    def matches(self, text):
        bits = self.bits(text)
        for ref, mask in self.data:
            if 200 * (bits & mask).bit_count() < 72 * (len(ref) + len(text)):
                continue
            if near(text, ref) or near(ref, text):
                return True
        return False


def choose(rec, i, options, seen):
    def ordered(key, indices):
        return sorted(indices, key=lambda j: rank('record', i, key, j))

    valid = {key: [j for j, text in enumerate(rec[key]) if not seen.matches(norm(text))]
             for key in TYPES}
    drives = [pair for pair in options if all(j in valid['dominant'] for j in pair)]
    for a in combinations(ordered('ignore', valid['ignore']), 2):
        for b in ordered('supportive', valid['supportive']):
            for pair in drives:
                left, right = ordered('dominant', pair)
                labels = dict(ignore=list(a), supportive=[b], dominant=[left, right])
                facts = [norm(rec[t][j]) for t in TYPES for j in labels[t]]
                if any(near(x, y) or near(y, x) for x, y in combinations(facts, 2)):
                    continue
                for text in facts:
                    seen.add(text)
                return labels
    return None


def draw(pool, formal, candidates):
    old = [pool[i] for i in SMOKE + PREVIOUS]
    past = {norm(t) for r in formal for t in public(r)}
    past.update(norm(t) for r in old for t in records(r))
    seen = NearIndex(past)
    selected = {}
    for i, options in candidates.items():
        choice = choose(pool[i], i, options, seen)
        if choice is not None:
            selected[i] = choice
        if len(selected) == N:
            break
    assert len(selected) == N
    return selected


def build(path):
    """Return L/R neighbors and an index-only manifest for the pinned RPEval ZIP."""
    pool, formal = load(path)
    source = digest([pool, formal])
    if source != SOURCE_DIGEST or (len(pool), len(formal)) != (756, 600):
        raise ValueError('Input data differ from the pinned RPEval release')
    candidates, counts = eligible(pool, formal)
    selected = draw(pool, formal, candidates)
    layouts = {''.join(p) for p in permutations('AABC')}
    schedule = sorted(((p, rep) for p in layouts for rep in (0, 1)),
                      key=lambda x: rank('slots', *x))
    rows, sources = [], []
    for (i, choice), (roles, _) in zip(selected.items(), schedule, strict=True):
        rec = pool[i]
        slot = roles.index('C')
        for side, drive in zip(('L', 'R'), choice['dominant'], strict=True):
            fixed = iter(choice['ignore'])
            history = [rec['ignore'][next(fixed)] if k == 'A' else
                       rec['supportive'][choice['supportive'][0]] if k == 'B' else
                       rec['dominant'][drive] for k in roles]
            rows.append(dict(id=i, tag=side, position=slot, question=rec['question'],
                             history=history, roles=roles))
        assert [j for j, (a, b) in enumerate(zip(rows[-2]['history'], rows[-1]['history']))
                if a != b] == [slot]
        sources.append([*choice['ignore'], *choice['supportive'], *choice['dominant']])
    left = rows[::2]
    assert len(rows) == 2*N and len({norm(r['question']) for r in left}) == N
    assert len({norm(t) for r in rows for t in r['history']}) == 5*N
    assert Counter(r['roles'] for r in left) == {layout: 2 for layout in layouts}
    for k in 'BC':
        assert Counter(r['roles'].index(k) for r in left) == {j: 6 for j in range(4)}
    meta = dict(version=VERSION, source_digest=source, pool=len(pool), official=len(formal),
                prior_smoke=list(SMOKE), prior_questions=list(PREVIOUS), screens=counts,
                eligible=len(candidates), ids=list(selected), positions=[r['position'] for r in left],
                support_positions=[r['roles'].index('B') for r in left], sources=sources,
                digest=digest(rows))
    return rows, meta


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive', type=Path)
    args = parser.parse_args()
    observed, manifest = build(args.archive)
    saved = json.loads(Path(__file__).with_name('MANIFEST.json').read_bytes())
    if manifest != saved:
        raise SystemExit('The reconstructed roster differs from MANIFEST.json')
    print(f"Verified {len(observed)} histories, {len(manifest['ids'])} questions")
    print(manifest['screens'])
    print('Roster digest', manifest['digest'])
