"""Regression tests for the repeated-connection-failure leak across stages."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, main

from guarded_transport import GuardedSampler
from qamc.common import sha


class DeadConnection:
    def __init__(self):
        self.started = []

    def open(self, request, *, timeout):
        self.started.append(timeout)
        raise TimeoutError


class Clock:
    now = 0

    def time(self):
        return self.now

    def sleep(self, seconds):
        self.now += seconds


def fixture(stage):
    protocol = dict(model="mock", concurrency=1, spacing_seconds=3.2,
                    stages={stage:{"temperature":0,"max_tokens":10}})
    wire = dict(model="mock",temperature=0,max_tokens=10,stream=True,
                stream_options={"include_usage":True},messages=[dict(role="user",content="test")])
    unit = dict(stage=stage,root_id=stage,method="fixture",replicate=0,protocol_sha256=sha(protocol))
    return dict(protocol=protocol,units=[dict(unit=unit,request=wire)]),unit,wire


class GuardTest(TestCase):
    def test_idle_timeout_and_cross_stage_stop(self):
        config = dict(base_url="https://invalid.example",app="",quota_id="",user_id="",access_key="",api_key="")
        opener, clock = DeadConnection(), Clock()
        with TemporaryDirectory() as directory:
            root = Path(directory)
            for i in range(3):
                stage = f"stage{i}"
                manifest, unit, wire = fixture(stage)
                sampler = GuardedSampler(root/stage,manifest,config=config,opener=opener,
                                         clock=clock.time,sleep=clock.sleep)
                try:
                    with self.assertRaises(RuntimeError):
                        sampler.perform(unit,wire)
                    with self.assertRaises(RuntimeError):
                        sampler.perform(unit,wire)
                    self.assertEqual(sampler.control.stopped(),"cross_stage_transport_failure" if i>0 else None)
                finally:
                    sampler.close()
            self.assertEqual(opener.started,[90,90])
            self.assertEqual(clock.now,60)


if __name__ == "__main__":
    main()
