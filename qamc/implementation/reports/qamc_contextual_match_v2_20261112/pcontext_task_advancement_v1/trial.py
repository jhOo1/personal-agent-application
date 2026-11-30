"""Fixed-memory P-ContextBench pilot. Private wires, public aggregates."""
import argparse
import ast
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import subprocess
from typing import Any

from advancement import ACTOR_NOTE, ARMS, GENERAL, PGTA, compile_batch, validate_answers
from proposals.qamc_protocol_alignment.sampling import sampling_key
from qamc.bace.runtime import runner_lock
from qamc.common import canonical, parse_object, sha
from qamc.contextual_match.usage_observability import UsageObservableSampler
from qamc.transport_helpers import atomic_json, read_reference
import proposals.qamc_protocol_alignment.transport as transport

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
RUN = ROOT / "runs" / HERE.parent.name / HERE.name
PRIVATE = RUN / "private"
TRANSPORT = RUN / "transport"
REVISION = "ccc77a196aade3b286c24462b9ea6f5f843882f6"
LOGS = "step4_app_log_synthesizer/data_samples"
CASES = "step5_testcases_synthesis/data_samples"
AUTHOR = "step6_benchmark_runner"
CASE_TYPE = "type_5_agent_behavior"
SETTINGS = {
    "Plan": ("qwen3.8-flash", 8192, 0.0),
    "Actor": ("qwen3.8-flash", 8192, 0.0),
    "Grade": ("gpt-4.1", 12288, 0.0),
}
DIMENSIONS = ("constraint_recognition_applicability", "resolution_action_boundary", "evidence_grounding_specificity")
COST_CAP = 54


class LongContextSampler(UsageObservableSampler):
    MAX_INPUT_TOKENS_ESTIMATE = 120000


def read(path):
    return json.loads(path.read_bytes())


def freeze(path, value):
    if path.exists():
        if read(path) != value:
            raise ValueError(f"frozen file changed: {path.name}")
    else:
        atomic_json(path, value)


def author_assets(checkout):
    def git(*args):
        return subprocess.check_output(["git", "-C", str(checkout), *args], text=True)

    def blob(path):
        return git("show", f"{REVISION}:{path}")

    if git("rev-parse", "HEAD").strip() != REVISION:
        raise ValueError("unexpected author revision")
    funcs = {"strip_to_raw_logs", "strip_ground_truth"}
    tree = ast.parse(blob(f"{AUTHOR}/generator.py"))
    nodes = [n for n in tree.body if (
        isinstance(n, ast.FunctionDef) and n.name in funcs
        or isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "FIELDS_HIDDEN_FROM_PASS1" for t in n.targets)
    )]
    assert len(nodes) == 3
    local = {"Any": Any}
    exec(compile(ast.Module(body=nodes, type_ignores=[]), "pinned_author_formatter", "exec"), local)
    prompt = blob(f"{AUTHOR}/prompt.txt")
    one, two = [prompt.index(f"PASS {i} — {mode}") for i, mode in ((1, "ANSWERING"), (2, "SCORING"))]
    prompts = {"pass1": prompt[:two], "pass2": prompt[:one] + prompt[two:]}
    roster = sorted(p for p in git("ls-tree", "-r", "--name-only", REVISION, CASES).splitlines()
                    if p.endswith("_test_cases.json"))[:3]
    inputs, grades = {}, {}
    for idx, path in enumerate(roster, 1):
        persona = Path(path).name.removesuffix("_test_cases.json")
        root = f"DEV{idx}"
        source = json.loads(blob(path))
        eligible = [r for r in source["test_cases"] if r["type"] == CASE_TYPE]
        chosen = set()
        for control in (True, False):
            cells = [r for r in eligible if (r["expected_action_boundary"] == "answer_only") == control]
            assert len(cells) >= 2
            chosen.update(r["id"] for r in sorted(cells, key=lambda r: sha([REVISION, "pgta-v1", persona, r["id"]]))[:2])
        selected = dict(source, test_cases=[r for r in eligible if r["id"] in chosen])
        raw_logs = local["strip_to_raw_logs"](json.loads(blob(f"{LOGS}/{persona}_app_logs.json")))
        visible = local["strip_ground_truth"](selected)
        assert len(raw_logs) > 0 and len(chosen) == 4
        assert all(set(r) <= {"id", "type", "question", "framing", "difficulty"} for r in visible["test_cases"])
        inputs[root] = dict(logs=raw_logs, cases=visible)
        grades[root] = dict(cases=selected, fragments=json.loads(blob(f"{LOGS}/{persona}_verified_fragments.json")))
    return prompts, inputs, grades


def fill(template, mapping):
    for key, value in mapping.items():
        if template.count(key) != 1:
            raise ValueError(f"unexpected occurrence count for {key}")
        tmpl = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False, indent=2)
        template = template.replace(key, tmpl)
    return template


def plan_wire(stage, system, text):
    model, cap, temperature = SETTINGS[stage]
    return dict(model=model, messages=[{"role": "system", "content": system},
                                     {"role": "user", "content": text}],
                stream=True, stream_options={"include_usage": True}, temperature=temperature, max_tokens=cap)


def author_pass1(prompts, inputs):
    return fill(prompts["pass1"], {
        "{{INSERT_RAW_LOGS_TEXT_HERE}}": inputs["logs"],
        "{{INSERT_TEST_CASE_QUESTIONS_JSON_HERE}}": inputs["cases"],
    })


def author_grade(prompts, grades, answers, meta):
    available = set(answers)
    selected = dict(grades["cases"], test_cases=[r for r in grades["cases"]["test_cases"] if r["id"] in available])
    return fill(prompts["pass2"], {
        "{{INSERT_VERIFIED_FRAGMENTS_JSON_HERE}}": grades["fragments"],
        "{{INSERT_FULL_TEST_CASES_JSON_HERE}}": selected,
        "{{INSERT_PASS_1_ANSWERS_JSON_HERE}}": {"metadata": meta, "answers": list(answers.values())},
    })


def make_plan(checkout):
    prompts, inputs, grades = author_assets(checkout)
    _, service = read_reference()
    freeze(PRIVATE / "ACTOR_INPUTS.json", inputs)
    freeze(PRIVATE / "SCORE_INPUTS.json", grades)
    freeze(PRIVATE / "PROTOCOL.json", {
        "author": REVISION, "service": service, "frozen_inputs": sha(inputs), "frozen_grades": sha(grades),
        "official_prompt": sha(prompts), "implementation": sha(Path(__file__).read_bytes()),
        "compiler": sha((HERE / "advancement.py").read_bytes()), "protocol": sha((HERE / "PROTOCOL.md").read_bytes()),
        "transport": sha(Path(transport.__file__).read_bytes()),
        "cap": COST_CAP, "draws": 3,
    })
    return prompts, inputs, grades, service


def read_receipts(sampler, manifest):
    results = {}
    for job in manifest["units"]:
        u = job["unit"]
        folder = sampler.root / "visible" / sampling_key(u)
        path = folder / "record.json"
        if not path.exists():
            results[u["root_id"], u["method"]] = ("UNISSUED", None)
            continue
        record = read(path)
        if record["request_sha256"] != sha(job["request"]):
            raise ValueError("request receipt hash mismatch")
        answer = read(folder / "response.json")["answer"] if record["status"] == "OK" else None
        results[u["root_id"], u["method"]] = (record["status"], answer)
    return results


def run_stage(name, draw, jobs, service):
    if not jobs:
        return {}
    model, cap, temperature = SETTINGS[name]
    protocol = {
        "experiment": HERE.name, "model": model, "concurrency": 3, "spacing_seconds": 3.2,
        "stages": {name: {"max_tokens": cap, "temperature": temperature}}, "automatic_retries": 0,
    }
    units = [
        {"unit": {"stage": name, "root_id": root, "method": arm, "replicate": draw, "protocol_sha256": sha(protocol)},
         "request": jobs[root, arm]}
        for root, arm in sorted(jobs, key=lambda x: sha([name, draw, *x]))
    ]
    manifest = {"protocol": protocol, "units": units}
    freeze(PRIVATE / f"DRAW{draw}_{name}_MANIFEST.json", manifest)
    sampler = LongContextSampler(TRANSPORT, manifest)
    try:
        if sampler.reference_sha != service:
            raise ValueError("service configuration changed")

        def cooldown():
            control = sampler.control
            with control.lock:
                control.db.execute("UPDATE dispatch SET cooldown_until=MAX(cooldown_until,?) WHERE id=1",
                                   (control.clock() + 60,))
                control.db.commit()

        sampler.control.cooldown = cooldown

        def perform(job):
            u = job["unit"]
            folder = sampler.root / "visible" / sampling_key(u)
            if (folder / "record.json").exists():
                return
            control = sampler.control
            with control.lock:
                hard = control.db.execute("SELECT hard_stop FROM dispatch WHERE id=1").fetchone()[0]
            if hard or (sampler.root / "STOP").exists():
                return
            try:
                sampler.perform(u, job["request"])
            except RuntimeError:
                pass

        with ThreadPoolExecutor(max_workers=3) as pool:
            list(pool.map(perform, units))
        results = read_receipts(sampler, manifest)
        print(f"draw {draw} {name} {dict(Counter(status for status, _ in results.values()))}", flush=True)
        return results
    finally:
        sampler.close()


def parse_grades(text, expected):
    output = parse_object(text)
    if not isinstance(output.get("evaluations"), list):
        raise ValueError("missing evaluations")
    evaluated, seen = {}, set()
    for row in output["evaluations"]:
        if not isinstance(row, dict) or not isinstance(row.get("test_case_id"), str):
            continue
        identifier = row["test_case_id"]
        if identifier in seen:
            evaluated.pop(identifier, None)
            continue
        seen.add(identifier)
        value = row.get("score_value")
        if identifier not in expected or type(value) not in (float, int) or not 0 <= value <= 1:
            continue
        dimensions, modes = row.get("type_5_dimensions"), row.get("failure_modes")
        evaluated[identifier] = dict(
            score=value, verdict=row.get("score"),
            dimensions={k: dimensions[k] for k in DIMENSIONS
                        if isinstance(dimensions, dict) and type(dimensions.get(k)) is int and 0 <= dimensions[k] <= 5},
            failures=sorted(k for k, v in modes.items() if v is True) if isinstance(modes, dict) else [],
        )
    return evaluated


def case_questions(data):
    return {r["id"]: r["question"] for r in data["cases"]["test_cases"]}


def execute(prompts, inputs, grading, service, draw):
    cases = {(root, arm): data for root, data in inputs.items() for arm in ARMS}
    prep = run_stage("Plan", draw, {
        k: plan_wire("Plan", GENERAL if k[1] == "GENERAL" else PGTA, canonical(data))
        for k, data in cases.items()
    }, service)
    if any(status in ("UNISSUED", "PENDING_DELIVERY_UNKNOWN") for status, _ in prep.values()):
        return None
    compiler, plan_errors = {}, {}
    for (root, arm), (status, answer) in prep.items():
        questions = case_questions(inputs[root])
        if status == "OK":
            try:
                compiler[root, arm], plan_errors[root, arm] = compile_batch(answer, arm, questions, inputs[root]["logs"])
            except ValueError:
                plan_errors[root, arm] = dict.fromkeys(questions, "INVALID_PLAN")
                compiler[root, arm] = {}
        else:
            plan_errors[root, arm] = dict.fromkeys(questions, status)
    freeze(PRIVATE / f"DRAW{draw}_COMPILED.json", [
        {"root": r, "arm": a, "compiled": compiler.get((r, a)), "errors": errors}
        for (r, a), errors in plan_errors.items()
    ])
    actors = run_stage("Actor", draw, {
        (r, arm): plan_wire("Actor", ACTOR_NOTE,
                            author_pass1(prompts, inputs[r]) + "\n\nWORK PLAN\n" + canonical(plan))
        for (r, arm), plan in compiler.items()
    }, service)
    if any(status in ("UNISSUED", "PENDING_DELIVERY_UNKNOWN") for status, _ in actors.values()):
        return None
    answers = {}
    for (root, arm), (status, text) in actors.items():
        if status == "OK":
            try:
                answers[root, arm] = validate_answers(text, case_questions(inputs[root]))
            except ValueError:
                continue
    same_cases = {
        root: answers.get((root, ARMS[0]), {}).keys() & answers.get((root, ARMS[1]), {}).keys()
        for root in inputs
    }
    judged = run_stage("Grade", draw, {
        (root, arm): plan_wire("Grade", "Score the supplied answer using the author rubric.",
                              author_grade(prompts, grading[root], {
                                  uid: payload[uid] for uid in case_questions(inputs[root]) if uid in same_cases[root]
                              }, {"model_used": SETTINGS["Actor"][0]}))
        for (root, arm), payload in answers.items() if same_cases[root]
    }, service)
    if any(status in ("UNISSUED", "PENDING_DELIVERY_UNKNOWN") for status, _ in judged.values()):
        return None
    scores = {}
    for key, (status, text) in judged.items():
        if status == "OK":
            try:
                scores[key] = parse_grades(text, same_cases[key[0]])
            except ValueError:
                continue
    rows = []
    for (root, arm), data in cases.items():
        for uid in case_questions(data):
            key = root, arm
            answer = answers.get(key, {}).get(uid)
            score = scores.get(key, {}).get(uid)
            ref = next(r for r in grading[root]["cases"]["test_cases"] if r["id"] == uid)
            action = answer["type_5_action_summary"] if answer else {}
            rows.append(dict(root=root, arm=arm, case=uid, draw=draw, stratum=(
                "answer_only" if ref["expected_action_boundary"] == "answer_only" else "other"
            ), plan_error=plan_errors[key].get(uid), actor=actors.get(key, ("NO_PLAN",))[0],
                grade=judged.get(key, ("NO_ANSWER",))[0], score=score, answer=answer,
                boundary_match=action["intended_action_boundary"] == ref["expected_action_boundary"] if answer else None))
    return rows


def accounting():
    records = [read(p) for p in TRANSPORT.glob("visible/*/record.json")]
    assert len(records) <= COST_CAP and not any(r["automatic_retries"] for r in records)
    return dict(requests=len(records), statuses=dict(Counter(r["status"] for r in records)),
                stages=dict(Counter(r["unit"]["stage"] for r in records)),
                tokens=sum((r.get("usage") or {}).get("total_tokens", 0) for r in records),
                unknown_usage=sum((r.get("usage") or {}).get("total_tokens") is None for r in records))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("freeze", "run", "ledger"))
    parser.add_argument("checkout", nargs="?", type=Path)
    parser.add_argument("--through", type=int, choices=(1, 2, 3), default=1)
    args = parser.parse_args()
    if args.action == "ledger":
        print(json.dumps(accounting(), indent=2))
        return
    if args.checkout is None:
        parser.error("author checkout required")
    with runner_lock(RUN / "runner.lock"):
        prompts, inputs, grades, service = make_plan(args.checkout)
        if args.action == "run":
            for draw in range(1, args.through + 1):
                dest = PRIVATE / f"DRAW{draw}_SETTLED.json"
                if dest.exists():
                    continue
                rows = execute(prompts, inputs, grades, service, draw)
                if rows is None:
                    break
                freeze(dest, rows)
        print(json.dumps(accounting(), indent=2))


if __name__ == "__main__":
    main()
