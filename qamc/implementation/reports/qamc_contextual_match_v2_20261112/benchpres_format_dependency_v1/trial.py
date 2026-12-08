"""Separate writer cost from formatting cost and test reuse of the original selector."""

from collections import Counter
from pathlib import Path
from runpy import run_path
import json
import sys

from markdown_it import MarkdownIt
from qamc.common import sha
from qamc.transport_helpers import read_reference


HERE = Path(__file__).resolve().parent
REPO = Path(sys.argv[1]).resolve()
FRESH = run_path(str(HERE.parent / "benchpres_fresh_external_extension_v1/trial.py"))
SOURCE = FRESH["RUN"]
RESEARCH_REPORTS = FRESH["REPORTS"]
RUN = SOURCE.with_name(HERE.name)
PRIVATE = RUN / "private"
TRANSFER = FRESH["TRANSFER"]
RENDERER = HERE.parent / "b2_packet_state_policy_v1/runtime_core.py"
RENDER = run_path(str(RENDERER))
ARMS = ("qamc", "des2gen", "plain", "explicit_format")


def read(path):
    return json.loads(path.read_bytes())


def receipts(tag, arm):
    for record in sorted((SOURCE / tag / "visible").glob("*/record.json")):
        payload = read(record)
        if payload["unit"]["method"] != arm:
            continue
        request = read(record.with_name("request.json"))
        assert payload["status"] == "OK" and sha(request) == payload["request_sha256"]
        yield payload["unit"]["root_id"], request, read(record.with_name("response.json"))["answer"]


def explicit_format(card, decisions, answer):
    from entry import route

    task, sources = card["task"], card["sources"]
    if route(task) != "correspondence" or not RENDER["WRITING"].search(task["query"]):
        return answer
    if any(RENDER["DENIAL"].search(text) for text in
           (task["query"], task["current_context"], *(s["text"] for s in sources))):
        return answer
    approved = {d["memory_id"] for d in decisions if d["decision"] == "Apply"}
    uses = {s["memory_id"]: "Use bold text for key points." for s in sources if s["memory_id"] in approved
            and RENDER["EMPHASIS"].search(s["text"]) and not RENDER["NEGATED"].search(s["text"])}
    packet = dict(task=task, history=sources, uses={"expression": uses})
    rendered, offsets = RENDER["render_expression"](answer, packet)
    if offsets:
        start, stop = offsets
        assert rendered[:start] + rendered[start + 2:stop + 2] + rendered[stop + 4:] == answer
        assert len(rendered.encode()) == len(answer.encode()) + 4
        assert any(t.type == "strong_open" for b in MarkdownIt("commonmark").parse(rendered)
                   for t in (b.children or []))
    else:
        assert rendered == answer
    return rendered


def evidence():
    cards, cases, protocol = FRESH["enrollment"]()
    settled = read(SOURCE / "private/RESULT.json")
    source_pin = read(SOURCE / "private/FROZEN.json")
    assert source_pin["service"] == read_reference()[1]
    assert {uid for uid, *_ in source_pin["cards"]} == cards.keys()
    rows = {(r["uid"], r["method"]): r for r in settled["rows"]}
    selectors = {u: (wire, text) for u, wire, text in receipts("D2GSelector", "des2gen")}
    writers = {u: (wire, text) for u, wire, text in receipts("LetterActor", "des2gen")}
    assert len(cards) == len(selectors) == len(writers) == 17
    totals = {}
    for slot in settled["ledger"]:
        unit = slot["unit"]
        stage = unit["stage"]
        arm = unit["method"].split("/")[0]
        acc = totals.setdefault(stage + "/" + arm, Counter())
        acc.update(requests=1, tokens=slot["usage"]["total_tokens"])
    tokens = lambda tag, arm: totals[f"{tag}/{arm}"]["tokens"]
    cost = dict(qamc=tokens("QAMCSelector", "qamc") + tokens("LetterActor", "qamc"),
                plain=tokens("D2GSelector", "des2gen") + tokens("LetterActor", "des2gen"),
                formatting_preparation=tokens("FormatRoute", "format") + tokens("FormatProposal", "format"))
    native = FRESH["native"]
    notes, grade, targets = {}, {}, []
    for u, card in cards.items():
        task = FRESH["public"](card)
        decision, prompts = FRESH["des2gen"], FRESH["D2G"]
        prior_select_wire, raw = selectors[u]
        assert decision.decision_request(task, prompts) == prior_select_wire
        decisions = decision.parse_decisions(task, raw)
        wire, draft = writers[u]
        assert dict(decision.generator_request(task, prompts, decisions)["request"], temperature=1.0) == wire
        original = rows[u, "des2gen"]
        enhanced = original["answer"]
        simple = explicit_format(card, decisions, draft)
        qamc = rows[u, "qamc"]
        notes[u] = {"enhanced_changed": draft != enhanced, "simple_changed": draft != simple,
                    "simple_matches_enhanced": enhanced == simple, "stratum": card["stratum"]}
        grade[u] = {"qamc": native(qamc["score"]), "des2gen": native(original["score"])}
        for arm, text in (("plain", draft), ("explicit_format", simple)):
            grade[u][arm] = None
            if text == enhanced:
                grade[u][arm] = grade[u]["des2gen"]
            elif text == qamc["answer"]:
                grade[u][arm] = grade[u]["qamc"]
            else:
                targets.append(dict(uid=u, method=arm, actor_status="OK", answer=text, score=None))
    wires, _ = TRANSFER.grading_jobs("BenchPreS", targets, cases, protocol)
    exact = {}
    for directory in (SOURCE / "BenchAttrs", SOURCE.with_name("des2gen_routed_expression_v1") / "BenchAttrs"):
        for path in (directory / "visible").glob("*/record.json"):
            row = read(path)
            if row["status"] == "OK" and row["reference_config_sha256"] == source_pin["service"]:
                exact[row["request_sha256"]] = path
    known = {key: exact[sha(wire)] for key, wire in wires.items() if sha(wire) in exact}
    pin = dict(service=source_pin["service"], source=sha(settled), limits={"BenchAttrs": len(wires)-len(known)},
               inputs=[[list(key), sha(wire), key in known] for key, wire in sorted(wires.items())],
               code={p.name: sha(p.read_bytes()) for p in (HERE / "trial.py", HERE / "PROTOCOL.md", RENDERER)})
    return cards, cases, protocol, targets, grade, notes, totals, cost, known, pin


def execute(cards, cases, protocol, targets, grade, notes, totals, cost, known, pin):
    cls = run_path(str(RESEARCH_REPORTS / "scoped_constructive_planning_v1/study.py"))["Dispatch"]
    cls.__init__.__globals__.update(RUN=RUN, PRIVATE=PRIVATE)
    dispatch = cls(pin)

    def scoring(wires):
        o = {}
        for key, path in known.items():
            assert read(path.with_name("request.json")) == wires[key]
            o[key] = {"status":"OK", "answer":read(path.with_name("response.json"))["answer"],
                      "request_sha256":sha(wires[key])}
        fresh = {(u, a + "/" + f): wire for (u,a,f), wire in wires.items() if (u,a,f) not in known}
        receipts = dispatch.stage("BenchAttrs", fresh)
        return {key: o[key] if key in o else receipts[key[0],key[1]+"/"+key[2]] for key in wires}

    if targets:
        TRANSFER.grade("BenchPreS", targets, cases, protocol, scoring)
    for r in targets:
        grade[r["uid"]][r["method"]] = FRESH["native"](r["score"])
    metrics = {}
    for region in ("all", "additional_profiles", "same_profile"):
        selected = [u for u in cards if region == "all" or cards[u]["stratum"] == region]
        metrics[region] = {}
        for other in ARMS[1:]:
            cells = [(grade[u]["qamc"], grade[u][other]) for u in selected]
            complete = [(x,y) for x,y in cells if x is not None and y is not None]
            bounds = [FRESH["SCORE"]["delta_bounds"](x["joint"] if x is not None else None,
                        y["joint"] if y is not None else None) for x,y in cells]
            metrics[region][other] = dict(assigned=len(selected), paired=len(complete),
                full_denominator_bounds=[sum(a[i] for a in bounds) for i in range(2)],
                paired_scores={arm:sum((Counter(row[pos]) for row in complete), Counter())
                               for pos,arm in enumerate(("qamc",other))})
    summary = dict(verified_writer_dependencies=len(cards), generation_tokens=cost, phases=totals,
                   changed={k:sum(n[k] for n in notes.values()) for k in
                            ("enhanced_changed","simple_changed","simple_matches_enhanced")},
                   new_grading_requests=len(dispatch.ledger), reused_grading_requests=len(known),
                   new_grading_tokens=sum((r.get("usage") or {}).get("total_tokens",0)
                                          for r in dispatch.ledger), metrics=metrics)
    return dict(summary=summary, targets=targets, notes=notes, ledger=dispatch.ledger)


def main():
    params = evidence()
    cards, _, _, targets, _, notes, _, cost, known, pin = params
    cls = run_path(str(RESEARCH_REPORTS / "scoped_constructive_planning_v1/study.py"))["Dispatch"]
    probe = cls.__init__.__globals__["PROBE"]
    PRIVATE.mkdir(mode=0o700, parents=True, exist_ok=True)
    with probe.runner_lock(RUN/"runner.lock"):
        probe.freeze(PRIVATE/"FROZEN.json", pin)
        if sys.argv[2] == "prepare":
            print(json.dumps(dict(letters=len(cards), grades=pin["limits"]["BenchAttrs"],
                archive_exact=len(known), grade_targets=len(targets), tokens=cost,
                triggers={key:sum(n[key] for n in notes.values()) for key in
                          ("enhanced_changed","simple_changed","simple_matches_enhanced")}, freeze=sha(pin))))
            return
        result = PRIVATE/"RESULT.json"
        if sys.argv[2] == "run" and not result.exists():
            probe.freeze(result,execute(*params))
        print(json.dumps(read(result)["summary"],indent=2))


if __name__ == "__main__":
    main()
