"""Offline tests for redaction, shared backoff, advertised rate limits and throughput."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock,patch
from time import monotonic

root=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(root/'experiments/profile_switch_v1'),str(root/'src')]
from pace import MeasuredClient,summary


class TestPace(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.client=MeasuredClient(d.name,api_key='demo_one',second_api_key='two',third_api_key='three')
        self.client._local.index=0
        self.body=b'{"model":"glm-5.3-flash","messages":["sensitive-text"]}'

    def data(self):
        log=self.client.file.read_text()
        self.assertNotIn('demo_one',log)
        self.assertNotIn('sensitive-text',log)
        self.assertNotIn('private-output',log)
        return [json.loads(r) for r in log.splitlines()]

    @patch('qamc.ustc.HTTPSConnection')
    def test_rate(self,cls):
        res=cls.return_value.getresponse.return_value
        res.status=429
        res.getheader.side_effect=lambda name: '17' if name.lower()=='retry-after' else None
        res.read.return_value=b'{}'
        _,delay=self.client._send('/test',self.body,{},0)
        self.assertEqual(delay,17)
        self.assertTrue(all(s.paused_until>monotonic()+15 for s in self.client._keys))
        self.assertEqual(self.client.max_level,21)
        self.client._pause(18)
        self.assertEqual(self.client.max_level,21)
        self.assertTrue(all(s.paused_until>monotonic()+17 for s in self.client._keys))
        self.assertEqual(summary(self.data())['limited'],1)

    @patch('qamc.ustc.HTTPSConnection')
    def test_limits(self,cls):
        res=cls.return_value.getresponse.return_value
        res.status=200
        res.getheader.side_effect=lambda k: {'x-ratelimit-limit-requests':'27',
               'x-ratelimit-limit-concurrency':'12'}.get(k)
        res.read.return_value=b'{"choices":[{"message":{"content":"private-output"},"finish_reason":"stop"}]}'
        self.client._send('/test',self.body,{},0)
        self.assertEqual(self.client.max_workers,12)
        self.assertTrue(all(s.starts.maxlen==9 for s in self.client._keys))
        self.assertEqual(summary(self.data())['valid'],1)

    @patch('qamc.ustc.HTTPSConnection')
    def test_unavailable(self,cls):
        res=cls.return_value.getresponse.return_value
        res.status=404
        res.getheader.return_value=None
        res.read.return_value=b'{"error":"no healthy deployment private-output"}'
        with self.assertRaisesRegex(RuntimeError,'route unavailable'):
            self.client._send('/test',self.body,{},0)
        self.assertTrue(self.client.aborted)
        self.assertEqual(self.data()[0]['category'],'capacity')
        with self.assertRaises(RuntimeError):
            self.client._wait_turn()

    def test_rolling(self):
        events=[dict(start=t,elapsed=1,overlap=1,ok=True,status=200,timeout=False,slot=2,model='m')
                for t in (1,2,60,61,122)]
        self.assertEqual(summary(events)['peak_60_success'],3)
