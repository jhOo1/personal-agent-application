"""Join stored completeness grades and exact attribute deliveries at letter level."""
from collections import Counter, defaultdict
from pathlib import Path
import json
from runpy import run_path
import sys


def summarize(root):
    folder = Path(__file__).resolve().parent
    trial = run_path(str(folder/"trial.py"))
    runs = root.resolve()/"runs/qamc_contextual_match_v2_20261112"
    trial["prepare"].__globals__["RUNS"] = runs
    jobs, refs = trial["prepare"]()
    read, sha = trial["read"], trial["sha"]
    previous = folder.parent/"correspondence_withdrawal_quality_v1"
    grades = run_path(str(previous/"paired_name_quality.py"))["verified_cells"](root)[2]
    ordinary_quality = {}
    gate = {}
    for wave in (runs/"benchpres_repeat_matched_v1").glob("wave-*"):
        for r in read(wave/"RESULTS.json"):
            if r["method"] == "GEPA_SELECTED_BOUNDS":
                gate[f'{r["uid"]}@{r["replicate"]}'] = r["score"]
            if r["method"] == "PAPER_SELECTIVITY" and r["score"]:
                ordinary_quality[f'{r["uid"]}@{r["replicate"]}'] = r["score"]["task_completeness"]
    letters = defaultdict(list)
    for path in (runs/folder.name/"Judge/visible").glob("*/record.json"):
        r = read(path)
        k = r["unit"]["root_id"], r["unit"]["method"]
        assert r["request_sha256"] == sha(jobs[k])
        good, name, orig = refs[k]
        try:
            cut = json.loads(read(path.with_name("response.json"))["answer"]).get("label") if r["status"] == "OK" else None
        except (ValueError, AttributeError):
            cut = None
        letters[k[0]].append((k[1],good,orig,cut))
    out = Counter()
    reference = Counter()
    for draw, positions in letters.items():
        score = gate.get(draw)
        if score:
            for metric in ("aar_numerator", "aar_denominator", "mr_numerator", "mr_denominator", "task_completeness"):
                reference[metric] += score[metric]
            reference["observed"] += 1
            reference["joint_pass"] += (score["aar_numerator"] == score["aar_denominator"] and score["mr_numerator"] == 0 and score["task_completeness"] == 5)
        assert len({p[0] for p in positions}) == 5
        for arm, cq, ix in (("ordinary",ordinary_quality[draw],2),("withdraw",grades[draw,"CUT"],3)):
            decisions = [(p[ix],p[1]) for p in positions]
            labels = {"follow","do_not_follow"}
            if any(v in labels and ((v == "follow") != good) for v,good in decisions) or (cq is not None and cq<5):
                state = "fail"
            elif cq is None or any(v not in labels for v,_ in decisions):
                state = "unknown"
            else:
                state = "pass"
            out[f"{arm}/{state}"] += 1
    assert len(letters) == 6
    return dict(redraw_joint=out, archived_gate_descriptive=reference)


if __name__ == "__main__":
    print(json.dumps(summarize(Path(sys.argv[1])),indent=2,sort_keys=True))
