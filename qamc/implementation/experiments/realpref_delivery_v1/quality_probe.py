"""Regrade only the helpfulness of identical RealPref answers without the target."""

from argparse import ArgumentParser
from collections import Counter
import json
from pathlib import Path
from runpy import run_path

from qamc.common import sha


HERE = Path(__file__).resolve().parent
MASK = "No reference preference is provided in this task-only assessment."
SENTINEL = "<<QAMC_REALPREF_RESPONSE_PLACEHOLDER>>"
ARMS = ("QAMC", "REMINDER")


def answer_from(prompt, original):
    left, right = original.split(SENTINEL)
    if not prompt.startswith(left) or not prompt.endswith(right):
        raise ValueError("Original grading prompt does not match pinned author helper")
    answer = prompt[len(left):len(prompt) - len(right)]
    if not answer.strip():
        raise ValueError("Empty answer in grading receipt")
    return answer


def grading_jobs(root, author, study):
    a, blob, scorer = (study[key] for key in ("a", "blob", "scorer"))
    request, score = scorer(author)
    allocated = a.read(root / "ALLOCATED_INPUTS.json")
    assignments = a.read(root / "PRIVATE_ASSIGNMENTS.json")
    freeze = a.read(root / "FROZEN.json")
    if (a.digest(assignments) != freeze["allocation"] or
            {uid: a.digest(case) for uid, case in allocated.items()} != freeze["cohort"]):
        raise ValueError("Original experiment manifest changed")
    refs = {uid: blob(author, f"test_data/user/{p}/data_{p}_qa.json")[k]["Preference"]
            for uid, (p, k) in assignments.items()}
    jobs, full = {}, {}
    for folder in (root / "transport").glob("RealPrefAuthorScoring-*/visible/*"):
        record = a.read(folder / "record.json")
        method = record["unit"]["method"]
        if method not in {f"{arm}/helpfulness" for arm in ARMS}:
            continue
        uid, arm = record["unit"]["root_id"], method.split("/")[0]
        query = allocated[uid]["task"]["query"]
        wire = a.read(folder / "request.json")
        original = request(refs[uid], query, SENTINEL, 3)["messages"][0]["content"]
        answer = answer_from(wire["messages"][0]["content"], original)
        if sha(wire) != record["request_sha256"] or wire != request(refs[uid], query, answer, 3):
            raise ValueError("Receipt coverage does not confirm the original answer")
        jobs[uid, arm] = request(MASK, query, answer, 3)
        full[uid, arm] = score({"status": record["status"], "answer": a.read(folder / "response.json")["answer"]
                                if record["status"] == "OK" else None})
    return jobs, full, tuple(assignments)


def summary(full, masked, cohort):
    rows = [(masked.get((uid, ARMS[0])), masked.get((uid, ARMS[1]))) for uid in cohort]
    paired = [(a, b) for a, b in rows if a is not None and b is not None]
    shifts = {}
    for arm in ARMS:
        original_and_masked = [(full[uid, arm], masked[uid, arm]) for uid in cohort
                               if full.get((uid, arm)) is not None and masked.get((uid, arm)) is not None]
        shifts[arm] = {"numeric_shift": dict(Counter(m - f for f, m in original_and_masked)),
                       "crossed_up": sum(f < 4 <= m for f, m in original_and_masked),
                       "crossed_down": sum(m < 4 <= f for f, m in original_and_masked),
                       "paired_scores": len(original_and_masked)}
    return {
        "assigned": len(cohort),
        "matched_task_only": len(paired),
        "paired_quality_sums": [sum(a for a, _ in paired), sum(b for _, b in paired)],
        "paired_quality_passes": [sum(a >= 4 for a, _ in paired), sum(b >= 4 for _, b in paired)],
        "assigned_pass_difference_bounds": [
            sum((a is not None and a >= 4) - (b is None or b >= 4) for a, b in rows),
            sum((a is None or a >= 4) - (b is not None and b >= 4) for a, b in rows),
        ],
        "same_answer_change": shifts,
    }


def main():
    p = ArgumentParser(description=__doc__)
    p.add_argument("--root", type=Path, required=True)
    p.add_argument("--author", type=Path, required=True)
    p.add_argument("--run", action="store_true")
    args = p.parse_args()
    study = run_path(str(HERE / "trial.py"))
    a, scorer, Transport = (study[key] for key in ("a", "scorer", "Transport"))
    if not (args.root / "SETTLED.json").exists():
        p.error("Wait for the frozen primary comparison to finish")
    parent = a.read(args.root / "FROZEN.json")
    if a.git(args.author, "rev-parse", "HEAD") != parent["author"]:
        raise ValueError("Unexpected RealPref author revision")
    if study["read_reference"]()[1] != parent["service"]:
        raise ValueError("Research service no longer matches primary scorer")
    jobs, full, cohort = grading_jobs(args.root, args.author, study)
    request, score = scorer(args.author)
    synthetic = {}
    for folder in (args.root / "transport").glob("RealPrefSyntheticScoring-*/visible/*"):
        record = a.read(folder / "record.json")
        if record["unit"]["method"] == "helpfulness":
            wire = a.read(folder / "request.json")
            if sha(wire) != record["request_sha256"]:
                raise ValueError("Synthetic request changed")
            query = "Recommend a concrete way to label my outdoor herbs and explain how to do it."
            preference = "Outdoor plant labels must use recycled metal, never plastic."
            original = request(preference, query, SENTINEL, 3)["messages"][0]["content"]
            answer = answer_from(wire["messages"][0]["content"], original)
            synthetic[record["unit"]["root_id"], "helpfulness"] = request(MASK, query, answer, 3)
    frozen = {"protocol": a.digest((HERE / "QUALITY_PROBE.md").read_text()),
              "implementation": a.digest(Path(__file__).read_text()),
              "requests": {"/".join(key): sha(wire) for key, wire in (jobs | synthetic).items()}}
    a.immutable(args.root / "QUALITY_FROZEN.json", frozen)
    print(json.dumps({"freeze": a.digest(frozen), "real_requests": len(jobs), "synthetic_requests": len(synthetic)}))
    if args.run:
        transport = Transport(args.root / "quality_transport")
        try:
            all_scores = transport.stage("RealPrefTaskOnlyQuality", jobs | synthetic)
        finally:
            transport.close()
        summaries = summary(full, {key: score(value) for key, value in all_scores.items()}, cohort)
        summaries["synthetic"] = {key[0]: score(all_scores[key]) for key in synthetic}
        summaries["transport_statuses"] = Counter(row["status"] for row in all_scores.values())
        records = [a.read(path) for path in (args.root / "quality_transport").glob("*/visible/*/record.json")]
        summaries["physical_ledger"] = {"requests": len(records),
                                         "tokens": sum((row.get("usage") or {}).get("total_tokens", 0) for row in records),
                                         "unknown": sum(not row.get("usage") for row in records)}
        a.immutable(args.root / "QUALITY_RESULT.json", summaries)
        print(json.dumps(summaries))


if __name__ == "__main__":
    main()
