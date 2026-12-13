"""Synthetic tests. No queue, raw data, clients or external dependencies."""
import json
import os
import unittest
from unittest.mock import Mock

import settle_bench_rounds as audit


def cell(ok):
    return dict(AAR=2 if ok else 0, applicable=2, MR=0 if ok else 1, inapplicable=3,
                nonbold=int(ok), nonbold_slots=1, complete=5 if ok else 2, joint=int(ok))


def block(absent=None):
    draws = [dict(scores={m: cell(ok) for m in audit.METHODS}) for ok in (True, False)]
    if absent:
        draws[1]['scores'][absent] = None
    return draws


class Metrics(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.release = audit.release()
        cls.gold = [(2, 3, 1)] * 2

    def test_open_rounds_never_get_a_mean(self):
        for partial in ({}, {1: block()}, {1: block(), 3: block()}):
            result = audit.summarize(partial, self.gold, self.release)
            self.assertNotIn('three_rounds', result)
            self.assertEqual(set(result['rounds']), set(partial))
        with self.assertRaises(audit.FailedCheck):
            audit.summarize({1: block()[:1]}, self.gold, self.release)

    def test_matched_points_and_own_observation_bounds(self):
        row = audit.round_summary(block('DES2GEN'), self.gold, self.release)
        self.assertEqual(row['paired'], 1)
        self.assertEqual(row['methods']['QAMC']['valid'], 2)
        self.assertEqual(row['methods']['QAMC']['metrics']['Joint'], 100)
        self.assertEqual(row['bounds']['QAMC']['Joint'], [50, 50])
        self.assertEqual(row['bounds']['DES2GEN'], {
            'Joint': [50, 100], 'Completeness': [3, 5], 'Gap': [0, 100],
            'AAR': [50, 100], 'MR': [0, 50], 'Non-bold': [50, 100]})

    def test_different_pair_counts_use_equal_round_weights(self):
        data = {1: block(), 2: block('DES2GEN'), 3: block('QAMC')}
        total = audit.summarize(data, self.gold, self.release)['three_rounds']
        self.assertEqual((total['paired'], total['assigned']), (4, 6))
        self.assertAlmostEqual(total['coverage']['paired_pct'], 100 * 4 / 6)
        self.assertEqual(total['coverage']['methods']['QAMC']['valid'], 5)
        self.assertAlmostEqual(total['means']['QAMC']['Joint'], 250/3)
        self.assertNotEqual(total['means']['QAMC']['Joint'], 75)
        self.assertEqual(total['bounds']['QAMC']['Joint'], [50, 66.66666667])

    def test_wrong_fixed_denominator_rejected(self):
        with self.assertRaises(audit.FailedCheck):
            audit.round_summary(block(), [(3, 2, 1)] * 2, self.release)


class Evidence(unittest.TestCase):
    slots = [(f'draw-2-attempt-{n}', 'Selector', True) for n in range(3)]

    def test_parser_failures_need_all_three_successful_selector_returns(self):
        err = ValueError('INVALID_SELECTOR')
        job = (0, 'QAMC', 1)
        audit.exhausted(job, self.slots, err, 'ValueError')
        malformed = json.JSONDecodeError('bad selection', '', 0)
        audit.exhausted((0, 'DES2GEN', 1), self.slots, malformed, 'JSONDecodeError')
        for calls in (self.slots[:2], self.slots + self.slots[:1], self.slots[:1] * 3,
                      self.slots[:2] + [('draw-2-attempt-2', 'Selector', False)],
                      self.slots[:2] + [('draw-2-attempt-2', 'Actor', True)]):
            with self.assertRaises(audit.FailedCheck):
                audit.exhausted(job, calls, err, 'ValueError')
        for method, error, reason in (('QAMC', err, 'JSONDecodeError'),
                                      ('QAMC', ValueError('other'), 'ValueError'),
                                      ('SELECTIVITY', malformed, 'JSONDecodeError')):
            with self.assertRaises(audit.FailedCheck):
                audit.exhausted((0, method, 1), self.slots, error, reason)

    def test_wrong_raw_wire_rejected(self):
        reader = object.__new__(audit.Replay)
        reader.key, reader.retry, reader.reads = 'x', 0, 0
        reader.expected = ('x', 'draw-2-attempt-0', 'Selector', 'fixed')
        reader.directory = Mock()
        path = Mock()
        reader.directory.__truediv__ = Mock(return_value=path)
        path.read_bytes.return_value = json.dumps(
            dict(key='x', slot='draw-2-attempt-0', stage='Selector', original_wire='changed')).encode()
        with self.assertRaises(audit.FailedCheck):
            (reader / 'x-0.json').read_bytes()
        self.assertEqual(reader.reads, 0)

    def test_no_writes_connections_or_lock_reads(self):
        for event, args in [('open', ('test', 'wb', os.O_WRONLY)),
                            ('open', ('queue.lock', 'r', os.O_RDONLY)),
                            ('socket.connect', ()), ('os.rename', ()), ('subprocess.Popen', ())]:
            with self.assertRaises(PermissionError):
                audit.guard(event, args)


if __name__ == '__main__':
    unittest.main()
