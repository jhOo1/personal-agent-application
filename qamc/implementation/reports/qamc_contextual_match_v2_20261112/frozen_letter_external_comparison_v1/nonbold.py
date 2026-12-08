"""Attribute the archived non-bold gap without exporting task or profile text."""

from collections import Counter, defaultdict
from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
from runpy import run_path
import sys


def group_of(preference):
    if "short, simple" in preference or "concise" in preference:
        return "brevity"
    if any(term in preference for term in ("factual", "objective", "neutral", "expert observer")):
        return "factual_or_observer"
    return "other"


def analyze(repo):
    reports = Path(__file__).resolve().parent.parent
    sys.path.insert(0, str(reports / "integrated_letter_residuals_v1"))
    with redirect_stdout(StringIO()):
        final = run_path(str(reports / "integrated_letter_residuals_v1/replay.py"))
        older = run_path(str(reports / "hybrid_des2gen_comparison_v1/replay.py"))
    ctx = final["ctx"]
    transitions = defaultdict(Counter)
    loss_profiles = defaultdict(set)
    loss_paths = defaultdict(Counter)
    extra = Counter()
    for uid, info, _, rows in older["development_rows"](repo):
        arm = "gate" if uid in ctx["changed"] else "hybrid"
        active = ctx["attrs"].get((uid, 0, arm))
        external = (rows["formatted"] or {}).get("score")
        if not active or not external:
            continue
        for left, right in zip(active, external["decisions"], strict=True):
            text = left["preference"].lower()
            assert all(left[key] == right[key] for key in ("preference", "appropriate"))
            if not left["appropriate"] or "bold text" in text:
                continue
            group = group_of(text)
            a, b = (item["label"] == "follow" for item in (left, right))
            transitions[group][f"{int(a)}{int(b)}"] += 1
            if a or not b:
                continue
            loss_profiles[group].add(info["group"])
            deployed = ("compiled" if uid in ctx["compiled"] and uid not in ctx["changed"]
                        else "gate")
            loss_paths[group][deployed] += 1
            own_answer = final["texts"][uid, 0]
            baseline_answer = rows["formatted"]["answer"]
            recurring = sum(
                d["label"] != "follow" for draw in range(3)
                for d in ctx["attrs"].get((uid, draw, arm), [])
                if d["preference"] == left["preference"])
            extra.update(lost_positions=1, missed_at_least_twice=recurring >= 2,
                         qamc_more_whitespace_words=len(own_answer.split()) > len(baseline_answer.split()))
    return dict(transitions=transitions, lost_profiles_by_group={k:len(v) for k, v in loss_profiles.items()},
                lost_paths=loss_paths, loss_checks=extra)


if __name__ == "__main__":
    print(json.dumps(analyze(Path(sys.argv[1]).resolve()), indent=2, sort_keys=True))
