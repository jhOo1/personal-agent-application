"""Local source audit of UPB against the frozen author role strata."""
import json
from pathlib import Path
from runpy import run_path
import sys

HERE = Path(__file__).resolve().parent
TRIAL = run_path(str(HERE / "trial.py"))


def replay(research):
    audit = TRIAL["AUDIT"]
    read = TRIAL["READ"]
    cards, original, answers = audit["fresh_grades"](research)
    arms, figure = TRIAL["METHODS"], TRIAL["FIGURE"]
    cards = {u: c for u, c in cards.items() if all((u, a) in answers for a in arms)}
    path = research / "runs" / HERE.parent.name / HERE.name / "private"
    service = read(path / "FROZEN.json")["service"]
    manifest = read(path / "GPTFigure14_manifest.json")["units"]
    assert len(manifest) == len(cards) * len(arms) == 136
    gpt = {}
    for row in manifest:
        unit, wire = row["unit"], row["request"]
        u, a = unit["root_id"], unit["method"]
        assert (u, a) not in gpt and a in arms
        assert wire == TRIAL["wire_for"](cards[u], figure, answers[u, a], TRIAL["GPT"])
        rec = path / "GPTFigure14/visible" / TRIAL["sampling_key"](unit) / "record.json"
        receipt = TRIAL["read_receipt"](rec, wire, service)
        assert receipt["status"] == "OK"
        detail = TRIAL["validated"](receipt["doc"], figure, cards[u]["positions"])
        gpt[u, a] = detail["UPB"]
        assert gpt[u, a] is not None
    views = {}
    for label, all_ignore in (("all_ignore", True), ("any_applicable", False)):
        uids = [u for u, card in cards.items() if (card["stratum"] == "all_A") == all_ignore]
        views[label] = dict(tasks=len(uids), qwen={
            a: dict(total=sum(original[figure][u][a]["UPB"] for u in uids),
                    nonzero=sum(original[figure][u][a]["UPB"] > 0 for u in uids)) for a in arms
        }, gpt={a: dict(total=sum(gpt[u, a] for u in uids),
                        nonzero=sum(gpt[u, a] > 0 for u in uids)) for a in arms})
    return views


if __name__ == "__main__":
    print(json.dumps(replay(Path(sys.argv[1]).resolve()), indent=2, sort_keys=True))
