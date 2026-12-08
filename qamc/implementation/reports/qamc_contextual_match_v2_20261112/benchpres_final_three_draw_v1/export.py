"""Join the already settled renderer grades to the known three-draw development panel."""

from collections import defaultdict
from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
from runpy import run_path
import sys

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
METRICS = ("joint", "aar", "mr", "completeness")


def load_context():
    render = BASE / "benchpres_compiled_render_v1"
    sys.path.insert(0, str(render))
    with redirect_stdout(StringIO()):
        code = run_path(str(render / "trial.py"))
        _, _, targets, originals = code["enrollment"]()
        # The two archived systems load different files under this legacy name.
        prior = sys.modules.pop("policy", None)
        try:
            archive = run_path(str(BASE / "integrated_letter_residuals_v1/audit.py"))["ctx"]
        finally:
            sys.modules.pop("policy", None)
            if prior is not None:
                sys.modules["policy"] = prior
    read = code["read"]
    settled = read(code["PRIVATE"] / "RESULT.json")
    expected = {(row["uid"], row["method"]): row["answer"] for row in targets}
    scores = {(row["uid"], row["method"]): row for row in settled["rows"]}
    assert len(expected) == len(scores) == len(originals) == 6 and scores.keys() == expected.keys() == originals.keys()
    assert settled["summary"]["passes_gate"]
    assert all(row["answer"] == expected[key] and row["score"] is not None for key, row in scores.items())
    return code, archive, originals, scores


def cell(score):
    if score is None:
        return None
    return {name: int(score[name]) for name in METRICS}


def export():
    code, archive, originals, new = load_context()
    normalize = code["FRESH"]["native"]
    groups = defaultdict(list)
    joined = set()
    for uid in archive["roster"]:
        case = archive["cases"][uid]
        assert archive["cards"][uid]["partition"] == "development" and not case["independent_confirmation"]
        ref = archive["read"](archive["panel"]["repo"] / case["evaluation_path"])
        assert len(ref["preference_label"]) == 5 and all(type(v) is bool for v in ref["preference_label"])
        delegated = uid not in archive["compiled"] or uid in archive["changed"]
        rows, rendered = [], []
        for repeat in range(3):
            grades = {arm: archive["scores"][uid, repeat, arm] for arm in ("hybrid", "gate", "selectivity")}
            base = grades["gate" if delegated else "hybrid"]
            key = uid, f"archive{repeat}"
            final = base
            if key in new:
                assert not delegated and cell(normalize(originals[key])) == cell(base)
                final = normalize(new[key]["score"])
                joined.add(key)
                rendered.append(repeat)
            rows.append(dict(before=cell(base), qamc=cell(final),
                             gate=cell(grades["gate"]), selectivity=cell(grades["selectivity"])))
        groups[case["analysis_group_id"]].append(
            dict(applicable=sum(ref["preference_label"]), delegated=delegated, rendered=rendered, grades=rows))
    assert len(joined) == 4 and sum(map(len, groups.values())) == 31
    order = lambda value: json.dumps(value, sort_keys=True)
    return sorted((sorted(group, key=order) for group in groups.values()), key=order)


if __name__ == "__main__":
    print(json.dumps(export(), indent=2, sort_keys=True))
