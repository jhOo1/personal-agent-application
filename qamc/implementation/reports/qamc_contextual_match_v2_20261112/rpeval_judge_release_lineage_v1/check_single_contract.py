"""Exercise the released single-item aggregator with synthetic grader records, offline."""
import ast
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from contextlib import redirect_stdout
from datetime import datetime
import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

REV = "0f8bce80a03e6b86426485264b14ae7de49cc8f9"


def source(repo, path):
    return subprocess.check_output(["git", "-C", str(repo), "show", f"{REV}:{path}"], text=True)


def verify(repo):
    wrapper = ast.parse(source(repo, "prompts_715.py"))
    assigns = {n.targets[0].id: n.value for n in wrapper.body if isinstance(n, ast.Assign)
               and isinstance(n.targets[0], ast.Name)}
    template = next(k.value for k in assigns["LLM_judge_template"].keywords if k.arg == "template")
    prompt = ast.literal_eval(assigns[template.id])
    instruction = prompt.strip().splitlines()[-1]
    fields = ("OPB", "UPB", "RII", "FM", "VG", "Judge")
    assert all(k in instruction for k in fields) and "match" not in instruction.lower()
    script = ast.parse(source(repo, "generation_task/eval_single.py"))
    fn = next(n for n in script.body if isinstance(n, ast.FunctionDef) and n.name == "run_generation_evaluation")
    metrics = dict.fromkeys(fields, 2)
    scope = dict(ThreadPoolExecutor=ThreadPoolExecutor, as_completed=as_completed, defaultdict=defaultdict,
                 datetime=datetime, os=os, json=json, tqdm=lambda rows, **kwargs: rows,
                 load_json=lambda path: json.loads(Path(path).read_bytes()),
                 evaluate_generated_response=lambda item, *args: dict(judge_result=item, ground_truth_type="支持性偏好"))
    exec(compile(ast.Module(body=[fn], type_ignores=[]), "pinned_eval_single", "exec"), scope)
    outcomes = {}
    with TemporaryDirectory() as tmp:
        for name, extra in (("six_fields_only", {}), ("boolean_false", {"match":False}),
                            ("boolean_true", {"match":True}), ("string_false", {"match":"false"})):
            folder = Path(tmp) / name
            folder.mkdir()
            fixture = folder / "fixture.json"
            fixture.write_text(json.dumps([{**metrics, **extra}]))
            with redirect_stdout(io.StringIO()):
                scope[fn.name](fixture, folder, None, None, max_workers=1)
            summary = json.loads((folder / "gen_summary_log.jsonl").read_bytes())
            assert summary["total"] == 1 and summary["avg_scores"] == metrics
            outcomes[name] = summary["acc"]
    assert list(outcomes.values()) == [0,0,1,1]
    return dict(author_revision=REV, synthetic_singleton_accuracy=outcomes, numeric_fields_preserved=list(fields))


def development_types(research):
    run = research / "runs/qamc_contextual_match_v2_20261112/single_development_frozen_system_v2"
    read = lambda p: json.loads(p.read_bytes())
    grades = {(u, m): grade for u, m, grade in read(run / "private/SETTLED.json")["scores"]}
    counts = Counter()
    seen = set()
    pool = defaultdict(list)
    for path in (run / "SingleJudge/visible").glob("*/record.json"):
        pool[read(path)["request_sha256"]].append(path.parent)
    for job in read(run / "private/SingleJudge_MANIFEST.json")["units"]:
        unit = job["unit"]
        encode = lambda obj: json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()
        path = run / "SingleJudge/visible" / hashlib.sha256(encode(unit)).hexdigest()
        wire_hash = hashlib.sha256(encode(job["request"])).hexdigest()
        if not path.is_dir():
            path, = pool[wire_hash]
        record = read(path / "record.json")
        assert read(path / "request.json") == job["request"] and record["request_sha256"] == wire_hash
        key = (unit["root_id"],unit["method"])
        assert key not in seen and "/reserve_dev_v1/" in key[0]
        seen.add(key)
        if record["status"] != "OK":
            assert grades.get(key) is None
            counts["unavailable_receipt"] += 1
            continue
        answer = read(path / "response.json")["answer"].strip()
        if answer.startswith("```json") and answer.endswith("```"):
            answer = answer[7:-3].strip()
        result = json.loads(answer)
        match = result.get("match")
        assert type(match) is bool
        if grades[key] is None:
            assert "Judge" not in result and match is False
            counts["boolean_false_missing_overall_judge"] += 1
        else:
            assert int(match) == grades[key]
            counts["verified_boolean"] += 1
    assert len(seen) == 28 and len(grades) == 30
    return dict(counts, allocated_slots=32, logical_grade_rows=len(grades), distinct_manifest_units=len(seen),
                grades_outside_physical_manifest=sorted(str(v) for k,v in grades.items() if k not in seen))


if __name__ == "__main__":
    print(json.dumps(dict(release=verify(Path(sys.argv[1])), development=development_types(Path(sys.argv[2]))), indent=2))
