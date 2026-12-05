"""Measure per-task logical work and fixed-answer quality at four empirical operating points."""
from collections import Counter
from pathlib import Path
from statistics import median
import argparse
import json

from single_action_review import recover
from single_schedule_replay import analyze
from single_writer_exposure import read
import qamc_rpeval_reserve_development as historical


def measure(research):
    base = "qamc_contextual_match_v2_20261112"
    root = research / "runs" / base
    refs = read(research/"reports"/base/"rpeval_reserved_development_v1/EVALUATION_ONLY.json")
    single, paths = {}, {}
    tasks, families, _ = recover(research, record_paths=single)
    paths.update({key: [p] for key, p in single.items()})
    analyze(tasks, root/"single_development_frozen_system_v2", record_paths=paths)
    result = {}
    for method in ("frozen", "scheduled", "EMPTY", "KEEP"):
        anchor = method in ("frozen", "scheduled")
        arm = "QAMC" if anchor else method
        first, second = (("single_development_frozen_system_v2", "single_development_fixed_second_grader_v1")
                         if anchor else ("single_writer_exposure_v1", "single_exposure_fixed_second_grader_v1"))
        def grades(run, key):
            return {u: v for u, a, v in read(root/run/"private/SETTLED.json")[key] if a == arm}
        qwen = grades(first, "scores" if anchor else "grades")
        gpt = grades(second, "scores")
        prompt, completion, times, calls, unique = [], [], [], [], set()
        by_role, stage_tokens = {}, Counter()
        for uid in tasks:
            pp = paths[uid, method]
            records = [read(p) for p in pp]
            assert all(r["status"] == "OK" and r["elapsed_seconds"] >= 0 for r in records)
            for r in records:
                usage = r["usage"]
                assert usage["total_tokens"] == usage["prompt_tokens"] + usage["completion_tokens"]
                stage_tokens[r["unit"]["method"]] += usage["total_tokens"]
            unique.update(pp)
            prompt.append(sum(r["usage"]["prompt_tokens"] for r in records))
            completion.append(sum(r["usage"]["completion_tokens"] for r in records))
            times.append(sum(r["elapsed_seconds"] for r in records))
            calls.append(len(pp))
            label = historical.LABELS[refs[uid]["intent_type"]]
            cell = by_role.setdefault(label, Counter())
            assert qwen[uid] in (0,1) and gpt[uid] in (0,1)
            cell.update(n=1,qwen=qwen[uid],gpt41=gpt[uid])
        result[method] = dict(tasks=len(tasks), families=len(families), calls=sum(calls),
                              unique_receipts=len(unique), prompt_tokens=sum(prompt),
                              completion_tokens=sum(completion), median_summed_request_seconds=round(median(times),2),
                              calls_histogram=dict(Counter(calls)), tokens_by_stage=stage_tokens, match=by_role)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("research",type=Path)
    print(json.dumps(measure(parser.parse_args().research.resolve()),indent=2,sort_keys=True))
