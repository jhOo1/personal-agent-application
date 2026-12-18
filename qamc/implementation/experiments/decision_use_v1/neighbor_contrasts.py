"""Exploratory neutral-minus-target comparisons on fixed synthetic letter outputs."""
from pathlib import Path
import json
from runpy import run_path


def compare(root):
    """Pair by assignment, keep the two style addressees together and adjust four tests."""
    style = run_path(str(root / "mail_transfer.py"))
    meeting = run_path(str(root / "dispatch_crossed.py"))
    results = {}
    for task, study, filename in [("style", style, "mail"), ("meeting", meeting, "dispatch")]:
        inputs = study["panel"](root)
        raw = json.loads((root / (filename + "_outputs.json")).read_bytes())
        assert raw["digest"] == study["digest"]([study["NAME"], study["MODELS"],
                                               study["ARMS"], inputs, 1.0, 16384])
        assert set(raw["results"]) == set(study["MODELS"])
        for model, outputs in raw["results"].items():
            assert set(outputs) == set(inputs)
            scores = {k: study["score"](v, inputs[k][1]) for k, v in outputs.items()}
            if task == "style":
                assert study["ARMS"][1:3] == ("only", "without_other")
                pairs = [[sum(sum(scores[f"{i:02}{s}{a}"][:3]) for s in (0, 1))
                          for a in (2, 1)] for i in range(72)]
                denominator = 6
            else:
                keys = sorted(k.removesuffix("-target") for k in scores if k.endswith("-target"))
                assert len(keys) == 96
                pairs = [[scores[f"{k}-{a}"][-1] for a in ("default_other", "target")] for k in keys]
                denominator = 1
            differences = [x - y for x, y in pairs]
            change, low, high, p = style["estimate"](differences, denominator)
            results[task + "/" + model] = dict(neutral=sum(x for x, y in pairs),
                                                target=sum(y for x, y in pairs),
                                                total=len(pairs) * denominator,
                                                point=change, interval=[low, high], p=p)
    adjusted = 0
    for i, row in enumerate(sorted(results.values(), key=lambda r: r["p"])):
        adjusted = min(1., max(adjusted, (len(results) - i) * row["p"]))
        row["holm"] = adjusted
    return results


if __name__ == "__main__":
    print(json.dumps(compare(Path(__file__).parent)))
