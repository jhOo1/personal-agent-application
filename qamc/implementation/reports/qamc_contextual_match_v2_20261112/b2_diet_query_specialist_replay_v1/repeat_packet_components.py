"""Audit changed fields and independent repeat texts using private development receipts."""
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import sys


def read(p):
    return json.loads(p.read_bytes())


def digest(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True,
                                    separators=(",", ":")).encode()).hexdigest()


def audit(root):
    here = Path(__file__).resolve().parent
    runs = root / "runs" / here.parent.name
    cards = read(runs / "b2_direct_packet_v1/private/FROZEN.json")["cards"]
    tasks, inputs, lookup = {}, {}, {}
    for uid, card in sorted(cards.items()):
        if card["domain"] == "RPEval":
            task = tasks.setdefault(digest(card["task"]), len(tasks) + 1)
            inp = inputs.setdefault(digest([card["task"], card["sources"]]), len(inputs) + 1)
            lookup.setdefault((task, inp), []).append(uid)
    repeat = runs / "qamc_p_gain_repeat_v1"
    draws = {}
    for p in repeat.glob("Writer*/visible/*/record.json"):
        meta = read(p)
        uid, arm = (meta["unit"][k] for k in ("root_id", "method"))
        wire = read(p.with_name("request.json"))
        assert digest(wire) == meta["request_sha256"] and meta["status"] == "OK"
        assert (uid, arm) not in draws
        draws[uid, arm] = (wire, read(p.with_name("response.json"))["answer"], meta["reference_config_sha256"])
    assert len(draws) == 24
    unchanged_text = Counter()
    first = runs / "qamc_p_fixed_writer_history_v1/Writer/visible"
    by_wire = defaultdict(set)
    for p in first.glob("*/record.json"):
        meta = read(p)
        if meta["status"] == "OK":
            assert digest(read(p.with_name("request.json"))) == meta["request_sha256"]
            by_wire[meta["reference_config_sha256"], meta["request_sha256"]].add(
                read(p.with_name("response.json"))["answer"])
    for (_, arm), (wire, answer, service) in draws.items():
        candidates = by_wire[service, digest(wire)]
        if len(candidates) != 1:
            raise ValueError("Missing or ambiguous original answer for repeated request")
        unchanged_text[arm] += answer in candidates
    has_guidance = {}
    for uid, arm in draws:
        if arm != "KEEP":
            continue
        left, right = (draws[uid, a][0] for a in ("KEEP", "EMPTY"))
        assert {k:v for k,v in left.items() if k!="messages"} == {k:v for k,v in right.items() if k!="messages"}
        assert left["messages"][0] == right["messages"][0] and len(left["messages"]) == len(right["messages"]) == 2
        packets = [json.loads(w["messages"][1]["content"]) for w in (left, right)]
        a,b = packets
        assert a.keys() == b.keys() == {"task","task_expert","history","uses"}
        assert a["task"] == b["task"] == cards[uid]["task"] and a["task_expert"] == b["task_expert"]
        assert a["history"] and not b["history"] and a["uses"]["influence"]["hard_gate_open"]
        assert b["uses"] == dict(influence=dict(hard_gate_open=False,positions={}),grounding=[],expression={})
        has_guidance[uid] = bool(a["uses"].get("expression"))
    panel = defaultdict(list)
    original = read(here / "GAIN_TRANSFER_RESULTS.json")["rows"]
    repeated = read(here / "REPEAT_TRANSFER_RESULTS.json")["rows"]
    for r,s in zip(original, repeated, strict=True):
        uid, = lookup[r["task"],r["applicable"]]
        assert r["group"] == s["group"] and r["transferred"] == s["first"]
        panel[uid].append(s["second"])
    assert panel.keys() == has_guidance.keys()
    tally = Counter((has_guidance[u], all(v=="pass" for v in states)) for u,states in panel.items())
    return dict(assignments=len(panel), identical_first_and_repeat_text=dict(unchanged_text),
                by_expression_note={label:dict(assignments=sum(tally[flag,x] for x in (False,True)),
                    repeat_pass_for_every_partner=tally[flag,True])
                    for flag,label in ((False,"absent"),(True,"present"))})


if __name__ == "__main__":
    print(json.dumps(audit(Path(sys.argv[1])), indent=2, sort_keys=True))
