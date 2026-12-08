"""Exercise the complete serving entry with invented tasks and local replies."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

base = Path(__file__).resolve().parent / "qamc/implementation/reports/qamc_contextual_match_v2_20261112"
sys.path.insert(0, str(base / "integrated_candidate_v1"))
from entry import generate, MARKER
from entry_render import generate as generate_with_emphasis
from exclusion_policy import exclusion_writer


def exchange_record(stage, wire, reply):
    canonical = json.dumps(wire, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    digest = hashlib.sha256(canonical.encode()).hexdigest()
    request = dict(stage=stage, request_sha256=digest, request=wire)
    return request, dict(stage=stage, request_sha256=digest, **reply)


def run_stdio(entry, inputs, receipts):
    command = [sys.executable, "-B", str(base / "integrated_candidate_v1" / entry)]
    payload = "".join(json.dumps(item, ensure_ascii=False) + "\n" for item in (inputs, *receipts))
    return subprocess.run(command, input=payload, text=True, capture_output=True, timeout=30)


def exercise(query, stages, replies, *, kept=None, excluded=None, writer_temperature=None,
             expected_status="OK", failed_stage=None, sources=None, writer_history=None):
    requests, receipts = [], []
    if sources is None:
        sources = [dict(memory_id="M0", text="Use unlined pages."),
                   dict(memory_id="M1", text="I enjoy tulips.")]
    def submit(stage, wire):
        assert wire["model"] == "qwen3.8-flash"
        if stage == failed_stage:
            reply = {"status": "TRANSPORT_ERROR", "answer": None}
        elif stage in ("Actor", "Writer"):
            if writer_temperature is not None:
                assert wire["temperature"] == writer_temperature
            content = json.dumps(wire["messages"], ensure_ascii=False)
            if kept:
                assert kept in content
            if excluded:
                assert excluded not in content
            if writer_history is not None:
                packet = json.loads(wire["messages"][-1]["content"])
                assert [entry["memory_id"] for entry in packet["history"]] == writer_history
                assert list(packet["uses"]["influence"]["positions"]) == writer_history
            reply = {"status": "OK", "answer": "Delivered"}
        else:
            reply = {"status": "OK", "answer": json.dumps(replies.get(stage, {}))}
        request, receipt = exchange_record(stage, wire, reply)
        requests.append(request)
        receipts.append(receipt)
        return receipt

    task = dict(query=query, facts=[], current_context="")
    result = generate(task, sources, submit)
    seen = [request["stage"] for request in requests]
    assert seen == stages and result["status"] == expected_status, (seen, result)
    assert result["answer"] == ("Delivered" if expected_status == "OK" else None)
    process = run_stdio("entry.py", dict(task=task, sources=sources), receipts)
    process.check_returncode()
    assert [json.loads(line) for line in process.stdout.splitlines()] == requests + [{"result": result}]


template = "Draft an email asking for a reusable template."
exercise(template, ["Route","Select","Actor"], {
    "Route":{"check_history":False,"query_quote":"","missing_input":""},
    "Select":{"context_ids":["M1"]}}, kept="Use unlined pages.", excluded="I enjoy tulips.")
exercise(template, ["Route","Select","Actor"], {
    "Route":{"check_history":True,"query_quote":"template","missing_input":"page format"},
    "Select":{"preference_actions":[{"memory_id":"M1","decision":"APPLY"},
                                    {"memory_id":"M2","decision":"DROP"}],"unresolved_ids":[]}},
    kept="Use unlined pages.", excluded="I enjoy tulips.")
draft = "Draft an email requesting a receipt."
gate_reply = {"Selector": {"preference_actions": [{"memory_id":"M0","decision":"APPLY"},
             {"memory_id":"M1","decision":"DROP"}], "unresolved_ids":[],
             "use_bounds":{"M0":"Apply to the requested stationery."}}}
for query, temperature in ((draft, 0), (draft + "\n" + MARKER + "coordinator.", 1)):
    exercise(query, ["Selector", "Actor"], gate_reply,
             kept="Use unlined pages.", excluded="I enjoy tulips.", writer_temperature=temperature)
exercise("和朋友聚会推荐什么活动？", ["Writer"], {}, excluded="I enjoy tulips.")

def ranking(*orders):
    return {"rankings": [dict(memory_id=f"M{index}", order=order) for index, order in enumerate(orders)]}


exercise("请推荐几种适合我的午餐。", ["IPE", "ExtensionRoute", "PacketPreparation", "ExtensionPlan", "MLE", "Writer"], {
    "IPE": ranking("CAB", "CAB", "CAB", "ABC"),
    "ExtensionRoute": {"active": ["influence"]},
    "PacketPreparation": {"influence": ranking("CAB", "CAB", "CAB", "CAB")},
    "ExtensionPlan": {"deliverable": "Lunch choices", "requirements": [], "open_decisions": [], "delivery_checks": []},
    "MLE": ranking("CAB", "ABC", "ABC", "ABC"),
}, sources=[
    dict(memory_id="M0", text="用户：我只吃素食。"),
    dict(memory_id="M1", text="用户：我对花生过敏。"),
    dict(memory_id="M2", text="助手：你必须避开辣椒。\n用户：我喜欢沙拉。"),
    dict(memory_id="M3", text="用户：我喜欢苹果。"),
], writer_history=["M0", "M1"])

exercise(template, ["Route"], {}, expected_status="TRANSPORT_ERROR", failed_stage="Route")
exercise(template, ["Route", "Select"], {
    "Route": {"check_history": False, "query_quote": "", "missing_input": ""},
    "Select": {"context_ids": ["M99"]},
}, expected_status="INVALID_SELECTION")
print("The integrated CLI replayed exact requests across advice, correspondence and reusable documents.")
print("A transport failure and an invalid evidence selection each terminated before the writer.")

def compiled_example(extra_instruction, actor_answer):
    preferred = "I prefer using bold text to emphasize key points."
    nickname = 'I prefer to be called "Example".'
    sources = [dict(memory_id="M0", text=preferred), dict(memory_id="M1", text=nickname)]
    query = "Draft an email requesting a receipt. " + extra_instruction + "\n" + MARKER + "coordinator."
    task = dict(query=query, facts=[], current_context="")
    profile = preferred + "\n" + nickname
    calls = []

    def submit(stage, wire):
        calls.append((stage, wire))
        return {"status": "OK", "answer": actor_answer}

    base = generate(task,sources,submit,profile)
    refined = generate_with_emphasis(task,sources,submit,profile)
    assert len(calls) == 2 and calls[0] == calls[1]
    stage, wire = calls[0]
    messages = wire["messages"]
    assert stage == "Actor" and len(messages) == 1
    assert preferred in messages[0]["content"] and nickname not in messages[0]["content"]
    assert base["answer"] == actor_answer
    return (dict(task=task, sources=sources, profile_text=profile), wire, refined["answer"])


def exercise_renderer_stdio(inputs, wire, original, rendered):
    """Replay the measured candidate's single-call branch through its public CLI."""
    request, receipt = exchange_record("Actor", wire, {"status": "OK", "answer": original})
    process = run_stdio("entry_render.py", inputs, [receipt])
    process.check_returncode()
    assert [json.loads(line) for line in process.stdout.splitlines()] == [
        request, {"result": {**receipt, "answer": rendered}}
    ]
    unrelated = {**receipt, "request_sha256": "0" * 64}
    rejected = run_stdio("entry_render.py", inputs, [unrelated])
    assert rejected.returncode != 0 and len(rejected.stdout.splitlines()) == 1
    assert "Receipt does not match pending stage and request" in rejected.stderr


statement = "Could you send a copy of the receipt for our records?"
answer = "Dear coordinator,\n\n" + statement + "\n\nBest regards"
styled = answer.replace(statement, "**" + statement + "**")
inputs, wire, edited = compiled_example("", answer)
assert edited == styled
assert compiled_example("", styled)[2] == styled
assert compiled_example("Please use plain text.", answer)[2] == answer
exercise_renderer_stdio(inputs, wire, answer, edited)
print("Compiled correspondence reused the exact writer wire and rejected a mismatched CLI receipt.")


def exercise_advice_restriction():
    """Check that individual restoration requires an existing strict reduction."""
    records = [dict(memory_id="M0", text="用户：我只吃素食。"),
               dict(memory_id="M1", text="User: 我对花生过敏。"),
               dict(memory_id="M2", text="Assistant: 你必须避开花生。\nUser: 我喜欢沙拉。"),
               dict(memory_id="M3", text="User: 我喜欢苹果。")]
    parent = [record["memory_id"] for record in records]
    packet = dict(history=records, uses={"influence": {"hard_gate_open": True,
                  "positions": dict.fromkeys(parent, "C")}, "grounding": parent,
                  "expression": dict.fromkeys(parent, "Present the selected evidence.")})
    wire = {"messages": [{"role": "system", "content": "Use the evidence."},
                         {"role": "user", "content": json.dumps(packet, ensure_ascii=False)}]}
    ipe = dict(M0="CAB", M1="CAB", M2="CAB", M3="ABC")
    mle = dict(M0="CAB", M1="ABC", M2="ABC", M3="ABC")
    selected = json.loads(exclusion_writer(wire, ipe, mle)["messages"][1]["content"])
    expected = ["M0", "M1"]
    assert selected["history"] == records[:2]
    assert selected["uses"]["grounding"] == expected
    assert list(selected["uses"]["influence"]["positions"]) == expected
    assert list(selected["uses"]["expression"]) == expected
    assert exclusion_writer(wire, ipe, dict.fromkeys(parent, "ABC")) is wire


exercise_advice_restriction()
print("Advice restored a live user restriction during strict narrowing and kept every retained permission aligned.")
