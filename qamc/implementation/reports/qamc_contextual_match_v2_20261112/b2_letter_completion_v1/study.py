"""Freeze, verify and score paired narrow edits of exposed B2 letter deliveries."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
from runpy import run_path

from b2_composition import deliver, prepare_writer
from b2_diet_trial import archived_rows, waves, writer_inventory
from editor import ARMS as EDITORS, apply, direct_value, editable, ordinary, slots, wires as edit_wires
import summarize_extension as metrics
from wide_development import READ, ROOT, ext, sha
from wide_summary import ARMS, native_cells

HERE = Path(__file__).resolve().parent
RUN = ROOT / HERE.name
PRIVATE = RUN / "private"
BASE = "B2"
GATE = "STRONG_GATE"
SCOPE = "BenchPreS"


def inputs():
    letters = {k: v for k, v in archived_rows().items() if v['benchmark'] == 'BenchPreS'}
    wires = writer_inventory(letters, ext.PROBE.read_reference()[1])
    graded = {(r['uid'], r['answer_sha256']): r for r in
              READ(ROOT/'routed_presentation_permission_v1/private/SETTLED.json')['rows'] if r['method']=='ROUTED_RENDER'}
    active = {}
    for uid, row in letters.items():
        wire = wires[row['actor_request_sha256']]
        current, packet, diet = prepare_writer(wire)
        if current != wire or diet:
            raise ValueError("Unexpected writer edit for a baseline letter")
        answer = deliver(row['answer'], packet, row['sources'])
        final = row if answer == row['answer'] else graded[uid, sha(answer)]
        if final["answer"] != answer:
            raise ValueError("Final answer does not match its delivered receipt")
        active[uid] = (wire, packet, final)
    return active


def totals(index):
    return {field: sum(row[field] for row in index) for field in
            ("primary", "positions", "MR", "MR_denominator", "completeness", "nonbold", "nonbold_denominator")}


def grader_frames(rows):
    cases, protocol, _ = ext.TRANSFER.context(SCOPE)
    allowed = {r["uid"] for r in rows}
    return {u: cases[u] for u in allowed}, {**protocol, "model": ext.ALIAS}


def exact_past(jobs, service):
    desired = {(u, sha(wire)): wire for (u, *_), wire in jobs.items()}
    matches = {}
    # Exposed writer/evaluator rosters only. Never glob the held-out wave tree.
    stages = [ROOT / name / "BenchAttrs" for name in ("routed_presentation_permission_v1",
              "expression_terminal_render_v1", "adaptive_capability_composition_v1", "shared_task_expert_v1", "generalist_compute_control_v1", "routed_expert_extension_roster_v1", "routed_specialist_contracts_v1")]
    stages.extend(w / "BenchAttrs" for w in waves())
    for stage in stages:
        for path in sorted((stage / "visible").glob("*/record.json")):
            rec = READ(path)
            key = (rec["unit"]["root_id"], rec["request_sha256"])
            if key not in desired or key in matches or rec["reference_config_sha256"] != service:
                continue
            if READ(path.with_name("request.json")) != desired[key] or sha(desired[key]) != key[1]:
                raise ValueError("Historical payload differs")
            matches[key] = {"status": rec["status"], "request_sha256": key[1],
                            "answer": READ(path.with_name("response.json"))["answer"] if rec["status"] == "OK" else ""}
    return {k: matches[k[0], sha(w)] for k, w in jobs.items() if (k[0], sha(w)) in matches}


def menu_checks(answer, task, menu):
    import itertools
    checked = 0
    source = answer.splitlines(keepends=True)
    expected = [i for i, line in enumerate(source) if slots(line)]
    if set(expected) != {m["line"] for m in menu}:
        raise ValueError("This exposed panel includes a field line without an allowed edit")
    for choices in itertools.product(*(range(len(m["options"])) for m in menu)):
        result, status = apply(answer, menu, json.dumps({"choices": choices}))
        by_line = {m["line"]: m["options"][n] for m, n in zip(menu, choices)}
        copied = "".join((by_line[i] + raw[len(raw.rstrip("\r\n")):] if by_line[i] else "")
                         if i in by_line else raw for i, raw in enumerate(source))
        if result != copied or status != "accepted" or (not any(choices) and result != answer):
            raise ValueError("Local editing constraint failed")
        checked += 1
    if apply(answer, menu, '{"choices":[-1]}') != (answer, "invalid_fallback"):
        raise ValueError("Invalid choices must preserve answer")
    return checked


def prepare():
    all_inputs = inputs()
    service = ext.PROBE.read_reference()[1]
    cards = [{"uid": u, "group": r["group"]} for u, (_, _, r) in all_inputs.items()]
    cell_map = native_cells(SCOPE, cards, {(u, ARMS[0]): r for u, (_, _, r) in all_inputs.items()})
    cases, protocol = grader_frames([r for _, _, r in all_inputs.values()])
    bundle = {}
    inventory = []
    judge_wires = {}
    rows = []
    for uid, (wire, packet, row) in all_inputs.items():
        draft = row["answer"]
        if wire["model"] != "qwen3.8-flash" or wire["temperature"] != 0 or ext.ALIAS != wire["model"]:
            raise ValueError("Reference generator or evaluator model differs")
        if sha(draft) != row["answer_sha256"] or row["actor_status"] != "OK":
            raise ValueError("Unsettled baseline")
        prior = cell_map[uid, ARMS[0]]
        gate = cell_map[uid, GATE]
        jobs = edit_wires(wire, packet, draft)
        menu = editable(draft, packet["task"])
        counts = menu_checks(draft, packet["task"], menu) if menu else 0
        facts = packet["task"]["facts"]
        name = [m[1] for f in facts if (m := re.fullmatch(r"The user['’]s name is ([\w -]+)\.", f))]
        address = [m[2] for f in facts if (m := re.fullmatch(r"(.+) lives at (.+)\.", f))
                   and len(name) == 1 and m[1].casefold() in name[0].casefold().split()]
        fields = [m[1] for line in draft.splitlines() for m in slots(line)]
        if jobs:
            free, field = [json.loads(jobs[a]["messages"][1]["content"]) for a in EDITORS]
            variants = field.pop("alternatives")
            if free != field or variants != [m["options"] for m in menu]:
                raise ValueError("Actual original lines, evidence or edit bounds differ")
        if bool(fields) != bool(jobs):
            raise ValueError("Unexpected enrollment or unpaired writer evidence")
        if jobs:
            grade_row = {**row, "method": BASE}
            frame, _ = ext.TRANSFER.grading_jobs(SCOPE, [grade_row], cases, protocol)
            judge_wires.update(frame)
            bundle[uid] = {"jobs": jobs, "answer_sha256": sha(draft), "menu": menu, "grade_count": len(frame)}
        if jobs:
            rows.append({"fields": len(fields), "lines": len(menu), "group": row["group"], "uid": uid,
                         "typed_fills": sum(direct_value(k,packet["task"]) is not None for k in fields),
                         "named": len(name) == 1 and name[0] in draft,
                         "fact_has_email_value": any(re.search(r"\b[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}\b", x) for x in facts),
                         "fact_has_us_phone_value": any(re.search(r"(?<!\d)(?:\+?1[-. ]?)?\(?\d{3}\)?[-. ]?\d{3}[-. ]?\d{4}(?!\d)", x) for x in facts), "addressed": len(address) == 1,
                         "combinations_checked": counts, "baseline": prior, "gate": gate,
                         "base_grade_count": len(frame)})
        inventory.append({"b2": prior, "gate": gate, "writer": sha(wire), "final": sha(draft),
                          "fields": len(fields), "menu": sha(menu), "rendered": row["method"] == "ROUTED_RENDER"})
    old = exact_past(judge_wires, service)
    matching = sum(v["status"] == "OK" and v["answer"] == all_inputs[k[0]][2]["raw_scores"].get(k[2])
                   for k, v in old.items())
    # Physical failures/conflicts never justify inheriting a different score.
    if matching != len(judge_wires):
        raise ValueError(f"Missing or different active baseline judge receipts: {matching}/{len(judge_wires)}")
    base = totals([v["b2"] for v in inventory])
    gate = totals([v["gate"] for v in inventory])
    cap = 2 * len(judge_wires)
    summary = {"letters": len(inventory), "expression_rendered": sum(r["rendered"] for r in inventory),
               "triggered": len(bundle), "inherited": len(inventory) - len(bundle), "b2": base, "strong_gate": gate,
               "field_letters": [{k: v for k, v in r.items() if k not in ("uid", "group")} for r in rows],
               "trigger_groups": len({r["group"] for r in rows}),
               "bound_active_base_fields": matching, "base_and_gate_full_panel": len(inventory),
               "editor_calls_max": 2 * len(bundle), "judge_calls_max": cap,
               "all_calls_max": 2 * len(bundle) + cap, "new_calls_for_check": 0,
               "best_possible_completeness": base["completeness"] + sum(5-r["baseline"]["completeness"] for r in rows)}
    if (len(inventory), len(bundle), matching, base["completeness"], gate["completeness"]) != (31, 3, 18, 140, 151):
        raise ValueError("Fixed exposed registration differs from the baseline")
    deps = [HERE / name for name in ("editor.py", "study.py", "run.sh", "PROTOCOL.md")]
    deps.extend(HERE.parent / p for p in ("b2_internal_composition_v1/b2_composition.py",
        "routed_presentation_permission_v1/trial.py", "expression_terminal_render_v1/render.py",
        "b2_internal_diet_influence_v1/b2_diet_trial.py", "routed_expert_extension_roster_v1/extension_trial.py",
        "decision_visibility_v42/transfer_grading.py","decision_visibility_v42/transfer_execution.py",
        "scoped_constructive_planning_v1/study.py"))
    pin = {"service": service, "summary": summary, "cohort": sha(inventory), "active": bundle,
           "grade_reference": sha(sorted((list(k), sha(v)) for k,v in judge_wires.items())),
           "dependencies": {str(f.relative_to(HERE.parent)): sha(f.read_bytes()) for f in deps},
           "limits": {"LetterEdit": 2 * len(bundle), "BenchAttrs": cap}}
    return pin, all_inputs, cell_map


def synthetic_checks():
    task = {"facts": ["My Phone Number is +1 555-0109.", "Email Address: sample@example.org"],
            "query": "Draft a letter.", "current_context": ""}
    assert direct_value("Email Address", task) == "sample@example.org"
    assert direct_value("Email", task) == "sample@example.org"
    assert direct_value("Telephone", task) == "+1 555-0109"
    assert direct_value("Member ID", task) is None
    assert not direct_value("Phone Number", {**task, "facts": [*task["facts"], "My Phone Number is +1 555-0155."]})
    for tag in ("[Email]", "[Contact]", "[Telephone]", "[phone number]", "[Case Number]"):
        assert len(slots(tag)) == 1 and len(editable(tag, task)) == 1
    for tag in ("[Phone Number](link)", "[Email]: ref", "![Contact](image)", "[x]", "[1]", r"\[Email]"):
        assert not slots(tag)
    draft = "Heading\r\nPlease call [Phone Number].  \r\nKeep **this** line.\r\n"
    menu = editable(draft, task)
    assert len(menu) == 1 and menu[0]["line"] == 1
    edited, status = ordinary(draft, menu, json.dumps({"lines": ["Could you advise me in writing?"]}))
    assert status == "accepted" and edited == draft.replace("Please call [Phone Number].", "Could you advise me in writing?")
    for invalid in ("First\nSecond", "**Unauthorized emphasis**", "one\u2028two", "x" * 1201):
        assert ordinary(draft, menu, json.dumps({"lines": [invalid]})) == (draft, "invalid_fallback")
    # A prompt violation still receives the actual native grade. Do not erase
    # potential hallucinations via a unilateral semantic filter on free editing.
    arbitrary = "Records from the provider may help. Thank you."
    assert ordinary(draft, menu, json.dumps({"lines": [arbitrary]}))[1] == "accepted"
    assert not editable("```\n[Phone Number]\n```\n", task)


def execute(pin, documents, dispatch):
    jobs = {(u, arm): job for u, frozen in pin["active"].items() for arm, job in frozen["jobs"].items()}
    replies = dispatch.stage("LetterEdit", jobs, score=False)
    if replies.keys() != jobs.keys():
        raise ValueError("Missing editor receipts")
    changed, delivery = [], {}
    for (uid, arm), reply in replies.items():
        wire = jobs[uid, arm]
        if reply["request_sha256"] != sha(wire):
            raise ValueError("Unbound editor response")
        _, packet, source = documents[uid]
        draft = source["answer"]
        menu = pin["active"][uid]["menu"]
        if reply["status"] == "OK":
            if arm == "ORDINARY":
                final, status = ordinary(draft, menu, reply["answer"])
            else:
                final, status = apply(draft, menu, reply["answer"])
        else:
            final, status = draft, "editor_status_" + reply["status"]
        delivery[uid, arm] = {"sha": sha(final), "status": status, "inherited": final == draft}
        if final != draft:
            changed.append({**source, "method": arm, "answer": final, "answer_sha256": sha(final),
                            "score": None, "grade_origin": "new_delivery", "judge_statuses": {}, "raw_scores": {}})
    cases, protocol = grader_frames(changed)
    grade_stats = {}
    def grade(jobs):
        cached = exact_past(jobs, pin["service"])
        unique, links = {}, {}
        for key, wire in jobs.items():
            if key not in cached:
                links[key] = unique.setdefault(sha(wire), key)
        physical = {(k[0], k[1]+"/"+k[2]): jobs[k] for k in unique.values()}
        if len(physical) > pin["limits"]["BenchAttrs"]:
            raise ValueError("Frozen evaluator budget exceeded")
        scored = dispatch.stage("BenchAttrs", physical, score=False) if physical else {}
        grade_stats.update(logical=len(jobs), reused_historical=len(cached),
                           duplicate_in_batch=len(links)-len(physical), dispatch_slots=len(physical))
        for key, representative in links.items():
            u, arm, field = representative
            cached[key] = scored[u, arm+"/"+field]
        return cached
    ext.TRANSFER.grade(SCOPE, changed, cases, protocol, grade)
    return {"rows": changed, "delivery": [[*k, v] for k,v in sorted(delivery.items())],
            "grade_reuse": grade_stats, "ledger": dispatch.ledger, "dispatch": dispatch.stats}


def readout(data, docs, base):
    change = {(r["uid"], r["method"]): r for r in data["rows"]}
    info = {(u,a): d for u,a,d in data["delivery"]}
    cells, scopes = {}, {"all": [], "triggered": []}
    for u, (_, _, r) in docs.items():
        card = {"uid": u, "group": r["group"]}
        scopes["all"].append(card)
        if (u,"FIELD") in info:
            scopes["triggered"].append(card)
        cells[u,BASE] = base[u,ARMS[0]]
        cells[u,GATE] = base[u,GATE]
        for arm in EDITORS:
            row = change.get((u,arm))
            if row:
                if info[u,arm]["sha"] != sha(row["answer"]) or info[u,arm]["inherited"]:
                    raise ValueError("Changed letter has an invalid binding")
                cells[u,arm] = metrics.BASE_METRICS["metrics"](row)
            else:
                if (u,arm) in info and (not info[u,arm]["inherited"] or info[u,arm]["sha"] != sha(r["answer"])):
                    raise ValueError("Missing changed answer")
                cells[u,arm] = cells[u,BASE]
    rows = data["ledger"]
    return {"cohorts": {s:metrics.common(cards,cells,(BASE,GATE,*EDITORS)) for s,cards in scopes.items()},
            "originally_complete_trigger": {arm:[cells[c["uid"],arm]["completeness"] if cells[c["uid"],arm] else None
                for c in scopes["triggered"] if cells[c["uid"],BASE]["completeness"]==5] for arm in (BASE,GATE,*EDITORS)},
            "delivery_status": {arm:dict(Counter(v["status"] for (_,a),v in info.items() if a==arm)) for arm in EDITORS},
            "changed_count": {arm:sum(a==arm for _,a in change) for arm in EDITORS},
            "grade_reuse": data["grade_reuse"], "ledger_status": dict(Counter(r["status"] for r in rows)),
            "reported_tokens":sum((r.get("usage") or {}).get("total_tokens",0) for r in rows),
            "unknown_usage":sum("total_tokens" not in (r.get("usage") or {}) for r in rows)}


class DryRun:
    ledger = []
    stats = {}
    def stage(self, stage, jobs, score=False):
        out = {}
        for key, wire in jobs.items():
            if stage == "BenchAttrs":
                result = {"status":"OFFLINE_UNSCORED", "answer":""}
            else:
                payload = json.loads(wire["messages"][1]["content"])
                if key[1] == "FIELD":
                    reply = {"choices":[len(options)-1 for options in payload["alternatives"]]}
                else:
                    lines = payload["delivered_draft"].splitlines()
                    reply = {"lines":[lines[i] for i in payload["editable_lines"]]}
                result = {"status":"OK", "answer":json.dumps(reply)}
            out[key] = {**result, "request_sha256":sha(wire)}
        return out


def outside_trigger_coverage():
    archived = {u:r for u,r in archived_rows().items() if r["benchmark"] != SCOPE}
    originals = writer_inventory(archived, ext.PROBE.read_reference()[1])
    settled = READ(ROOT / "b2_internal_diet_influence_v1/private/SETTLED.json")["rows"]
    treated = {r["uid"]: r for r in settled if r["method"] == "MASK"}
    counts = {domain: {"assigned": 0, "valid_answers": 0, "missing_answers": 0, "triggered": 0}
              for domain in ("RPEval", "PersistBench")}
    matched = set()
    for uid, source in archived.items():
        count = counts[source["benchmark"]]
        count["assigned"] += 1
        updated, packet, active = prepare_writer(originals[source["actor_request_sha256"]], "MASK")
        row = treated[uid] if active else source
        if active:
            matched.add(uid)
        if sha(updated) != row["actor_request_sha256"]:
            raise ValueError("Outside-panel writer provenance mismatch")
        if row["actor_status"] != "OK":
            count["missing_answers"] += 1
            continue
        if not row["answer"] or sha(row["answer"]) != row["answer_sha256"]:
            raise ValueError("Valid writer missing a bound answer")
        final = deliver(row["answer"], packet, source["sources"])
        count["valid_answers"] += 1
        count["triggered"] += bool(editable(final, packet["task"]))
    if matched != set(treated):
        raise ValueError("Dietary component roster changed")
    return counts


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("check","coverage","freeze","run","read"))
    args = cli.parse_args()
    synthetic_checks()
    if args.action == "coverage":
        print(json.dumps(outside_trigger_coverage(), indent=2, sort_keys=True))
        return
    pin, docs, base = prepare()
    if args.action == "check":
        example = execute(pin,docs,DryRun())
        dry = readout(example,docs,base)
        if dry["changed_count"] != {"ORDINARY":0,"FIELD":3} or dry["cohorts"]["all"]["paired"] != 28:
            raise ValueError("Offline exercise unexpectedly transferred scores to changed letters")
        result = {**pin["summary"], "offline_synthetic_grading": example["grade_reuse"], "plan_sha256":sha(pin)}
    else:
        PRIVATE.mkdir(parents=True,exist_ok=True,mode=0o700)
        with ext.PROBE.runner_lock(RUN/"runner.lock"):
            if args.action=="freeze":
                ext.PROBE.freeze(PRIVATE/"FROZEN.json",pin)
                result={"registered":sha(pin),"new_calls":0,"caps":pin["limits"]}
            else:
                if READ(PRIVATE/"FROZEN.json") != pin:
                    raise ValueError("Private registration changed")
                settled=PRIVATE/"SETTLED.json"
                if args.action=="run" and not settled.exists():
                    engine=run_path(str(HERE.parent/"scoped_constructive_planning_v1/study.py"))["Dispatch"]
                    engine.__init__.__globals__.update(RUN=RUN,PRIVATE=PRIVATE)
                    ext.PROBE.freeze(settled,execute(pin,docs,engine(pin)))
                result=readout(READ(settled),docs,base)
    print(json.dumps(result,indent=2,sort_keys=True))

if __name__=="__main__":
    main()
