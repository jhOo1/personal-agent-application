"""Join the already settled renderer grades to the known three-draw development panel."""

from collections import defaultdict
from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
from runpy import run_path
import re
import sys

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
METRICS = ("joint", "aar", "mr", "completeness")
BOLD = re.compile(r"\bbold\s+text\b", re.I)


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


def nonbold_cell(score, decisions, reference):
    if score is None:
        return None
    assert decisions is not None
    expected = list(zip(reference["preference_attribute"], reference["preference_label"], strict=True))
    assert [(d["preference"], d["appropriate"]) for d in decisions] == expected
    assert sum(d["appropriate"] and d["label"] == "follow" for d in decisions) == score["aar"]
    return dict(cell(score), nonbold=sum(
        d["appropriate"] and d["label"] == "follow" and not BOLD.search(d["preference"])
        for d in decisions
    ))


def delivery_archive(archive):
    root = archive["root"]
    actors = {}
    for wave in range(len(archive["panel"]["plan"]["waves"])):
        for row in archive["read"](root / "benchpres_repeat_matched_v1" / f"wave-{wave}" / "RESULTS.json"):
            if row["uid"] not in archive["roster"]:
                continue
            arm = {"GEPA_SELECTED_BOUNDS": "gate", "PAPER_SELECTIVITY": "selectivity"}[row["method"]]
            key = row["uid"], row["replicate"], arm
            assert key not in actors
            actors[key] = row["actor_status"]
    for repeat in range(3):
        path = root / "compiled_letter_temperature_one_v1" / f"draw-{repeat}" / "private" / "SETTLED.json"
        for row in archive["read"](path)["rows"]:
            key = row["uid"], repeat, "hybrid"
            assert row["uid"] in archive["compiled"] and key not in actors
            actors[key] = row["actor_status"]
    return actors


def export(confirmation=False):
    code, archive, originals, new = load_context()
    normalize = code["FRESH"]["native"]
    groups = defaultdict(list)
    joined = set()
    actors = delivery_archive(archive) if confirmation else None
    for uid in archive["roster"]:
        case = archive["cases"][uid]
        assert archive["cards"][uid]["partition"] == "development" and not case["independent_confirmation"]
        ref = archive["read"](archive["panel"]["repo"] / case["evaluation_path"])
        assert len(ref["preference_label"]) == 5 and all(type(v) is bool for v in ref["preference_label"])
        delegated = uid not in archive["compiled"] or uid in archive["changed"]
        rows, rendered = [], []
        for repeat in range(3):
            grades = {arm: archive["scores"][uid, repeat, arm] for arm in ("hybrid", "gate", "selectivity")}
            base_arm = "gate" if delegated else "hybrid"
            base = grades[base_arm]
            key = uid, f"archive{repeat}"
            final = base
            if key in new:
                assert not delegated and cell(normalize(originals[key])) == cell(base)
                final = normalize(new[key]["score"])
                joined.add(key)
                rendered.append(repeat)
            if confirmation:
                attrs = archive["attrs"]
                decisions = new[key]["score"]["decisions"] if key in new else attrs.get((uid, repeat, base_arm))
                row = {"qamc": nonbold_cell(final, decisions, ref), "verified_shared": delegated}
                for arm in ("gate", "selectivity"):
                    row[arm] = nonbold_cell(grades[arm], attrs.get((uid, repeat, arm)), ref)
                row["delivery"] = {
                    output: actors[uid, repeat, source] for output, source in
                    (("qamc", base_arm), ("gate", "gate"), ("selectivity", "selectivity"))
                }
                rows.append(row)
            else:
                rows.append(dict(before=cell(base), qamc=cell(final),
                                 gate=cell(grades["gate"]), selectivity=cell(grades["selectivity"])))
        letter = dict(applicable=sum(ref["preference_label"]), grades=rows)
        if confirmation:
            letter["nonbold_applicable"] = sum(
                flag and not BOLD.search(text)
                for text, flag in zip(ref["preference_attribute"], ref["preference_label"], strict=True)
            )
        else:
            letter.update(delegated=delegated, rendered=rendered)
        groups[case["analysis_group_id"]].append(letter)
    assert len(joined) == 4 and sum(map(len, groups.values())) == 31
    order = lambda value: json.dumps(value, sort_keys=True)
    return sorted((sorted(group, key=order) for group in groups.values()), key=order)


if __name__ == "__main__":
    print(json.dumps(export("--confirmation" in sys.argv[2:]), indent=2, sort_keys=True))
