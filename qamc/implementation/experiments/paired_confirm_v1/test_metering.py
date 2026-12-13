"""Synthetic receipt, scope and accounting checks. No service or private inputs."""
from hashlib import sha256
import json
import unittest
from unittest.mock import patch

import metering as m


def response():
    return dict(answer='ok', usage=dict(prompt_tokens=5, completion_tokens=4, total_tokens=9,
                prompt_tokens_details={'cached_tokens': 3},
                completion_tokens_details={'reasoning_tokens': 2}))


def fixture(n=24):
    data, plan, readers, upstream, writers, events = {}, {}, {}, {}, {}, []

    def record(key, stage):
        data[key] = (stage, m.charge([response()]), 'ok')
        events.append(dict(stage=m.PHASES[stage], ok=True, retry=0, tokens=9))
        return key

    for q in range(n):
        plan[q] = record((q, 'plan'), 'Plan')
        writers[q, 'empty', 0] = record((q, 'base'), 'Writer')
        for side in (0, 1):
            i = 2*q + side
            readers[i] = record((i, 'reader'), 'IPE')
            upstream[i] = [readers[i], record((i, 'route'), 'ExtensionRoute'), plan[q]]
            a = record((i, 'repeat'), 'Writer')
            b = record((i, 'full'), 'Writer')
            for arm in ('repeat', 'prior'):
                writers[q, arm, side] = a
            for arm in ('full', 'compiled', 'records'):
                writers[q, arm, side] = b
    return data, plan, readers, upstream, writers, events


class MeterTests(unittest.TestCase):
    def test_shared_plan_and_side_aliases(self):
        report = m.report(*fixture())
        self.assertEqual(report['physical']['calls'], 240)
        self.assertEqual(report['full_repeat_union']['calls'], 144)
        self.assertEqual(report['baseline']['calls'], 48)
        for arm, calls in zip(m.ARMS, (96, 96, 144, 192, 192)):
            usage = report['with_empty'][arm]
            self.assertEqual(usage['calls'], calls)
            self.assertEqual(usage['total_tokens'], 9*calls)
            self.assertEqual(usage['stages']['Plan'], 24)
            self.assertEqual(report['without_empty'][arm]['calls'], calls-24)

    def test_one_failed_read_omits_three_slots_but_keeps_reader_charge(self):
        data, plan, readers, upstream, writers, events = fixture(1)
        # Reader reply is present but fails the decision parser. No downstream route.
        keys = upstream[1]
        del data[keys[1]]
        events.remove(dict(stage='admission', ok=True, retry=0, tokens=9))
        upstream[1] = [readers[1]]
        for arm in ('compiled', 'records', 'prior'):
            writers[0, arm, 1] = None
        report = m.report(data, plan, readers, upstream, writers, events)
        self.assertEqual(report['unavailable_writer_slots'], {'prior': 1, 'compiled': 1, 'records': 1})
        self.assertEqual(report['physical']['stages']['IPE'], 2)
        for arm in ('compiled', 'records', 'prior'):
            self.assertEqual(report['with_empty'][arm]['stages']['IPE'], 2)
            self.assertEqual(report['with_empty'][arm]['stages']['Writer'], 2)

    def test_equal_input_in_three_cache_scopes_stays_independent(self):
        class FakeEV:
            WRITER = 'model'

            @staticmethod
            def digest(x):
                return sha256(json.dumps(x, sort_keys=True).encode()).hexdigest()

        ledger = m.Ledger(m.HERE, FakeEV)
        ledger.stage = 'Writer'
        with patch.object(m, 'read', return_value=response()) as source, \
                patch.object(m.Path, 'exists', return_value=False):
            for scope in ('base', '0', '1', '1'):
                ledger.wire({'temperature': 0.7}, (0, scope, 'equal'))
            self.assertEqual(source.call_count, 3)
        self.assertEqual(len(set(ledger.trace)), 3)
        self.assertEqual(ledger.trace[-1], ledger.trace[-2])

    def test_unfinished_slot_cannot_be_counted(self):
        with self.assertRaises(m.Incomplete):
            m.read(m.HERE / 'nonexistent-synthetic-receipt.json')
        items = fixture(1)
        items[4][0, 'repeat', 1] = items[4][0, 'repeat', 0]
        with self.assertRaises(AssertionError):
            m.report(*items)

    def test_retries_and_token_subtotals(self):
        failure = {'error': 'service failure'}
        observed = m.charge([failure, response()])
        self.assertEqual((observed['calls'], observed['attempts'], observed['errors']), (1, 2, 1))
        self.assertEqual(observed['total_tokens'], 9)
        self.assertEqual(observed['cached_tokens'], 3)
        self.assertEqual(observed['reasoning_tokens'], 2)
        exhausted = m.charge([failure, failure])
        self.assertEqual((exhausted['calls'], exhausted['errors'], exhausted['exhausted']), (0, 2, 1))
        with self.assertRaises(AssertionError):
            m.charge([response(), response()])

    def test_http_retry_is_phase_only(self):
        data, *_, events = fixture(1)
        events[0]['retry'] = 1
        events.append(dict(stage='plan', ok=False, retry=0))
        phases = m.reconcile(data, events)
        self.assertEqual(phases['plan']['internal_retries'], 1)
        self.assertEqual(phases['plan']['http_attempts'], 2)
        self.assertEqual(phases['plan']['attempts'], 1)
        events[0]['tokens'] += 1
        with self.assertRaises(AssertionError):
            m.reconcile(data, events)


if __name__ == '__main__':
    unittest.main()
