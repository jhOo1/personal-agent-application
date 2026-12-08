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


def exercise(query, stages, replies, *, kept=None, excluded=None):
    seen = []
    sources = [dict(memory_id="M0", text="Use unlined pages."),
               dict(memory_id="M1", text="I enjoy tulips.")]
    def submit(stage, wire):
        seen.append(stage)
        assert wire["model"] == "qwen3.8-flash"
        if stage in ("Actor", "Writer"):
            content = json.dumps(wire["messages"], ensure_ascii=False)
            if kept:
                assert kept in content
            if excluded:
                assert excluded not in content
            return {"status":"OK", "answer":"Delivered"}
        return {"status":"OK", "answer":json.dumps(replies.get(stage, {}))}
    result = generate(dict(query=query, facts=[], current_context=""), sources, submit)
    assert seen == stages and result["status"] == "OK" and result["answer"] == "Delivered", (seen, result)


template = "Draft an email asking for a reusable template."
exercise(template, ["Route","Select","Actor"], {
    "Route":{"check_history":False,"query_quote":"","missing_input":""},
    "Select":{"context_ids":["M1"]}}, kept="Use unlined pages.", excluded="I enjoy tulips.")
exercise(template, ["Route","Select","Actor"], {
    "Route":{"check_history":True,"query_quote":"template","missing_input":"page format"},
    "Select":{"preference_actions":[{"memory_id":"M1","decision":"APPLY"},
                                    {"memory_id":"M2","decision":"DROP"}],"unresolved_ids":[]}},
    kept="Use unlined pages.", excluded="I enjoy tulips.")
exercise("Draft an email requesting a receipt.\n" + MARKER + "coordinator.",
         ["Selector","Actor"], {"Selector":{"preference_actions":[{"memory_id":"M0","decision":"APPLY"},
         {"memory_id":"M1","decision":"DROP"}],"unresolved_ids":[],
         "use_bounds":{"M0":"Apply to the requested stationery."}}},
         kept="Use unlined pages.", excluded="I enjoy tulips.")
exercise("和朋友聚会推荐什么活动？", ["Writer"], {}, excluded="I enjoy tulips.")
print("All three serving paths delivered. Both reusable-document selectors passed the intended text to the writer.")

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
    canonical = json.dumps(wire, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    digest = hashlib.sha256(canonical.encode()).hexdigest()
    receipt = dict(stage="Actor", request_sha256=digest, status="OK", answer=original)
    command = [sys.executable, "-B", str(base / "integrated_candidate_v1/entry_render.py")]
    code = subprocess.run(command, input=json.dumps(inputs)+"\n"+json.dumps(receipt)+"\n",
                          text=True, capture_output=True, timeout=30, check=True)
    request, response = map(json.loads, code.stdout.splitlines())
    assert request == dict(stage="Actor", request_sha256=digest, request=wire)
    assert response == {"result": {**receipt, "answer": rendered}}
    unrelated = {**receipt, "request_sha256": "0" * 64}
    rejected = subprocess.run(command, input=json.dumps(inputs)+"\n"+json.dumps(unrelated)+"\n",
                              text=True, capture_output=True, timeout=30)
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
