"""Optional SSE transport for long generations. Keep request parameters and queue limits."""
from http.client import HTTPException, HTTPSConnection
import json
import threading
import time


def completion(events):
    """Discard reasoning chunks. Accept one complete, terminated assistant response only."""
    text = []
    model = usage = finish = None
    start = time.monotonic()
    for line in events:
        if time.monotonic() - start > 1800:
            raise TimeoutError()
        if not line.startswith(b"data:"):
            continue
        raw = line[5:].strip()
        if not raw:
            continue
        if raw == b"[DONE]":
            if not model or not finish:
                raise ValueError("Missing final chunk")
            return dict(model=model, usage=usage, choices=[
                dict(finish_reason=finish, message=dict(content="".join(text)))])
        chunk = json.loads(raw)
        if chunk.get("error") or (model and chunk.get("model") and model != chunk["model"]):
            raise ValueError("Invalid stream")
        model = chunk.get("model") or model
        usage = chunk.get("usage") or usage
        for item in chunk.get("choices") or []:
            if item.get("index", 0) != 0:
                raise ValueError("Multiple completions")
            token = (item.get("delta") or {}).get("content")
            if token:
                if finish:
                    raise ValueError("Content after finish")
                text.append(token)
            finish = item.get("finish_reason") or finish
    raise ValueError("Incomplete stream")


def streaming(shared, writer):
    from qamc.ustc import HOST, USTCClient, USTCError, _limit_delay

    class Transport(USTCClient):
        def _send(self, path, body, headers, attempt):
            if body is None or json.loads(body)["model"] != writer:
                return super()._send(path, body, headers, attempt)
            payload = dict(json.loads(body), stream=True, stream_options={"include_usage": True})
            conn = HTTPSConnection(HOST, timeout=self.timeout, context=self._context)
            try:
                conn.request("POST", path, json.dumps(payload, ensure_ascii=False).encode(), headers)
                response = conn.getresponse()
                self._observe_headers(response)
                if response.status != 200:
                    if self.wait_on_limit and response.status in (402, 403, 429):
                        delay = _limit_delay(response, attempt)
                        if delay:
                            return None, delay
                    raise USTCError(f"HTTP {response.status}")
                if "application/json" in response.getheader("Content-Type", "").lower():
                    data = json.load(response)
                else:
                    data = completion(response)
                if not isinstance(data, dict) or data.get("error"):
                    raise USTCError("Invalid API response")
                return data, None
            except (HTTPException, OSError, ValueError) as e:
                raise USTCError(type(e).__name__) from None
            finally:
                conn.close()

    # The timing, cooldown, and provider-limit observers in shared all wrap Transport.
    class JournalClient(shared, Transport):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            self.first = threading.Lock()
            self.ready = False

        def complete(self, *args, **kwargs):
            if not self.ready and kwargs.get("model") == writer:
                with self.first:
                    if not self.ready:
                        if self.aborted:
                            raise RuntimeError("Stream check failed")
                        try:
                            result = super().complete(*args, **kwargs)
                            if result["model"] != writer:
                                raise ValueError("Unexpected model")
                            self.ready = True
                            return result
                        finally:
                            if not self.ready:
                                self.aborted = True
            return super().complete(*args, **kwargs)

    assert JournalClient.__mro__[-3:] == (Transport, USTCClient, object)
    return JournalClient
