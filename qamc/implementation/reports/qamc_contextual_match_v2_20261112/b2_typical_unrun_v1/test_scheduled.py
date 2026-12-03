from unittest import TestCase, mock
from tempfile import TemporaryDirectory
from pathlib import Path

import scheduled
import trial
from proposals.qamc_protocol_alignment.transport import SamplingTransportError


class SchedulerTests(TestCase):
    def test_cooldown_discriminates_confirmed_length_from_errors(self):
        controller = object.__new__(scheduled.ServicePacing)
        for reason in ("finish_length", "stream_missing_done", "http_429"):
            with mock.patch.object(trial.DispatchControl, "cooldown") as cooldown:
                try:
                    raise SamplingTransportError(reason)
                except SamplingTransportError:
                    controller.cooldown()
                self.assertEqual(cooldown.call_count, int(reason != "finish_length"))

    def test_records_only_numeric_allowlisted_headers(self):
        with TemporaryDirectory() as root:
            path = Path(root) / "limited.json"
            opener = mock.Mock()
            response = opener.open.return_value
            response.headers = {"x-ratelimit-limit-requests": "20", "x-ratelimit-limit-tokens": "n/a",
                                "unrelated": "ignored"}
            self.assertIs(scheduled.LimitObserver(opener, path).open("request"), response)
            self.assertEqual(trial.read(path), {"x-ratelimit-limit-requests": 20})
