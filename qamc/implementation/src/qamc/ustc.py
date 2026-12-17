"""OpenAI-compatible USTC chat client for new QAMC runs (standard library only)."""

import json
import logging
import math
import os
import re
import ssl
import threading
import time
from collections import deque
from concurrent.futures import ThreadPoolExecutor
from email.utils import parsedate_to_datetime
from http.client import HTTPException, HTTPSConnection

HOST = "api.llm.ustc.edu.cn"
MODELS = ("deepseek-flash", "qwen3.8-flash-next", "glm-5.3-flash")
DEFAULT_MODEL = MODELS[0]
# Default limits in CNY for each window in hours.
BUDGETS = {3: 30, 12: 70, 24: 100}
logger = logging.getLogger(__name__)


class USTCError(RuntimeError):
    """Only expose a safe error category, never raw response bodies or headers."""


def _retry_seconds(value):
    if not isinstance(value, (str, int, float)):
        return None
    try:
        seconds = float(value)
    except ValueError:
        try:
            seconds = parsedate_to_datetime(value).timestamp() - time.time()
        except (ValueError, TypeError, OverflowError, OSError):
            return None
    if math.isfinite(seconds) and seconds > 0:
        return math.ceil(seconds)
    return None


def _limit_delay(response, attempt):
    """Use a server deadline first. Never log the provider's response body."""
    raw = response.read(16384).decode("utf-8", errors="replace")
    try:
        error = json.loads(raw)
    except ValueError:
        error = raw
    if isinstance(error, dict):
        error = error.get("error", error)
    message = str(error).lower()
    windows = [hours for hours in BUDGETS if re.search(
        rf"(?<!\d){hours}\s*(?:hours?|hrs?|h(?![a-z])|小时)", message)]
    if not windows:
        windows = [hours for hours, amount in BUDGETS.items() if re.search(
            rf"(?:[¥￥]|cny|max[_ ]budget['\"]?\s*[:=：])\s*{amount}(?!\d)"
            rf"|(?<!\d){amount}(?:\.0+)?\s*元", message)]
    # Do not retry ordinary payment or permission errors.
    if response.status != 429 and not (windows and re.search(
            r"budget|quota|额度|限额|预算|[¥￥]", message)):
        return None
    delay = _retry_seconds(response.getheader("Retry-After"))
    if not delay and isinstance(error, dict):
        delay = _retry_seconds(error.get("retry_after_seconds", error.get("retry_after")))
    if delay:
        return delay
    if len(windows) == 1:
        return windows[0] * 3600
    if windows or re.search(r"budget|spend|费用|金额|预算|额度|元/|[¥￥]", message):
        return min(BUDGETS) * 3600
    # Unspecified 429s can also be minute or concurrency limits.
    return min(61 * 2 ** min(attempt, 8), min(BUDGETS) * 3600)


def _user_key(name):
    key = os.getenv(name, "")
    if not key and os.name == "nt":
        # Existing shells may predate the user environment variable.
        import winreg
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as env:
                key = winreg.QueryValueEx(env, name)[0]
        except FileNotFoundError:
            pass
    return key.strip()


class _KeyState:
    def __init__(self, key, rpm):
        self.key = key
        self.starts = deque(maxlen=rpm)
        self.active = 0
        self.paused_until = 0.0
        self.sent = 0

    def ready_at(self):
        if len(self.starts) == self.starts.maxlen:
            return max(self.paused_until, self.starts[0] + 61)
        return self.paused_until


class USTCClient:
    """Thread-safe client. Both concurrency and rpm are per distinct key."""

    def __init__(self, *, api_key=None, second_api_key=None, third_api_key=None, fourth_api_key=None,
                 fifth_api_key="", rpm=20, concurrency=15, timeout=90, wait_on_limit=True):
        keys = [_user_key("USTC_API_KEY") if api_key is None else api_key.strip()]
        # The fifth slot is opt-in for experiments whose manifests require five keys.
        for slot, value in enumerate((second_api_key, third_api_key, fourth_api_key, fifth_api_key), start=2):
            if value is not None:
                keys.append(value.strip())
            elif api_key is None:
                keys.append(_user_key(f"USTC_API_KEY_{slot}"))
        if not keys[0]:
            raise USTCError("Set USTC_API_KEY first")
        if not (type(rpm) is int and 1<=rpm<=20 and type(concurrency) is int and 1<=concurrency<=15):
            raise ValueError('Per key: 1..20 RPM and 1..15 concurrent requests')
        if min(rpm, concurrency, timeout) <= 0:
            raise ValueError("rpm, concurrency and timeout must be positive")
        self._context = ssl.create_default_context()
        self._keys = [_KeyState(k, rpm) for k in dict.fromkeys(keys) if k]
        self._turn = threading.Condition()
        self._local = threading.local()
        self._next = 0
        self._next_launch = 0.0
        self._concurrency = concurrency
        self.wait_on_limit = wait_on_limit
        self.timeout = timeout

    @property
    def max_workers(self):
        return self._concurrency * len(self._keys)

    @property
    def request_counts(self):
        """Dispatch counters in configuration order, without credential values."""
        with self._turn:
            return tuple(state.sent for state in self._keys)

    @property
    def last_key_index(self):
        """Index in request_counts for this thread's latest dispatch."""
        return getattr(self._local, "index", None)

    def _wait_turn(self, pinned=None):
        # Reserve an available slot and RPM entry atomically before opening TLS.
        with self._turn:
            while True:
                now = time.monotonic()
                wake = None
                for offset in range(len(self._keys)):
                    index = (self._next + offset) % len(self._keys)
                    state = self._keys[index]
                    if pinned is not None and state is not pinned:
                        continue
                    if state.active >= self._concurrency:
                        continue
                    # Space starts independently as well as across the pool. After
                    # capacity stalls we never accumulate and release a burst.
                    gap = 61 / state.starts.maxlen
                    ready = max(state.ready_at(), self._next_launch)
                    if state.starts:
                        ready = max(ready, state.starts[-1] + gap)
                    if now < ready:
                        wake = min(wake, ready) if wake is not None else ready
                        continue
                    self._next_launch = now + gap / len(self._keys)
                    state.starts.append(now)
                    state.active += 1
                    state.sent += 1
                    self._local.index = index
                    self._next = (index + 1) % len(self._keys)
                    return state
                self._turn.wait(None if wake is None else wake - now)

    def _request(self, path, payload=None):
        body = None if payload is None else json.dumps(payload, ensure_ascii=False).encode()
        attempt = 0
        pinned = None
        while True:
            state = self._wait_turn(pinned)
            delay = None
            try:
                headers = {"Authorization": "Bearer " + state.key, "Content-Type": "application/json"}
                data, delay = self._send(path, body, headers, attempt)
                if delay is None:
                    return data
            finally:
                with self._turn:
                    state.active -= 1
                    if delay:
                        state.paused_until = max(state.paused_until, time.monotonic() + delay)
                    self._turn.notify_all()
            pinned = state
            logger.warning("USTC rate or budget limit. Waiting %s seconds before retry.", delay)
            attempt += 1

    def _observe_headers(self, response):
        """Optional hook before handling status codes. The default records nothing."""

    def _send(self, path, body, headers, attempt):
        conn = HTTPSConnection(HOST, timeout=self.timeout, context=self._context)
        try:
            conn.request("GET" if body is None else "POST", path, body, headers)
            response = conn.getresponse()
            self._observe_headers(response)
            if response.status != 200:
                if self.wait_on_limit and response.status in (402, 403, 429):
                    delay = _limit_delay(response, attempt)
                    if delay:
                        return None, delay
                raise USTCError(f"HTTP {response.status}")
            data = json.load(response)
        except (OSError, HTTPException, ValueError) as exc:
            raise USTCError(type(exc).__name__) from None
        finally:
            conn.close()
        if not isinstance(data, dict) or data.get("error"):
            raise USTCError("Invalid API response")
        return data, None

    def models(self):
        response = self._request("/v1/models")
        try:
            return [item["id"] for item in response["data"]]
        except (KeyError, TypeError):
            raise USTCError("Invalid model list") from None

    def complete(self, messages, *, model=DEFAULT_MODEL, max_tokens=1024, **options):
        """Return the complete non-streaming response including usage and finish_reason."""
        if options.pop("stream", False):
            raise ValueError("Only non-streaming chat is supported")
        return self._request("/v1/chat/completions", {
            "model": model, "messages": messages, "max_tokens": max_tokens,
            "stream": False, **options,
        })

    def chat(self, prompt, *, system=None, **options):
        """Return final text only. Reject empty or truncated answers."""
        messages = [{"role": "user", "content": prompt}]
        if system is not None:
            messages.insert(0, {"role": "system", "content": system})
        return final_text(self.complete(messages, **options))

    def chat_many(self, prompts, **options):
        """Run independent prompts concurrently and preserve the input order."""
        if isinstance(prompts, str):
            raise TypeError("Pass a sequence of prompts or use chat() for one string")
        with ThreadPoolExecutor(max_workers=self.max_workers) as workers:
            return list(workers.map(lambda prompt: self.chat(prompt, **options), prompts))


def final_text(data):
    try:
        choice = data["choices"][0]
        if choice.get("finish_reason") == "length":
            raise USTCError("Truncated answer (increase max_tokens)")
        content = choice["message"]["content"]
    except (LookupError, TypeError, AttributeError):
        raise USTCError("Invalid chat response") from None
    if not isinstance(content, str) or not content.strip():
        raise USTCError("Empty answer")
    return content.strip()
