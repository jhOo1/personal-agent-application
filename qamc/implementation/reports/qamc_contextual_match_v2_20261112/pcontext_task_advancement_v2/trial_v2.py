"""Run Direct, shared-plan free delivery, and shared-plan assembled delivery."""
import argparse
import ast
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import subprocess
from typing import Any

from delivery import ASSEMBLED, ORDINARY, PLAN, compile_delivery, make_frontier
from advancement import validate_answers
from proposals.qamc_protocol_alignment.sampling import sampling_key
from qamc.bace.runtime import runner_lock
from qamc.common import canonical, parse_object, sha, token_estimate
from qamc.transport_helpers import read_reference
from trial import AUTHOR, CASES, CASE_TYPE, DIMENSIONS, LOGS, REVISION
from trial import LongContextSampler, author_pass1, case_questions, fill, freeze, read, read_receipts

HERE = Path(__file__).resolve().parent
RUN = HERE.parents[2] / "runs" / HERE.parent.name / HERE.name
PRIVATE = RUN / "private"
TRANSPORT = RUN / "transport"
ARMS = ("DIRECT", "FREE", "ASSEMBLED")
SETTINGS = {
    "Plan": ("qwen3.8-flash", 16384),
    "Actor": ("qwen3.8-flash", 16384),
    "Grade": ("gpt-4.1", 24576),
}
REQUEST_CAP = 21
ACTIVE = {"UNISSUED", "PENDING_DELIVERY_UNKNOWN"}


def load_author(checkout):
    def git(*args):
        return subprocess.check_output(["git", "-C", str(checkout), *args], text=True)

    def blob(path):
        return git("show", f"{REVISION}:{path}")

    if git("rev-parse", "HEAD").strip() != REVISION:
        raise ValueError("wrong author revision")
    tree = ast.parse(blob(f"{AUTHOR}/generator.py"))
    nodes = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "strip_to_raw_logs"]
    assert len(nodes) == 1
    local = {"Any": Any}
    exec(compile(ast.Module(body=nodes, type_ignores=[]), "pinned_author_formatter", "exec"), local)
    prompt = blob(f"{AUTHOR}/prompt.txt")
    first = prompt.index("PASS 1 — ANSWERING")
    second = prompt.index("PASS 2 — SCORING")
    prompts = {"pass1": prompt[:second], "pass2": prompt[:first] + prompt[second:]}
    paths = sorted(p for p in git("ls-tree", "-r", "--name-only", REVISION, CASES).splitlines()
                   if p.endswith("_test_cases.json"))[:3]
    inputs, scoring, mapping, source_totals = {}, {}, {}, Counter()
    for i, path in enumerate(paths, 1):
        name = Path(path).name.removesuffix("_test_cases.json")
        root = f"DEV{i}"
        rows = json.loads(blob(path))
        verifies = json.loads(blob(path.replace("_test_cases.json", "_test_cases_verification.json")))
        verdicts = {r["test_case_id"]: r["overall_verdict"] for r in verifies["evaluations"]}
        visible, eligible, by_id = [], [], {}
        for raw in rows["test_cases"]:
            if raw["type"] != CASE_TYPE:
                continue
            verdict = verdicts[raw["id"]]
            source_totals[verdict] += 1
            if verdict == "REJECTED":
                continue
            if verdict not in {"VERIFIED", "FLAGGED"}:
                raise ValueError("unrecognized author eligibility")
            token = f"Item-{len(eligible)+1:02d}"
            by_id[token] = {"author_id": raw["id"], "verification": verdict}
            visible.append({"id": token, "type": raw["type"], "question": raw["question"],
                            "framing": raw["framing"], "difficulty": raw["difficulty"]})
            eligible.append(dict(raw, id=token))
        logs = local["strip_to_raw_logs"](json.loads(blob(f"{LOGS}/{name}_app_logs.json")))
        inputs[root] = {"logs": logs, "cases": {"test_cases": visible}}
        scoring[root] = {"cases": dict(rows, test_cases=eligible),
                          "fragments": json.loads(blob(f"{LOGS}/{name}_verified_fragments.json"))}
        mapping[root] = by_id
    assert source_totals == {"VERIFIED": 32, "FLAGGED": 6, "REJECTED": 5}
    assert sum(map(len, mapping.values())) == 38
    return prompts, inputs, scoring, mapping, dict(source_totals)


def public_wire(stage, system, user):
    model, cap = SETTINGS[stage]
    return dict(model=model, messages=[{"role": "system", "content": system},
                                     {"role": "user", "content": user}],
                stream=True, stream_options={"include_usage": True}, temperature=0.0, max_tokens=cap)


def grade_prompt(prompts, source, answers):
    return fill(prompts["pass2"], {
        "{{INSERT_VERIFIED_FRAGMENTS_JSON_HERE}}": source["fragments"],
        "{{INSERT_FULL_TEST_CASES_JSON_HERE}}": source["cases"],
        "{{INSERT_PASS_1_ANSWERS_JSON_HERE}}": {"metadata": {"model_used": SETTINGS["Actor"][0]},
                                               "answers": list(answers.values())},
    })


def submit(name, jobs, service):
    if not jobs:
        return {}
    model, cap = SETTINGS[name]
    protocol = {"experiment": HERE.name, "model": model, "concurrency": 3, "spacing_seconds": 3.2,
                "stages": {name: {"max_tokens": cap, "temperature": 0.0}}, "automatic_retries": 0}
    manifest = {"protocol": protocol, "units": [
        {"unit": {"stage": name, "root_id": root, "method": arm, "replicate": 1, "protocol_sha256": sha(protocol)},
         "request": jobs[root, arm]} for root, arm in sorted(jobs, key=lambda key: sha([name, *key]))
    ]}
    freeze(PRIVATE / f"{name}_MANIFEST.json", manifest)
    sampler = LongContextSampler(TRANSPORT, manifest)
    control = sampler.control

    def cooldown():
        with control.lock:
            control.db.execute("UPDATE dispatch SET cooldown_until=MAX(cooldown_until,?) WHERE id=1",
                               (control.clock() + 60,))
            control.db.commit()

    def perform(job):
        u = job["unit"]
        folder = sampler.root / "visible" / sampling_key(u)
        if (folder / "record.json").exists():
            return
        with control.lock:
            hard = control.db.execute("SELECT hard_stop FROM dispatch WHERE id=1").fetchone()[0]
        if hard or (sampler.root / "STOP").exists():
            return
        try:
            sampler.perform(u, job["request"])
        except RuntimeError:
            pass

    try:
        if sampler.reference_sha != service:
            raise ValueError("frozen service configuration differs")
        sampler.control.cooldown = cooldown
        with ThreadPoolExecutor(max_workers=3) as pool:
            list(pool.map(perform, manifest["units"]))
        raw = read_receipts(sampler, manifest)
    finally:
        sampler.close()
    print(name, dict(Counter(s for s, _ in raw.values())), flush=True)
    return raw


def unsettled(receipts):
    return any(status in ACTIVE for status, _ in receipts.values())


def parse_grade(text, sent):
    packet = parse_object(text)
    if not isinstance(packet.get("evaluations"), list):
        raise ValueError("expected evaluations")
    result, seen = {}, set()
    for entry in packet["evaluations"]:
        if not isinstance(entry, dict):
            continue
        u = entry.get("test_case_id")
        if not isinstance(u, str) or u not in sent:
            continue
        if u in seen:
            result.pop(u, None)
            continue
        seen.add(u)
        val = entry.get("score_value")
        if type(val) not in (int, float) or not 0 <= val <= 1:
            continue
        dims = entry.get("type_5_dimensions")
        flags = entry.get("failure_modes")
        result[u] = {
            "score": val, "verdict": entry.get("score"),
            "dimensions": {n: dims[n] for n in DIMENSIONS
                           if isinstance(dims, dict) and type(dims.get(n)) is int and 0 <= dims[n] <= 5},
            "penalties": {k: v for k, v in flags.items() if type(v) in (int, bool) and bool(v)}
            if isinstance(flags, dict) else {},
        }
    return result


def drive(prompts, inputs, sources, mapping, service):
    plans = submit("Plan", {(root, "SHARED"): public_wire("Plan", PLAN, canonical(entry))
                            for root, entry in inputs.items()}, service)
    if unsettled(plans):
        return None
    plan_records, jobs = {}, {}
    for root, entry in inputs.items():
        body = author_pass1(prompts, entry)
        jobs[root, "DIRECT"] = public_wire("Actor", "Follow the author's answering instructions.", body)
        status, raw = plans[root, "SHARED"]
        frontier, invalid = {}, set(case_questions(entry))
        if status == "OK":
            try:
                frontier, invalid = make_frontier(raw, case_questions(entry), entry["logs"])
            except ValueError:
                pass
            shared = body + "\n\nSHARED WORK PLAN\n" + canonical(frontier)
            jobs[root, "FREE"] = public_wire("Actor", ORDINARY, shared)
            jobs[root, "ASSEMBLED"] = public_wire("Actor", ASSEMBLED, shared)
        plan_records[root] = {"status": status, "frontier": frontier, "ordinary_fallback": sorted(invalid)}
    freeze(PRIVATE / "FRONTIER.json", plan_records)
    actors = submit("Actor", jobs, service)
    if unsettled(actors):
        return None
    answers, invalid_delivery = {}, {}
    for k, (status, raw) in actors.items():
        if status != "OK":
            continue
        root, arm = k
        try:
            expected = case_questions(inputs[root])
            if arm == "ASSEMBLED":
                answers[k], invalid_delivery[k] = compile_delivery(raw, expected, plan_records[root]["frontier"])
            else:
                answers[k] = validate_answers(raw, expected)
        except ValueError:
            continue
    judged = submit("Grade", {
        k: public_wire("Grade", "Score the supplied answers using the author rubric.",
                       grade_prompt(prompts, sources[k[0]], part))
        for k, part in answers.items() if part
    }, service)
    if unsettled(judged):
        return None
    scores = {}
    for k, (status, text) in judged.items():
        if status == "OK":
            try:
                scores[k] = parse_grade(text, answers[k])
            except ValueError:
                continue
    result = []
    for root, case_map in mapping.items():
        for arm in ARMS:
            k = root, arm
            for uid, row in case_map.items():
                value = plan_records[root]["frontier"].get(uid)
                states = [s["status"] for s in value["steps"]] if value else []
                result.append({
                    "root": root, "case": uid, "verified": row["verification"], "arm": arm,
                    "plan_states": states,
                    "answer": answers.get(k, {}).get(uid), "score": scores.get(k, {}).get(uid),
                    "assembly_error": uid in invalid_delivery.get(k, set()),
                    "actor_status": actors.get(k, ("NO_PLAN",))[0],
                    "grade_status": judged.get(k, ("NO_ANSWER",))[0],
                })
    return result


def ledger():
    rows = [read(p) for p in TRANSPORT.glob("visible/*/record.json")]
    assert len(rows) <= REQUEST_CAP and not any(r["automatic_retries"] for r in rows)
    return dict(requests=len(rows), statuses=dict(Counter(r["status"] for r in rows)),
                stages=dict(Counter(r["unit"]["stage"] for r in rows)),
                tokens=sum((r.get("usage") or {}).get("total_tokens", 0) for r in rows),
                unknown_usage=sum((r.get("usage") or {}).get("total_tokens") is None for r in rows))


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("freeze", "run", "ledger"))
    cli.add_argument("checkout", nargs="?", type=Path)
    args = cli.parse_args()
    if args.action == "ledger":
        print(json.dumps(ledger(), indent=2))
        return
    if not args.checkout:
        cli.error("pinned author checkout required")
    with runner_lock(RUN / "runner.lock"):
        prompts, inputs, grades, mapping, totals = load_author(args.checkout)
        _, service = read_reference()
        estimate = {
            root: [token_estimate(canonical(entry)), token_estimate(author_pass1(prompts, entry)),
                   token_estimate(grade_prompt(prompts, grades[root], {}))]
            for root, entry in inputs.items()
        }
        freeze(PRIVATE / "INPUTS.json", inputs)
        freeze(PRIVATE / "EVALUATOR.json", grades)
        freeze(PRIVATE / "CASE_MAP.json", mapping)
        freeze(PRIVATE / "REGISTRATION.json", {
            "author": REVISION, "source_totals": totals,
            "inputs": sha(inputs), "grades": sha(grades), "map": sha(mapping), "prompts": sha(prompts),
            "service": service, "settings": {k:list(v) for k,v in SETTINGS.items()},
            "cap": REQUEST_CAP, "input_estimates_before_plan_and_answer": estimate,
            "program": sha(Path(__file__).read_bytes()), "compiler": sha((HERE/"delivery.py").read_bytes()),
            "protocol": sha((HERE / "PROTOCOL.md").read_bytes()),
        })
        if args.action == "freeze":
            print(json.dumps({"allocated": {r: len(u) for r,u in mapping.items()}, "input_estimates": estimate}, indent=2))
        elif not (PRIVATE / "SETTLED.json").exists():
            rows = drive(prompts, inputs, grades, mapping, service)
            if rows is not None:
                freeze(PRIVATE / "SETTLED.json", rows)
        print(json.dumps(ledger(), indent=2))


if __name__ == "__main__":
    main()
