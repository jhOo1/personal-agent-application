"""Offline contract checks for the USTC client and its burst verifier."""

import json
import sys
import threading
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts")]

from qamc.ustc import USTCClient, USTCError, _limit_delay, final_text
from ustc import benchmark, burst


def reply(content="OK", finish="stop"):
    return {"choices": [{"message": {"content": content, "reasoning_content": "hidden"},
                         "finish_reason": finish}], "usage": {"total_tokens": 7}}


def response(status, data, retry_after=None):
    res = Mock(status=status)
    res.read.return_value = json.dumps(data, ensure_ascii=False).encode()
    res.getheader.return_value = retry_after
    return res


class USTCTests(unittest.TestCase):
    def setUp(self):
        self.client = USTCClient(api_key="test-only")

    def test_missing_key(self):
        with self.assertRaises(USTCError):
            USTCClient(api_key="")

    @patch("qamc.ustc.HTTPSConnection")
    def test_model_list(self, connect):
        conn = connect.return_value
        response = conn.getresponse.return_value
        response.status = 200
        response.read.return_value = b'{"data":[{"id":"glm-5.3-flash"}]}'
        self.assertEqual(self.client.models(), ["glm-5.3-flash"])
        self.assertEqual(conn.request.call_args.args[:3], ("GET", "/v1/models", None))
        response.read.return_value = b'{}'
        with self.assertRaises(USTCError):
            self.client.models()

    def test_multiturn_and_model_selection(self):
        messages = [{"role": "user", "content": "hello"}, {"role": "assistant", "content": "hi"},
                    {"role": "user", "content": "repeat"}]
        with patch.object(self.client, "_request", return_value=reply()) as request:
            result = self.client.complete(messages, model="qwen3.8-flash-next", max_tokens=256)
            self.assertEqual(result["usage"]["total_tokens"], 7)
            request.assert_called_once_with("/v1/chat/completions", {
                "messages": messages, "model": "qwen3.8-flash-next", "stream": False,
                "max_tokens": 256,
            })

    @patch("qamc.ustc.HTTPSConnection")
    def test_chat_contract(self, connect):
        conn = connect.return_value
        response = conn.getresponse.return_value
        response.status = 200
        response.read.return_value = json.dumps(reply()).encode()
        self.assertEqual(self.client.chat("你好", system="short", temperature=0), "OK")
        self.assertEqual(connect.call_args.args[0], "api.llm.ustc.edu.cn")
        method, path, body, headers = conn.request.call_args.args
        self.assertEqual((method, path), ("POST", "/v1/chat/completions"))
        self.assertEqual(headers["Authorization"], "Bearer test-only")
        self.assertEqual(json.loads(body), {
            "messages": [{"role": "system", "content": "short"}, {"role": "user", "content": "你好"}],
            "model": "deepseek-flash", "stream": False, "max_tokens": 1024, "temperature": 0,
        })
        conn.close.assert_called_once()

    @patch("qamc.ustc.HTTPSConnection")
    def test_no_redirect_or_automatic_replay(self, connect):
        conn = connect.return_value
        for status in (302, 401, 402, 403, 503):
            conn.reset_mock()
            conn.getresponse.return_value = response(status, {"error": "denied"})
            with self.assertRaises(USTCError) as error:
                self.client.chat("private")
            self.assertEqual(str(error.exception), f"HTTP {status}")
            conn.request.assert_called_once()
            conn.close.assert_called_once()

    def test_budget_windows(self):
        for text, hours in (("超出预算 ¥30/3h", 3), ("12 hours budget exceeded", 12),
                            ("额度已满 100元/24小时", 24), ("预算不足 ￥70", 12)):
            with self.subTest(text=text):
                self.assertEqual(_limit_delay(response(429, {"error": text}), 0), hours * 3600)
        self.assertEqual(_limit_delay(response(403, "24h budget exceeded"), 0), 86400)
        self.assertEqual(_limit_delay(response(429, {"max_budget": 70.0}), 0), 43200)
        self.assertEqual(_limit_delay(response(429, "限额 100元"), 0), 86400)
        self.assertEqual(_limit_delay(response(429, "budget exceeded"), 0), 10800)
        self.assertEqual(_limit_delay(response(429, "RPM exceeded"), 0), 61)
        self.assertEqual(_limit_delay(response(429, "RPM exceeded"), 1), 122)

    @patch("qamc.ustc.time.time", return_value=1000)
    def test_retry_after_priority(self, clock):
        for value in ("90", "Thu, 01 Jan 1970 00:18:10 GMT"):
            self.assertEqual(_limit_delay(response(429, "24h budget exceeded", value), 0), 90)
        data = {"error": {"retry_after_seconds": 120, "message": "12h budget exceeded"}}
        self.assertEqual(_limit_delay(response(429, data, "invalid"), 0), 120)

    @patch("qamc.ustc.HTTPSConnection")
    def test_wait_then_resume(self, connect):
        conn = connect.return_value
        conn.getresponse.side_effect = [
            response(429, "12h budget exceeded"),
            response(429, "RPM exceeded", "70"),
            response(200, reply()),
        ]
        with patch("qamc.ustc.time.monotonic", side_effect=[0, 1, 1, 43201, 43202, 43202, 43272]), \
                patch.object(self.client._turn, "wait") as sleep, self.assertLogs("qamc.ustc") as log:
            self.assertEqual(self.client.chat("private"), "OK")
        self.assertEqual([call.args[0] for call in sleep.call_args_list], [43200, 70])
        self.assertEqual(conn.request.call_args_list, [conn.request.call_args] * 3)
        self.assertEqual(conn.close.call_count, 3)
        self.assertNotIn("private", str(log.output))
        self.assertNotIn("test-only", str(log.output))

    @patch("qamc.ustc.HTTPSConnection")
    def test_benchmark_can_disable_wait(self, connect):
        conn = connect.return_value
        conn.getresponse.return_value = response(429, "3h budget exceeded")
        client = USTCClient(api_key="test-only", wait_on_limit=False)
        with self.assertRaisesRegex(USTCError, "HTTP 429"):
            client.chat("test")
        conn.request.assert_called_once()

    @patch("qamc.ustc.time.monotonic", side_effect=[5, 101, 102])
    def test_cooldown_is_local_to_shared_client(self, clock):
        self.client._keys[0].paused_until = 101
        with patch.object(self.client._turn, "wait") as sleep:
            self.client._wait_turn()
        USTCClient(api_key="another-test-only")._wait_turn()
        sleep.assert_called_once_with(96)

    def test_incomplete_answers(self):
        for data in (reply(""), reply(None), reply("partial", "length"), {"choices": []}):
            with self.assertRaises(USTCError):
                final_text(data)

    @patch("qamc.ustc.time.monotonic", side_effect=[0, 1, 30.5, 60, 61])
    def test_rolling_limit(self, clock):
        client = USTCClient(api_key="test-only", rpm=2)
        with patch.object(client._turn, "wait") as sleep:
            for _ in range(3):
                client._wait_turn()
        self.assertEqual([c.args[0] for c in sleep.call_args_list],[29.5,1])

    def test_key_selection(self):
        for second, third, expected in [("", "", 15), ("first", "first", 15),
                                         ("", "third", 30), ("second", "second", 30),
                                         ("second", "third", 45)]:
            with patch("qamc.ustc._user_key", side_effect=["first", second, third, ""]):
                self.assertEqual(USTCClient().max_workers, expected)
        with patch("qamc.ustc._user_key", side_effect=AssertionError):
            self.assertEqual(USTCClient(api_key="explicit").max_workers, 15)
            self.assertEqual(USTCClient(api_key="a", second_api_key="b").max_workers, 30)

    @patch("qamc.ustc._user_key", side_effect=["first", "second", "", ""])
    def test_parallel_order_and_capacity(self, keys):
        client = USTCClient(concurrency=1)
        barrier = threading.Barrier(2, timeout=6)
        active = set()
        lock = threading.Lock()

        def send(path, body, headers, attempt):
            key = headers["Authorization"]
            with lock:
                self.assertNotIn(key, active)
                active.add(key)
            barrier.wait()
            with lock:
                active.remove(key)
            return reply(json.loads(body)["messages"][-1]["content"]), None

        prompts = [str(i) for i in range(8)]
        with patch.object(client, "_send", side_effect=send):
            self.assertEqual(client.chat_many(prompts), prompts)
        self.assertEqual(client.request_counts, (4, 4))

    @patch("qamc.ustc._user_key", side_effect=["first", "second", "", ""])
    def test_one_paused_and_other_at_rpm(self, keys):
        client = USTCClient(rpm=1)
        client._keys[0].paused_until = 500
        with patch("qamc.ustc.time.monotonic", side_effect=[1, 2, 62]), \
                patch.object(client._turn, "wait") as wait, \
                patch.object(client, "_send", return_value=(reply(), None)):
            client.chat("one")
            client.chat("two")
        wait.assert_called_once_with(60)
        self.assertEqual(client.request_counts, (0, 2))

    def test_pooled_pacing(self):
        for bad in (dict(concurrency=16),dict(rpm=21)):
            with self.assertRaises(ValueError):
                USTCClient(api_key="test",**bad)
        c=USTCClient(api_key="one",second_api_key="two",third_api_key="three")
        t=[0.]
        def advance(seconds):
            t[0]+=seconds+1e-7
        with patch("qamc.ustc.time.monotonic",side_effect=lambda:t[0]), patch.object(c._turn,"wait",side_effect=advance):
            events=[]
            for _ in range(90):
                state=c._wait_turn()
                events.append((t[0],c.last_key_index))
                state.active-=1
        self.assertEqual(c.request_counts,(30,30,30))
        for i,(at,slot) in enumerate(events):
            if i:self.assertGreaterEqual(at-events[i-1][0],61/60-1e-6)
            recent=[a for a,j in events[:i+1] if j==slot and a>at-61]
            self.assertLessEqual(len(recent),20)
            if len(recent)>1:self.assertGreaterEqual(at-recent[-2],61/20-1e-6)

    def test_fourth_key_selection(self):
        names = ["USTC_API_KEY", "USTC_API_KEY_2", "USTC_API_KEY_3", "USTC_API_KEY_4"]
        for fourth, expected in [("four", 60), ("two", 45), ("", 45)]:
            with patch("qamc.ustc._user_key", side_effect=["one", "two", "three", fourth]) as lookup:
                self.assertEqual(USTCClient().max_workers, expected)
                self.assertEqual([call.args[0] for call in lookup.call_args_list], names)
        with patch("qamc.ustc._user_key", side_effect=AssertionError):
            self.assertEqual(USTCClient(api_key="a", fourth_api_key="d").max_workers, 30)
            self.assertEqual(USTCClient(api_key="a", fourth_api_key="a").max_workers, 15)

    def test_fifth_slot_opt_in_and_limit(self):
        names = ["USTC_API_KEY"] + [f"USTC_API_KEY_{i}" for i in range(2, 6)]
        with patch("qamc.ustc._user_key", side_effect=list("abcde")) as lookup:
            client = USTCClient(fifth_api_key=None, concurrency=12, rpm=20)
        self.assertEqual([call.args[0] for call in lookup.call_args_list], names)
        self.assertEqual(client.max_workers, 60)
        t = [0.]
        def advance(seconds):
            t[0] += seconds + 1e-7
        with patch("qamc.ustc.time.monotonic", side_effect=lambda: t[0]), \
                patch.object(client._turn, "wait", side_effect=advance):
            active = [client._wait_turn() for _ in range(60)]
        self.assertEqual(client.request_counts, (12,)*5)
        self.assertTrue(all(s.active == 12 for s in active))
        self.assertGreaterEqual(t[0], 59*61/100-1e-6)
        self.assertEqual(USTCClient(api_key="a", fifth_api_key="a").max_workers, 15)

    def test_four_key_pacing(self):
        client = USTCClient(api_key="a", second_api_key="b", third_api_key="c", fourth_api_key="d")
        self.assertEqual(client.max_workers, 60)
        times = [[] for _ in client.request_counts]
        clock = [0.]
        def advance(seconds):
            clock[0] += seconds + 1e-7
        with patch("qamc.ustc.time.monotonic", side_effect=lambda:clock[0]), \
                patch.object(client._turn, "wait", side_effect=advance):
            for _ in range(160):
                state = client._wait_turn()
                times[client.last_key_index].append(clock[0])
                state.active -= 1
        self.assertEqual(client.request_counts, (40, 40, 40, 40))
        for starts in times:
            for i, t in enumerate(starts[20:]):
                self.assertGreaterEqual(t - starts[i], 61 - 1e-6)
        self.assertGreaterEqual(times[1][0]-times[0][0], 61/80 - 1e-6)

    def test_three_key_burst(self):
        client = USTCClient(api_key="a", second_api_key="b", third_api_key="c")

        def echo(path, body, headers, attempt):
            content = json.loads(body)["messages"][0]["content"]
            return reply(content.split()[3]), None

        with patch.object(client, "_send", side_effect=echo), patch("qamc.ustc.time.monotonic",side_effect=iter(range(0,40000,4))):
            row = burst(client, "stub", 45)
        self.assertEqual(row["requests_per_key"], [15, 15, 15])
        self.assertEqual(row["correct_per_key"], [15, 15, 15])

    def test_two_available_keys_keep_working(self):
        client = USTCClient(api_key="a", second_api_key="b", third_api_key="c")
        client._keys[1].paused_until = float("inf")
        with patch.object(client, "_send", return_value=(reply(), None)):
            self.assertEqual(client.chat_many(["one", "two", "three", "four"]), ["OK"] * 4)
        self.assertEqual(client.request_counts, (2, 0, 2))

    @patch("qamc.ustc._user_key", side_effect=["first", "second", "", ""])
    def test_retry_stays_on_original_key(self, keys):
        client = USTCClient()
        with patch.object(client, "_send", side_effect=[(None, 5), (reply(), None)]), \
                patch("qamc.ustc.time.monotonic", side_effect=[0, 0, 5]), self.assertLogs("qamc.ustc"):
            self.assertEqual(client.chat("test"), "OK")
        self.assertEqual(client.request_counts, (2, 0))

    def test_no_replay_after_unknown_delivery(self):
        with patch.object(self.client, "_send", side_effect=USTCError("timeout")):
            with self.assertRaises(USTCError):
                self.client.chat("test")
        self.assertEqual(self.client.request_counts, (1,))
        self.assertEqual(self.client._keys[0].active, 0)

    def test_burst_validates_each_answer(self):
        def echo(messages, **kwargs):
            return reply(messages[0]["content"].split()[3])

        self.client.complete = echo
        row = burst(self.client, "stub", 5)
        self.assertEqual(row["results"], {"ok": 5})
        self.assertEqual(row["reported_tokens"], 35)
        self.client.complete = Mock(return_value=reply("wrong"))
        self.assertEqual(burst(self.client, "stub", 2)["results"], {"wrong answer": 2})

    @patch("builtins.print")
    def test_benchmark_stops_after_rate_limit(self, output):
        self.client.complete = Mock(side_effect=USTCError("HTTP 429"))
        self.assertEqual(benchmark(self.client, ["stub", "unused"], [1, 20]), 1)
        self.client.complete.assert_called_once()
        self.assertIn("HTTP 429", output.call_args.args[0])


if __name__ == "__main__":
    unittest.main()
