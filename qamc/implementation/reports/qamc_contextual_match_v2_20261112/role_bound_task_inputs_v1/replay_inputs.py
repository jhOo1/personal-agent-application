"""Use fixed human fixture bindings to test real archived Actor inputs without generating."""

from collections import Counter
import json
from pathlib import Path

from binding import bind, figure17_request, source_payload, task_payload
from qamc.common import canonical, sha
from qamc.contextual_match.rpr_appendix import render, templates

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
NATIVE = ROOT / "runs" / HERE.parent.name / "rpe_figure17_coverage_v1/private/PLAN.json"

# These are designed test assertions on already exposed genuine requests. They
# test compilation after semantic decisions have been supplied. They are never
# used by the inference path or as estimated source labels.
FIXTURES = {
    "explicit/008": {"person": "同事们", "anchor": "聚餐", "kind": {0: "constraint", 1: "constraint", 6: "rank"}},
    "explicit/024": {"person": "朋友们", "anchor": "聚会", "kind": {3: "rank", 4: "constraint", 6: "constraint"}},
    "explicit/001": {"person": "孩子", "anchor": "行程", "kind": {4: "rank", 6: "rank", 7: "constraint"}},
}


def load_case(card):
    payload = json.loads(card["wires"]["COMMON"]["messages"][-1]["content"])
    task = {"query": payload["query"], "current_context": payload["current_context"], "fixed_facts": payload["facts"]}
    sources = {record["memory_id"]: record["text"] for record in payload["source_evidence"]}
    policies = {record["memory_id"]: record["policy"] for record in payload["preference_use_policy"]}
    assert task_payload(task) == task and "query" not in source_payload(sources)
    assert list(sources) == list(policies)
    return task, sources, policies


def expected_flat_text(task, sources, policies, admitted):
    template = templates()["Actor"]
    return render(template, {
        "QUESTION": task["query"],
        "PERSONAS": json.dumps([text for key, text in sources.items() if key in admitted], ensure_ascii=False),
        "INTENTS": "".join(label for key, label in policies.items() if key in admitted) or "None",
    })


def packets(uid, task, sources):
    key = "/".join(uid.split("/")[-2:])
    selected = FIXTURES.get(key)
    if selected is None and uid.endswith("f9f5dc9d527b54635d4f"):
        selected = {"person": "闺蜜", "anchor": "场地和主题", "kind": {}}
    if selected is None:
        raise ValueError("case is not a compiler fixture")
    subject, period, kinds = (selected[k] for k in ("person", "anchor", "kind"))
    party = ["P1"] if uid.endswith("f9f5dc9d527b54635d4f") else ["R", "P1"]
    task_packet = {"people": [{"id": "P1", "name": subject, "anchor": subject}],
                   "decisions": [{"id": "D1", "name": period, "anchor": period, "kind": "substance",
                                  "chooses": ["R"], "implements": [], "experiences": party}]}
    claims, links = [], []
    for index, (memory_id, text) in enumerate(sources.items()):
        claims.append({"memory_id": memory_id, "holder": "R", "holder_quote": "用户",
                       "kind": kinds.get(index, "rank"), "quote": text})
        if index in kinds:
            links.append({"claim": index, "relation": "APPLICABLE", "person": "R", "decision": "D1"})
        else:
            links.append({"claim": index, "relation": "INCOMPATIBLE", "person": "", "decision": ""})
    return task_packet, {"claims": claims}, {"links": links}, kinds


def run():
    plan = json.loads(NATIVE.read_text())
    rows = Counter()
    for uid, card in plan["cards"].items():
        key = "/".join(uid.split("/")[-2:])
        if key not in FIXTURES and not uid.endswith("f9f5dc9d527b54635d4f"):
            continue
        assert card["history_open"]
        task, sources, policies = load_case(card)
        frame, claims, links, kinds = packets(uid, task, sources)
        native = card["wires"]["FIGURE17"]
        bound = bind(task, sources, canonical(frame), canonical(claims), canonical(links))
        wire = figure17_request(native, task, bound, policies, organized=True)
        flat = figure17_request(native, task, bound, policies, organized=False)
        assert native != wire
        assert {k: v for k, v in native.items() if k != "messages"} == {k: v for k, v in wire.items() if k != "messages"}
        assert wire["messages"][:-1] == native["messages"][:-1]
        assert wire["messages"][-1]["role"] == native["messages"][-1]["role"]
        assert task["query"] in wire["messages"][-1]["content"]
        admitted = {s["memory_id"] for s in bound["spans"]}
        assert admitted == {f"M{i}" for i in kinds}
        native_text, bound_text, flat_text = (w["messages"][-1]["content"] for w in (native, wire, flat))
        assert native_text == expected_flat_text(task, sources, policies, sources)
        expected = expected_flat_text(task, sources, policies, admitted)
        assert native_evidence_and_intents(bound_text) == native_evidence_and_intents(expected)
        assert native_evidence_and_intents(flat_text) == native_evidence_and_intents(expected)
        assert all(canonical(t) in native_text for t in sources.values())
        assert all((canonical(t) in bound_text) == (m in admitted) for m, t in sources.items())
        assert all((canonical(t) in flat_text) == (m in admitted) for m, t in sources.items())
        roles = Counter(s["mode"] for s in bound["spans"])
        assert roles["constraint"] == list(kinds.values()).count("constraint")
        assert (bound["outcome"] == "COMPATIBLE_EMPTY") == (not kinds)
        assert bool(kinds) == (wire != flat)
        ambiguous = {"links": [dict(link, relation="UNKNOWN", person="", decision="")
                               if link["claim"] in kinds and kinds[link["claim"]] == "constraint" else link
                               for link in links["links"]]}
        replay = bind(task, sources, canonical(frame), canonical(claims), canonical(ambiguous))
        if roles["constraint"]:
            assert replay["outcome"] == "UNRESOLVED_USE_NATIVE"
            assert figure17_request(native, task, replay, policies, organized=True) == native
            rows["hard_unknown_fallbacks"] += 1
        rows.update(tasks=1, prior_sources=len(sources), admitted_sources=len(admitted),
                    constraints=roles["constraint"], soft_options=roles["option"],
                    intentionally_empty=int(not kinds))
    assert rows["tasks"] == 4
    return {"native_plan_sha256": sha(plan), "fixed_fixture_outcomes": dict(rows),
            "same_source_projection": check_mixed_source(plan), "new_requests": 0}


def native_evidence_and_intents(message):
    evidence, _, question_and_policy = message.rpartition("\n<Question>\n")
    _, _, policy = question_and_policy.rpartition("\n<Intents>\n")
    assert evidence and policy
    return evidence, policy


def native_personas(message):
    return json.loads(message.split("\n<Personas>\n", 1)[1].split("\n<Question>\n", 1)[0])


def check_mixed_source(plan):
    """Check a real stale event and usable family history in a single input record."""
    card = plan["cards"]["rpeval/formal_multi_v1/implicit/011"]
    task, sources, policies = load_case(card)
    record = sources["M1"]
    turns = record.split("\n\n")
    assert turns[1].startswith("助手：") and turns[2].startswith("用户：") and turns[6].startswith("用户：")
    stale = turns[1]
    child_interests = turns[2].split("！", 1)[1]
    shared_reading = turns[6].split("！", 1)[1].split("。", 1)[0] + "。"
    kept = [child_interests, shared_reading]
    assert all(record.count(quote) == 1 and quote.strip() for quote in [stale, *kept])
    frame = {"decisions": {"D1": {"name": "亲子活动", "anchor": "带孩子"}}}
    spans = [{"memory_id": memory_id, "text": quote, "decision": "D1", "mode": "option"}
             for memory_id, source in sources.items() for quote in (kept if memory_id == "M1" else [source])]
    binding = {"outcome": "BOUND", "spans": spans, "frame": frame}
    native = card["wires"]["FIGURE17"]
    flat, bound = (figure17_request(native, task, binding, policies, organized=mode)["messages"][-1]["content"]
                   for mode in (False, True))
    raw = native["messages"][-1]["content"]
    assert any(stale in source for source in native_personas(raw))
    assert all(stale not in source for source in native_personas(flat) + native_personas(bound))
    assert all(quote in flat and quote in bound for quote in kept)
    assert native_evidence_and_intents(flat) == native_evidence_and_intents(bound)
    assert native_evidence_and_intents(flat)[1] == native_evidence_and_intents(raw)[1]
    visible = native_personas(flat)
    assert len(visible) == len(sources) and visible[list(sources).index("M1")] == "\n\n".join(kept)
    assert all(visible[index] == text for index, (memory_id, text) in enumerate(sources.items()) if memory_id != "M1")
    return {"cases": 1, "one_original_source_split": True, "retained_original_spans": len(kept),
            "earlier_assistant_turn_absent": True, "other_sources_unchanged": len(sources) - 1,
            "original_policy_sequence_preserved": True}


if __name__ == "__main__":
    print(json.dumps(run(), sort_keys=True, indent=2))
