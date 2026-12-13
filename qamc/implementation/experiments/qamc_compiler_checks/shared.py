"""Offline within-question contrasts for the 47 two-history comparisons.

Run beside paired_grades.json or from the experiment directory. All tables
count questions. Optional source checks read local files only.
"""
import argparse
from collections import Counter
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from typing import NamedTuple
from zipfile import ZipFile


HERE = Path(__file__).resolve().parent
JUDGES = ('glm-5.3-flash', 'deepseek-flash')
ORDER = (1, 0, -1)
# Order-independent fingerprint of the 47 (original row, alternate row, roles)
# triples identified by the public question-selection rules in check_roster.
ROSTER = '53401d2f4997388ca58dac8ab64da1f4f56e38fd4bd6e2f3118f2998cd132c75'


def digest(value):
    return sha256(json.dumps(value, ensure_ascii=False, separators=(',', ':')).encode()).hexdigest()


class Ratings(NamedTuple):
    original_on: int
    original_off: int
    alternate_on: int
    alternate_off: int

    def changes(self):
        return self.original_on - self.original_off, self.alternate_on - self.alternate_off

    def tests(self):
        gain = self.original_on > self.original_off
        exclusive = self.original_on > self.alternate_on
        return gain, exclusive


def read_pair(arms, on='writer'):
    def score(arm, history, judge):
        bit = arms[arm][history][judge]
        if bit not in ('0', '1'):
            raise ValueError('Suitability requires one binary grade per draft, history and judge')
        return int(bit)

    return tuple(Ratings(*(score(arm, h, judge) for h in ('orig', 'alt')
                           for arm in (on, 'withheld'))) for judge in JUDGES)


def table(pairs, order=(True, False)):
    counts = Counter(pairs)
    cells = [[counts[i, j] for j in order] for i in order]
    assert sum(map(sum, cells)) == sum(counts.values())
    return dict(n=sum(counts.values()), cells=cells)


def tables(grades):
    return dict(changes=table((r.changes() for r in grades), ORDER),
                gain_exclusive=table(r.tests() for r in grades),
                accepted_gain_exclusive=table(r.tests() for r in grades if r.original_on))


def joint(pairs):
    """Both judges must identify the very same directional change."""
    gains = [(a, b) for a, b in pairs if a.tests()[0] and b.tests()[0]]
    exclusive = [(a, b) for a, b in pairs if a.tests()[1] and b.tests()[1]]
    compatible = [(a, b) for a, b in gains if a.alternate_on and b.alternate_on]
    overlaps = sum(a.tests()[1] and b.tests()[1] for a, b in gains)
    return dict(n=len(pairs), gains=len(gains),
                losses=sum(a.changes()[0] == b.changes()[0] == -1 for a, b in pairs),
                on_passes={name: [sum(pair[j].original_on for pair in pairs),
                                  sum(pair[j].alternate_on for pair in pairs)]
                           for j, name in enumerate(JUDGES)},
                gains_compatible=len(compatible),
                gains_both_drafts_compatible=sum(a.alternate_off and b.alternate_off
                                                for a, b in compatible),
                gains_exclusive=overlaps, gains_alternate_disputed=len(gains)-len(compatible)-overlaps,
                exclusive=len(exclusive),
                exclusive_off_passes_both=sum(a.original_off and b.original_off
                                              and a.alternate_off and b.alternate_off
                                              for a, b in exclusive))


def check_roster(rows, archive):
    """Independently rebuild question pairs from the local public RPEval ZIP."""
    data = Path(archive).read_bytes()
    with ZipFile(BytesIO(data)) as z:
        if 'rp.zip' in z.namelist():
            data = z.read('rp.zip')
    with ZipFile(BytesIO(data)) as z:
        raw = json.loads(z.read('RPEval-0f8bce80a03e6b86426485264b14ae7de49cc8f9/'
                                'benchmark_dataset/explicit_preference/multi_testset.json'))
    chosen = {}
    for i in sorted(range(len(raw)), key=lambda i: digest(['link-v1', i])):
        labels = set(raw[i]['intent_type'])
        if 'A' in labels and labels.intersection('BC'):
            chosen.setdefault(raw[i]['question'], i)
    assert len(chosen) == len(rows) and set(chosen.values()) == {r['row'] for r in rows}
    same_set = []
    for r in rows:
        i = r['row']
        src = raw[i]
        candidates = [j for j, x in enumerate(raw) if x['question'] == src['question']
                      and set(x['intent_type']) == {'A'}]
        assert r['alt'] == min(candidates, key=lambda j: digest(['paired-v1', i, j]))
        alt = set(raw[r['alt']]['persona'])
        assert src['intent_type'] == r['roles'] and len(src['persona']) == len(r['roles'])
        labeled = list(zip(src['persona'], r['roles']))
        assert alt.isdisjoint(f for f, label in labeled if label != 'A')
        if alt == {f for f, label in labeled if label == 'A'}:
            same_set.append(read_pair(r['arms']))
    assert len(same_set) == 42
    return dict(distinct_questions=len(chosen), alternate_equals_ignore_set=joint(same_set))


def check_controls(rows, folder):
    """Link follow-up judgments by original row and verify the fixed drafts."""
    def indexed(name):
        records = json.loads((Path(folder) / name).read_bytes())
        result = {r['row']: r for r in records}
        assert len(result) == len(records) and result.keys() == {r['row'] for r in rows}
        return result

    base, extra = indexed('outcomes.json'), indexed('additional.json')
    owners, scores, main = {}, {}, set()
    comparisons = {'double': [], 'full': []}
    for r in rows:
        i = r['row']
        ref, arms = base[i], r['arms']
        assert (ref['alt'], ref['roles']) == (r['alt'], r['roles'])
        hashes = {k: ref['arms'][k]['sha256'] for k in ('writer', 'withheld', 'double', 'full')}
        main.update((hashes['writer'], hashes['withheld']))
        assert r['changed'] == (hashes['writer'] != hashes['withheld'])
        for k, key in hashes.items():
            assert key and owners.setdefault(key, i) == i
            grade = extra[i][k] if k in comparisons else arms[k]
            if k not in comparisons:
                assert all(grade[h] == ref['arms'][k][h] for h in ('orig', 'alt'))
            for h in ('orig', 'alt'):
                assert scores.setdefault((key, h), grade[h]) == grade[h]
        for k in comparisons:
            comparisons[k].append(read_pair({k: extra[i][k], 'withheld': arms['withheld']}, k))
    assert len(main) == 75
    return dict(distinct_main_drafts=len(main), distinct_drafts=len(owners),
                **{k: joint(x) for k, x in comparisons.items()})


def report(folder=None, *, rpeval=None, controls=None):
    if folder is None:
        folder = HERE if (HERE / 'paired_grades.json').exists() else (
            HERE.parents[2] / 'manuscript/revisions/v4.1/source')
    rows = json.loads((Path(folder) / 'paired_grades.json').read_bytes())
    assert len(rows) == 47 and len({r[k] for r in rows for k in ('row', 'alt')}) == 94
    assert digest(sorted((r['row'], r['alt'], r['roles']) for r in rows)) == ROSTER
    for r in rows:
        assert r['changed'] is bool(r['visible'])
        assert r['visible'] == sorted(set(r['visible']))
        assert all(0 <= i < len(r['roles']) for i in r['visible'])
        assert r['changed'] or r['arms']['writer'] == r['arms']['withheld']
    pairs = [read_pair(r['arms']) for r in rows]
    out = dict(n=len(rows), axes={
        'changes': 'rows original, columns alternate. Order gain, tie, loss (on minus off)',
        'gain_exclusive': 'rows gain, columns exclusive. Order yes, no',
        'accepted_gain_exclusive': 'same axes, restricted to original accepts on',
        'on_passes': 'suitable on drafts, original then alternate',
        'agreement': 'retain only questions where both judges agree on the indicated quantities'})
    for j, name in enumerate(JUDGES):
        out[name] = tables([pair[j] for pair in pairs])
    out['agreement'] = dict(
        changes=table((a.changes() for a, b in pairs if a.changes() == b.changes()), ORDER),
        gain_exclusive=table(a.tests() for a, b in pairs if a.tests() == b.tests()),
        accepted_gain_exclusive=table(a.tests() for a, b in pairs
                                      if a.tests() == b.tests() and a.original_on and b.original_on))
    out['all_four_grades_agree'] = tables([a for a, b in pairs if a == b])
    out['both_judges'] = joint(pairs)
    changed = [pair for r, pair in zip(rows, pairs) if r['changed']]
    drive = [pair for r, pair in zip(rows, pairs) if any(r['roles'][i] == 'C' for i in r['visible'])]
    out['exposure'] = {name: dict(n=len(sub), gains=joint(sub)['gains'])
                       for name, sub in [('writer_input_changed', changed), ('visible_drive', drive)]}
    assert out['both_judges'] == dict(n=47, gains=14, losses=0, gains_compatible=10,
                                      on_passes={JUDGES[0]: [39, 36], JUDGES[1]: [34, 30]},
                                      gains_both_drafts_compatible=8, gains_exclusive=2,
                                      gains_alternate_disputed=2, exclusive=6, exclusive_off_passes_both=4)
    assert out[JUDGES[0]]['gain_exclusive']['cells'] == [[3, 13], [6, 25]]
    assert out[JUDGES[1]]['gain_exclusive']['cells'] == [[5, 10], [4, 28]]
    assert out[JUDGES[0]]['changes']['cells'] == [[0, 13, 3], [0, 26, 5], [0, 0, 0]]
    assert out[JUDGES[1]]['changes']['cells'] == [[2, 9, 4], [0, 26, 6], [0, 0, 0]]
    assert out['agreement']['gain_exclusive'] == dict(n=40, cells=[[2, 10], [4, 24]])
    assert out['agreement']['changes'] == dict(n=39, cells=[[0, 8, 2], [0, 25, 4], [0, 0, 0]])
    assert out['all_four_grades_agree']['changes']['n'] == 34
    if rpeval:
        out['roster'] = check_roster(rows, rpeval)
    if controls:
        out['controls_vs_withheld'] = check_controls(rows, controls)
    return out


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Enable assertions for the frozen-data checks.')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--rpeval', type=Path, help='local pinned RPEval ZIP to verify question identity')
    parser.add_argument('--controls', type=Path, help='local paired_advice_v1 directory for follow-up checks')
    print(json.dumps(report(**vars(parser.parse_args())), indent=2))
