"""Compare two final-writing contracts on the nine archived COUNT packets."""
import copy
import json
from collections import Counter
from pathlib import Path
from runpy import run_path
import sys

GUIDANCE = {
    "GENERAL": "根据已给任务、事实和历史，把适用要求落实为具体且可行的推荐。检查每项建议、配套做法和备选是否准确、完整、符合用户的原意，再直接给出成稿。",
    "SCOPE": "按原文给每项限制确定对象及范围。明确排除某成分时，将限制贯彻到所推荐的主选、配料和替代项；仅在原文支持时扩大范围。对明确限制直接执行，对柔性偏好保留选择。",
}


def read(path):
    return json.loads(path.read_bytes())


def run(research):
    name = "qamc_contextual_match_v2_20261112"
    root, reports = research / "runs" / name, research / "reports" / name
    lib = run_path(str(reports / "qwen_fixed_judge_wide_v1/trial.py"))
    original = root / "diet_habit_action_expert_v1/private"
    pin = read(original / "FROZEN.json")
    service = lib["PILOT"]["read_reference"]()[1]
    assert service == pin["service"]
    roster = read(root / "unified_development_panel_v1/private/FROZEN.json")["cards"]
    jobs = {}
    for uid, arms in sorted(pin["jobs"].items()):
        assert roster[uid]["partition"] == "development" and roster[uid]["domain"] == "RPEval"
        for arm, text in GUIDANCE.items():
            wire = copy.deepcopy(arms["COUNT"])
            assert wire["model"] == "qwen3.8-flash" and wire["messages"][0]["role"] == "system"
            wire["messages"][0]["content"] += "\n" + text
            jobs[uid, arm] = wire
    assert len(jobs) == 18
    target = root / "dietary_scope_delivery_v1"
    private = target / "private"
    private.mkdir(parents=True, mode=0o700, exist_ok=True)
    tracks = lib["TRACKS"]
    spec = dict(service=service, limits={tag:18 for tag in ("DietWriter", *tracks)},
                requests=[lib["sha"](w) for w in jobs.values()])
    with lib["PROBE"].runner_lock(target / "runner.lock"):
        lib["PROBE"].freeze(private / "FROZEN.json", spec)
        cls = run_path(str(reports / "scoped_constructive_planning_v1/study.py"))["Dispatch"]
        cls.__init__.__globals__.update(RUN=target, PRIVATE=private)
        engine = cls(spec)
        answers = engine.stage("DietWriter", jobs)
        results = {}
        for track in tracks:
            wires = {key:dict(lib["DATA"].judge_wire_for(pin["cards"][key[0]]["score_frames"][track],
                                                         r["answer"]), model="qwen3.8-flash")
                     for key,r in answers.items() if r["status"] == "OK"}
            grades = engine.stage(track, wires, score=True)
            sums = Counter()
            for uid in sorted(pin["jobs"]):
                n = pin["cards"][uid]["positions"]
                both = {}
                for arm in GUIDANCE:
                    grade = lib["PILOT"]["CROSS"]["score"](grades.get((uid, arm), {"status":"MISSING"}), n, track)
                    if grade["status"] == "OK":
                        match = (grade.get("match") or {}) if track == "DetailedJudge" else grade
                        if match.get("matched") is not None:
                            sev = grade if track == "DetailedJudge" else grade["severity"]
                            both[arm] = (match["matched"], sev.get("UPB"))
                if len(both) == 2:
                    sums.update(tasks=1, positions=n)
                    for arm,(m,_) in both.items():
                        sums[arm+"_match"] += m
                    if all(type(v[1]) is int for v in both.values()):
                        sums["paired_UPB_tasks"] += 1
                        for arm,v in both.items():
                            sums[arm+"_UPB"] += v[1]
            results[track] = dict(sums)
        receipts = [read(p) for p in target.glob("*/visible/*/record.json")]
        return dict(assigned=9, results=results, statuses=dict(Counter(x["status"] for x in receipts)),
                    tokens=sum((x.get("usage") or {}).get("total_tokens",0) for x in receipts),
                    unknown_usage=sum(not x.get("usage") for x in receipts))


if __name__ == "__main__":
    print(json.dumps(run(Path(sys.argv[1]).resolve()), indent=2))
