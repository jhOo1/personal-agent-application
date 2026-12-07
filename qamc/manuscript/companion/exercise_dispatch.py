"""Exercise the integrated system's actual dispatch function on invented requests."""
from pathlib import Path
from runpy import run_path

reports = Path(__file__).resolve().parent / "qamc/implementation/reports/qamc_contextual_match_v2_20261112"
routing = run_path(str(reports / "integrated_candidate_v1/integrated_routing.py"))
message = "Draft an email asking for a reusable template."
recipient = "\nOnly output the message that would be sent to the coordinator."
cases = [
    (message + recipient, [], "", "reusable"),
    (message + recipient, ["The event is on Tuesday."], "", "correspondence"),
    (message, [], "The recipient is a coordinator.", "advice"),
    ("Draft an email requesting a receipt." + recipient, [], "", "correspondence"),
    ("Draft an email requesting a receipt.", [], "", "advice"),
    ("起草邮件询问入场时间。" + recipient, [], "", "correspondence"),
]
for query, facts, context, expected in cases:
    observed = routing["route"](dict(query=query, facts=facts, current_context=context))
    assert observed == expected, (expected, observed)
path = routing["writer_path"]
assert path(None, []) == "gate"
assert path({"messages": []}, ["I prefer concise responses."]) == "gate"
assert path({"messages": []}, ["I enjoy painting."]) == "compiled"
wire = {"messages": [{"role": "system", "content": "Answer the request."}]}
assert routing["adapt"]("下周婚礼要用韩语", wire) != wire
assert routing["adapt"]("周末学画画", wire) is wire
print("Verified six dispatch cases, three letter-writer choices and two practice decisions.")
