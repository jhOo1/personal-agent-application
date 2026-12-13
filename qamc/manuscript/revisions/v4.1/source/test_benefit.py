"""Run python -B -m unittest -v test_benefit here. All inputs are synthetic."""

from copy import deepcopy
from itertools import product
import unittest

import benefit


def grades(left, right):
    return [[left, right], [left, right]]


def row(*texts, **arms):
    slots = {k: [None, None] for k in benefit.ARMS}
    slots.update(empty=[0])
    slots.update(arms)
    return dict(scores=list(texts), slots=slots)


def panel(*items):
    return list(items) + [row(grades(0, 0)) for _ in range(24 - len(items))]


class Benefit(unittest.TestCase):
    def test_all_complete_matrices(self):
        # Enumerate the fixed beneficiary first, independently of the split
        # into improvement, harm and disagreement used by the implementation.
        matrices = [[g[:2], g[2:]] for g in product(range(3), repeat=4)]
        for base, text in product(matrices, repeat=2):
            events = set(benefit._events(base, text))
            gains = [i for i in range(2) if all(y[i] > x[i] for x, y in zip(base, text))]
            safe = any(all(y[1-i] >= x[1-i] for x, y in zip(base, text)) for i in gains)
            harmful = any(all(y[1-i] < x[1-i] for x, y in zip(base, text)) for i in gains)
            self.assertEqual('gain' in events, bool(gains))
            self.assertEqual('benefit' in events, safe)
            self.assertEqual('harm' in events, harmful)
            self.assertEqual('dispute' in events, bool(gains) and not safe and not harmful)
            self.assertEqual('both' in events, len(gains) == 2)
            self.assertEqual('no_zero' in events, safe and all(all(v) for v in text))
            self.assertEqual('full' in events, safe and all(min(v) == 2 for v in text))

    def test_same_person_same_draft(self):
        # Two graders helping different recipients is insufficient. Combining
        # the favorable cells of two different answers is also insufficient.
        crossed = row(grades(0, 0), [[1, 0], [0, 1]], compiled=[1, None])
        split = row(grades(0, 0), [[1, 0], [0, 0]], [[0, 0], [1, 0]], compiled=[1, 2])
        same = row(grades(0, 0), grades(0, 1), compiled=[1, None])
        result = benefit.summarize(panel(crossed, split, same))['arms']['compiled']
        self.assertEqual(result['indices']['gain'], [2])
        self.assertEqual(result['indices']['benefit'], [2])
        self.assertEqual(result['questions']['no_zero'], 0)

    def test_reuse_and_counting(self):
        # Same ID once, same scores on different IDs twice, local IDs per question.
        a = row(grades(0, 0), grades(2, 2), compiled=[1, 1], full=[0, 1])
        b = row(grades(0, 0), grades(2, 2), grades(2, 2), compiled=[1, 2])
        c = row(grades(0, 1), grades(2, 0), [[2, 0], [2, 1]], compiled=[1, 2])
        data = panel(a, b, c)
        copy = deepcopy(data)
        out = benefit.summarize(data)
        self.assertEqual(data, copy)
        arm = out['arms']['compiled']
        self.assertEqual(arm['drafts'], dict(gain=5, benefit=3, both=3, no_zero=3,
                                             full=3, harm=1, dispute=1))
        self.assertEqual(arm['questions']['full'], 2)
        self.assertEqual(arm['indices']['harm'], [2])
        self.assertEqual(arm['indices']['dispute'], [2])
        self.assertEqual(out['arms']['full']['coverage']['empty_alias_slots'], 1)
        self.assertEqual(out['arms']['full']['drafts']['benefit'], 1)
        self.assertEqual(out['arms']['full']['coverage']['distinct_nonbaseline'], 1)

    def test_fixed_order_and_missing(self):
        a, b = grades(2, 0), grades(0, 2)
        cases = panel(
            row(grades(0, 0), a, b, compiled=[1, 2], full=[2, 1]),
            row(grades(2, 2), a, b, compiled=[1, 2]),  # tied by shared Empty
            row(grades(0, 0), a, b, empty=[None], compiled=[1, 2]),
            row([[0, None], [0, 0]], a, b, compiled=[1, 2]),
            row(grades(0, 0), a, [[0, 2], [None, 2]], compiled=[1, 2]),
            row(grades(0, 0), a, b, compiled=[1, None]),
            row(grades(0, 0), a, [[0, 2], [2, 0]], compiled=[1, 2]),
            row(empty=[None]))
        out = benefit.summarize(cases)
        self.assertEqual(out['missing_empty'], 2)
        self.assertEqual(out['missing_grades'], [1, 1])
        hits = out['arms']['compiled']['indices']
        self.assertEqual(hits['beat_shared'], [0])
        self.assertEqual(hits['beat_swap'], [0, 1, 2, 3])
        self.assertEqual(hits['benefit'], [0, 4, 5, 6])
        self.assertEqual(out['arms']['full']['questions']['beat_swap'], 0)
        self.assertEqual(out['arms']['full']['questions']['beat_shared'], 0)

    def test_paired_question_counts(self):
        def trial(left, right):
            return row(grades(0, 0), grades(1, 0), compiled=[int(left)] * 2,
                       repeat=[int(right)] * 2)
        data = panel(trial(True, True), trial(False, True), *[trial(True, False)] * 7)
        result = benefit.summarize(data)['compiled_vs_repeat']
        self.assertEqual(result['table'], [[1, 7], [1, 15]])
        self.assertEqual(result['p'], 18 / 256)
        self.assertEqual([result[k] for k in ('wins', 'ties', 'losses', 'delta')], [7, 16, 1, 6])
        self.assertEqual(result, benefit.summarize(data)['compiled_vs_repeat'])
        tied = benefit.summarize(panel())['compiled_vs_repeat']
        self.assertEqual((tied['p'], tied['ci95']), (1.0, [0, 0]))
        self.assertEqual(benefit._paired(range(24), [])['ci95'], [24, 24])

    def test_legacy_prefix(self):
        sides = [dict(delivery={k: i for k in benefit.ARMS[:-1]} | {'empty': 1})
                 for i in (0, 1)]
        old = dict(scores=[grades(1, 0), grades(0, 0)], profiles=sides)
        draws = dict(scores=[grades(2, 2), grades(1, 1), grades(0, 0)])
        for prefix, expected in [((2,), [None, None]), ((2, 0), [2, None]),
                                  ((2, 0, 0), [2, 2]), ((2, None, 2), [None, 1])]:
            item = benefit._original_row(old, draws, prefix)
            self.assertEqual(item['slots']['repeat'], expected)
            self.assertEqual(item['slots']['empty'], [1])
            self.assertEqual(len(item['scores']), 2 + int(0 in prefix))
        self.assertEqual(len(old['scores']), 2)

    def test_invalid_inputs(self):
        cases = [[], panel()[:-1], panel({}), panel(row(grades(0, 0), empty=[])),
                 panel(row(grades(0, 0), compiled=[0])),
                 panel(row([[0, 1], [0]])), panel(row(grades(0, True))),
                 panel(row(grades(0, 3))), panel(row(grades(0, 1.0)))]
        cases += [panel(row(grades(0, 1), prior=[0, t])) for t in (-1, 1, False, '0')]
        for question_set in cases:
            with self.assertRaises(ValueError):
                benefit.summarize(question_set)


if __name__ == '__main__':
    unittest.main()
