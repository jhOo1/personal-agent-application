"""Synthetic, in-memory fixtures only. No private receipts or saved ratings."""

from copy import deepcopy
from itertools import product
import json
from random import Random
import unittest

import blind24
import score24


def fixture():
    sizes = [4, 5, 6, 7, 8, 9] * 4
    cases, deliveries = {}, []
    for q, n in enumerate(sizes):
        slots = [0] + [i % n for i in range(1, 9)]
        deliveries.append([dict(zip(score24.ARMS, [0, *slots[i+1::2]])) for i in (0, 1)])
        for t, p in product(range(n), (0, 1)):
            cases[q, t, p] = dict(question=f'Synthetic {q}', history=[str(p)] * 4,
                                  answer=f'</script><i>{t}</i>')
    return cases, sizes, deliveries


class SyntheticTests(unittest.TestCase):
    def setUp(self):
        self.src = fixture()
        self.key, self.forms = blind24.pack(*self.src)

    def exports(self):
        return [dict(version=f['version'], form=f['form'], position=f['cards'][0]['id'],
                     ratings={c['id']: dict(mark='1', note='') for c in f['cards']})
                for f in self.forms]

    def test_blind(self):
        docs = [blind24.render(f) for f in self.forms]
        blind24.verify(self.key, docs, *self.src)
        for doc, f in zip(docs, self.forms):
            self.assertNotIn('</script><i>', doc)
            self.assertIn("connect-src 'none'", doc)
            self.assertEqual(set(f), {'version', 'form', 'cards'})
            self.assertTrue(all(set(c) == {'id', 'question', 'history', 'answer'} for c in f['cards']))
        for seed in range(20):
            order = blind24.order(self.src[1], Random(seed))
            self.assertEqual(set(order), set(self.src[0]))
            self.assertTrue(all(len({q for q, _, _ in order[i:i+13]}) == 13
                                for i in range(0, 312, 13)))

    def test_unknown(self):
        a, b = self.exports()
        a['ratings'][a['position']]['mark'] = '?'
        out = score24.score(self.key, b, a)
        self.assertEqual(out['agreement']['both_definite'], 311)
        self.assertEqual(out['agreement']['uncertain'], [1, 0])
        self.assertIsNone(out['agreement']['kappa'])
        self.assertEqual(out['common_complete_questions'], 23)
        self.assertEqual(out['graded']['reader_2']['complete_totals']['B'], 24)
        self.assertEqual(out['graded']['lower']['all_question_bounds']['P'], [24, 24])
        self.assertEqual(out['strict']['reader_2']['complete_totals']['P'], 0)
        for ans in (a, b):
            for r in ans['ratings'].values():
                r['mark'] = '?'
        out = score24.score(self.key, a, b)
        self.assertIsNone(out['agreement']['exact'])
        self.assertIsNone(out['graded']['lower']['matched_totals'])
        self.assertEqual(out['graded']['reader_1']['all_question_bounds']['P-S'], [0, 24])

    def test_reject(self):
        a, b = self.exports()
        with self.assertRaises(ValueError):
            score24.score(self.key, a, a)
        for mark in ('', '3', 0, None):
            bad = deepcopy(a)
            bad['ratings'][a['position']]['mark'] = mark
            with self.assertRaises(ValueError):
                score24.score(self.key, bad, b)
        del a['ratings'][a['position']]
        with self.assertRaises(ValueError):
            score24.score(self.key, a, b)
        with self.assertRaises(ValueError):
            json.loads('{"id": 0, "id": 1}', object_pairs_hook=score24.unique_fields)

    def test_agreement_and_choice(self):
        a, b = self.exports()
        for raw, key in zip([a, b], self.key['forms']):
            for token, (_, t, p) in key['map'].items():
                raw['ratings'][token]['mark'] = '2' if t == p + 1 else '0'
        result = score24.score(self.key, a, b)
        self.assertEqual(result['agreement']['kappa'], 1)
        self.assertEqual(result['agreement']['linear_kappa'], 1)
        panel = result['graded']['lower']['complete_totals']
        self.assertEqual([panel[k] for k in ('B', 'S', 'P', 'P-S', 'P>S')], [0, 24, 48, 24, 24])
        self.assertEqual(panel['full A-S'], 24)

    def test_bounds(self):
        rng = Random(47024)
        for _ in range(30):
            scores = [[rng.choice((0, .5, 1, None)) for _ in range(2)] for _ in range(3)]
            pair = [dict(empty=0, compiled=1+i, records=1, prior=None, full=2) for i in (0, 1)]
            choices = [[0, .5, 1] if x is None else [x] for row in scores for x in row]
            oracle = [score24.point(list(zip(v[::2], v[1::2])), pair) for v in product(*choices)]
            for k, bounds in score24.bounds(scores, pair).items():
                vals = [z[k] for z in oracle]
                self.assertEqual(bounds, (min(vals), max(vals)))


if __name__ == '__main__':
    unittest.main()
