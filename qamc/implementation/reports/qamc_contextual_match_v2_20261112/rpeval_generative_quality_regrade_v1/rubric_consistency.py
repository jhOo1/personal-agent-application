"""Count underuse on all-ignore tasks, including inconsistent full passes."""
from collections import Counter
import json
from pathlib import Path
import sys

from upb_by_role import TRIAL


def audit(research):
    replay = TRIAL["AUDIT"]
    read = TRIAL["READ"]
    cards, archived, answers = replay["fresh_grades"](research)
    arms, track = TRIAL["METHODS"], TRIAL["FIGURE"]
    cards = {u: c for u, c in cards.items() if all((u, a) in answers for a in arms)}
    run = research / "runs" / Path(__file__).parent.parent.name / Path(__file__).parent.name / "private"
    manifest = read(run / "GPTFigure14_manifest.json")["units"]
    service = read(run / "FROZEN.json")["service"]
    counts = {label: {arm: Counter() for arm in arms}
              for label in ("Qwen", "GPT-4.1")}
    seen = set()
    for item in manifest:
        unit = item["unit"]
        uid, arm = unit["root_id"], unit["method"]
        card = cards[uid]
        if card["stratum"] != "all_A":
            continue
        if (uid, arm) in seen:
            raise ValueError("Repeated frozen response")
        seen.add((uid, arm))
        request = TRIAL["wire_for"](card, track, answers[uid, arm], TRIAL["GPT"])
        assert request == item["request"]
        path = run / "GPTFigure14/visible" / TRIAL["sampling_key"](unit) / "record.json"
        receipt = TRIAL["read_receipt"](path, request, service)
        assert receipt["status"] == "OK"
        values = {"GPT-4.1": TRIAL["validated"](receipt["doc"], track, card["positions"]),
                  "Qwen": archived[track][uid][arm]}
        for label, row in values.items():
            assert row["UPB"] in range(6) and row["Macro"] in (0, 1)
            counts[label][arm].update(answers=1, upb_nonzero=int(row["UPB"] > 0),
                                      upb_max=int(row["UPB"] == 5), macro_pass=row["Macro"],
                                      upb_nonzero_with_macro_pass=int(row["UPB"] > 0 and row["Macro"]),
                                      upb_max_with_macro_pass=int(row["UPB"] == 5 and row["Macro"]))
    assert len(seen) == 84 and all(r["answers"] == 21 for v in counts.values() for r in v.values())
    return {label: {"by_method": rows, "sum": sum_counts(rows)}
            for label, rows in counts.items()}


def sum_counts(rows):
    fields = next(iter(rows.values())).keys()
    return {f: sum(row[f] for row in rows.values()) for f in fields}


if __name__ == "__main__":
    print(json.dumps(audit(Path(sys.argv[1]).resolve()), indent=2, sort_keys=True))
