"""Exercise the bundled API adapter and the frozen generator through loopback HTTP."""

from hashlib import sha256
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
import subprocess
import sys
from threading import Thread

from run_qamc import ENTRY, ROOT

sys.path.insert(0, str(ROOT / ENTRY))
from entry import MARKER
from entry_render import generate

SECRET = "fixture-only"


def stream(answer, *, finish="stop", done=True):
    def encode(content=None, reason=None):
        return {"model": "mock-author-model", "choices": [
            {"index": 0, "delta": {"content": content, "reasoning_content": "not answer text"},
             "finish_reason": reason}
        ]}

    boundary = len(answer) // 2
    chunks = [encode(answer[:boundary]), encode(answer[boundary:]), encode(reason=finish),
              {"choices": [], "usage": {"prompt_tokens": 8, "completion_tokens": 4, "total_tokens": 12}}]
    body = "".join(f"data: {json.dumps(chunk, ensure_ascii=False)}\r\n\r\n" for chunk in chunks)
    return (body + ("data: [DONE]\r\n\r\n" if done else "")).encode()


def call(inputs, responses):
    requests = []

    class Endpoint(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_POST(self):
            data = self.rfile.read(int(self.headers["Content-Length"]))
            requests.append((self.path, self.headers.get("Authorization"), data))
            code, send = responses[len(requests) - 1]
            self.send_response(code)
            self.send_header("Content-Type", "text/event-stream; charset=utf-8")
            self.send_header("Content-Length", str(len(send)))
            if code == 307:
                self.send_header("Location", "/changed/v1/chat/completions")
            self.end_headers()
            self.wfile.write(send)

    with ThreadingHTTPServer(("127.0.0.1", 0), Endpoint) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            endpoint = f"http://127.0.0.1:{server.server_port}/v1/chat/completions"
            result = subprocess.run([sys.executable, "-IB", str(ROOT / "run_qamc.py")],
                                    env={**os.environ, "QAMC_CHAT_COMPLETIONS_URL": endpoint,
                                         "QAMC_API_KEY": SECRET},
                                    input=json.dumps(inputs), text=True, capture_output=True, timeout=30)
        finally:
            server.shutdown()
            thread.join(timeout=5)
    assert not result.stderr and SECRET not in result.stdout
    assert len(requests) == len(responses)
    output = json.loads(result.stdout)
    assert all(path == "/v1/chat/completions" and auth == f"Bearer {SECRET}"
               for path, auth, _ in requests)
    assert [sha256(data).hexdigest() for _, _, data in requests] == [
        stage["request_sha256"] for stage in output["requests"]
    ]
    return result.returncode, output, [json.loads(body) for _, _, body in requests]


def inputs(query, sources=None):
    return {"task": {"query": query, "facts": [], "current_context": ""},
            "sources": sources if sources is not None else [
                {"memory_id": "M0", "text": "Use unlined pages."}
            ]}


def check_success(task, answers, expected_answer):
    expected = []
    remaining = iter(answers)

    def respond(stage, wire):
        expected.append((stage, wire))
        return {"status": "OK", "answer": next(remaining)}

    direct = generate(task["task"], task["sources"], respond, task.get("profile_text"))
    code, output, wires = call(task, [(200, stream(a)) for a in answers])
    assert code == 0 and output["result"]["answer"] == direct["answer"] == expected_answer
    assert [(request["stage"], wire) for request, wire in zip(output["requests"], wires, strict=True)] == expected
    assert all(r["returned_model"] == "mock-author-model" and r["usage"]["total_tokens"] == 12
               for r in output["requests"])


def ranking(*orders):
    return {"rankings": [{"memory_id": f"M{i}", "order": order} for i, order in enumerate(orders)]}


if __name__ == "__main__":
    template = inputs("Draft an email asking for a reusable template.")
    check_success(template, ['{"check_history":false,"query_quote":"","missing_input":""}',
                             '{"context_ids":["M1"]}', "An exact delivery."], "An exact delivery.")
    check_success(inputs("朋友聚会可以安排什么活动？"), [" 可以一起玩桌游。\n"], " 可以一起玩桌游。\n")
    advice = inputs("请推荐几种适合我的午餐。", [
        {"memory_id": f"M{i}", "text": text} for i, text in enumerate(
            ("用户：我只吃素食。", "用户：我对花生过敏。", "用户：我喜欢沙拉。", "用户：我喜欢苹果。"))
    ])
    prep = [ranking("CAB", "CAB", "CAB", "ABC"), {"active": ["influence"]},
            {"influence": ranking("CAB", "CAB", "CAB", "CAB")},
            {"deliverable": "Lunch choices", "requirements": [], "open_decisions": [], "delivery_checks": []},
            ranking("CAB", "ABC", "ABC", "ABC")]
    check_success(advice, [*(json.dumps(step) for step in prep), "可以选不含花生的素食。"],
                  "可以选不含花生的素食。")
    bold = "I prefer using bold text to emphasize key points."
    nickname = 'I prefer to be called "Example".'
    letter = inputs("Draft an email requesting a receipt. \n" + MARKER + "coordinator.",
                    [{"memory_id": "M0", "text": bold}, {"memory_id": "M1", "text": nickname}])
    letter["profile_text"] = f"{bold}\n{nickname}"
    sentence = "Could you send a copy of the receipt for our records?"
    original = f"Dear coordinator,\n\n{sentence}\n\nBest regards"
    check_success(letter, [original], original.replace(sentence, f"**{sentence}**"))

    for status, response in (
        ("FAILED_DELIVERY_UNKNOWN", (200, stream("Partial output", done=False))),
        ("FAILED_DELIVERY_UNKNOWN", (200, b'event: error\ndata: {"error":"fixture"}\n\n')),
        ("FAILED_DELIVERY_UNKNOWN", (200, b"data: {broken\n\n")),
        ("KNOWN_LENGTH_FAILURE", (200, stream("Partial output", finish="length"))),
        ("UNUSABLE_COMPLETION", (200, stream("", finish="content_filter"))),
        ("HTTP_ERROR", (429, b"")),
        ("HTTP_ERROR", (307, b"")),
    ):
        code, output, _ = call(template, [response])
        assert code == 1 and output["result"]["answer"] is None
        assert output["result"]["status"] == output["requests"][0]["status"] == status
        if status == "HTTP_ERROR":
            assert output["requests"][0]["http_status"] == response[0]
    print("The API adapter preserves frozen requests and renderer output, with no reissues on every mock failure.")
