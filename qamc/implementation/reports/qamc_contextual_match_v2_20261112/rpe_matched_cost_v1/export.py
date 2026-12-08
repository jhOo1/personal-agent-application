"""Bind the archived cost receipts to the exact development answers in Table 1."""
from collections import Counter
import json
from pathlib import Path
from runpy import run_path
import sys

from qamc.common import sha

HERE = Path(__file__).resolve().parent
RESEARCH = Path(sys.argv[1]).resolve()
ROOT = RESEARCH / "runs" / HERE.parent.name
INITIAL = "integrated_fresh_rpeval_v1"
EXTERNAL = "rpe_memadapter_fresh_external_v1"
METHODS = ("QAMC", "RP", "MEMADAPTER")
TRACKS = ("DetailedJudge", "Figure14Judge")


def read(path):
    return json.loads(path.read_bytes())


def receipts(run, stage, service, enrolled):
    manifest = read(run / "private" / f"{stage}_MANIFEST.json")
    wires = {tuple(sorted(cell["unit"].items())): cell["request"] for cell in manifest["units"]}
    assert len(wires) == len(manifest["units"])
    seen = set()
    for path in (run / stage / "visible").glob("*/record.json"):
        row = read(path)
        unit = row["unit"]
        key = tuple(sorted(unit.items()))
        assert key not in seen and unit["root_id"] in enrolled and unit["stage"] == stage
        seen.add(key)
        assert row["status"] == "OK" and row["automatic_retries"] == 0
        assert row["reference_config_sha256"] == service
        assert row["request_sha256"] == sha(wires[key]) == sha(read(path.with_name("request.json")))
        assert wires[key]["model"] == "qwen3.8-flash"
        assert row["usage"]["total_tokens"] > 0
        yield row, path
    assert seen == set(wires)


def export():
    initial = ROOT / INITIAL
    external = ROOT / EXTERNAL
    original = run_path(str(HERE.parent / INITIAL / "trial.py"))
    cards, service = original["enrollment"]()
    frozen = read(initial / "private/FROZEN.json")
    external_frozen = read(external / "private/FROZEN.json")
    initial_result = read(initial / "private/RESULT.json")
    assert frozen["cases"] == [[uid, sha(card)] for uid, card in cards.items()]
    assert sha(frozen) == external_frozen["predecessor"]
    assert sha(initial_result["rows"]) == external_frozen["previous_grades"]
    assert service == frozen["service"] == external_frozen["service"]
    assert len(cards) == 35
    score = original["CROSS"]["score"]
    costs = {uid: {method: Counter() for method in METHODS} for uid in cards}
    for run, stages in (
        (initial, sorted(p.name for p in initial.glob("Generation*") if p.is_dir())),
        (external, ("Stage1", "Stage2", "Stage3")),
    ):
        for stage in stages:
            for row, _ in receipts(run, stage, service, cards):
                unit = row["unit"]
                arm = unit["method"]
                assert arm in (METHODS[:2] if run == initial else METHODS[2:])
                costs[unit["root_id"]][arm].update(calls=1, tokens=row["usage"]["total_tokens"])

    adapter = {uid: {} for uid in cards}
    for track in TRACKS:
        assert not read(external / "private" / f"{track}_ARCHIVE.json")
        for row, path in receipts(external, track, service, cards):
            unit = row["unit"]
            uid = unit["root_id"]
            assert unit["method"] == METHODS[-1] and track not in adapter[uid]
            result = score({**row, "answer": read(path.with_name("response.json"))["answer"]},
                           cards[uid]["positions"], track)
            assert result["status"] == "OK"
            match = result["match"] if track == TRACKS[0] else result
            adapter[uid][track] = match["matched"]

    observed, reference = [], []
    for (uid, card), old in zip(cards.items(), initial_result["rows"], strict=True):
        assert card["positions"] == old["positions"] and card["stratum"] == old["stratum"]
        scores = {track: [*old["scores"][track], adapter[uid][track]] for track in TRACKS}
        reference.append({**old, "scores": scores})
        observed.append(dict(positions=card["positions"], costs=[costs[uid][arm] for arm in METHODS],
                             matches=[scores[track] for track in TRACKS]))
    published = read(HERE.parent / EXTERNAL / "RESULTS.json")["rows"]
    order = lambda row: json.dumps(row, sort_keys=True)
    assert sorted(reference, key=order) == sorted(
        ({key: row[key] for key in ("positions", "stratum", "scores")} for row in published), key=order)
    return sorted(observed, key=order)


if __name__ == "__main__":
    print(json.dumps(export(), indent=2, sort_keys=True))
