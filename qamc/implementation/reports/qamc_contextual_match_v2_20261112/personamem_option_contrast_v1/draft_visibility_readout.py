"""Validate public response rows and summarize paired PersonaMem draft results."""
import json
from pathlib import Path

from paired import compare

HERE = Path(__file__).resolve().parent
ARMS = ("options_from_start", "options_after_draft")
REFERENCES = ("pool", "difference_reader", "gate")


def read(name):
    return json.loads((HERE / name).read_bytes())


def counts(rows, arm):
    matches = [row["options"][arm] for row in rows]
    return {
        "correct": sum(result["correct"] is True for result in matches),
        "scored": sum(result["correct"] is not None for result in matches),
        "single_letter": sum(result["letter"] is not None for result in matches),
    }


def verify(result, prior):
    rows = result["rows"]
    old = {row["uid"]: row for row in prior["rows"]}
    assert len(rows) == len(old) == 16
    assert {row["uid"] for row in rows} == set(old)
    for row in rows:
        original = old[row["uid"]]
        assert all(row[key] == value for key, value in original.items() if key != "options")
        assert {key: row["options"][key] for key in original["options"]} == original["options"]
        for arm in ARMS:
            choice = row["options"][arm]
            assert choice["letter"] in (None, "a", "b", "c", "d")
            if choice["letter"] is not None:
                assert choice["status"] == "OK" and choice["correct"] is not None
            if choice["final_sha256"] is None:
                assert choice["correct"] is None and choice["status"] == "NO_DRAFT"
        a, b = (row["options"][arm] for arm in ARMS)
        if a["final_sha256"] is not None and a["final_sha256"] == b["final_sha256"]:
            assert (a["status"], a["letter"], a["correct"]) == (b["status"], b["letter"], b["correct"])
    ledger = result["ledger"]
    assert set(ledger) == {"Draft", "Actor"}
    for v in ledger.values():
        assert v["physical"] <= 32 and v["physical"] == sum(v["status"].values())
    assert len({row["options"][arm]["final_sha256"] for row in rows for arm in ARMS} - {None}) == ledger["Actor"]["physical"]
    clean = [row for row in rows if not row["duplicate"] and not row["repeated_question"]]
    assert len(clean) == 13
    pairs = {f"{arm}/{other}": compare(rows, arm, other) for arm in ARMS
             for other in (*ARMS, *REFERENCES) if arm != other}
    assert pairs == result["pairs"]
    clean_pairs = {f"{arm}/{other}": compare(clean, arm, other) for arm in ARMS
                   for other in (*ARMS, *REFERENCES) if arm != other}
    choice_diffs = {}
    for ref in ("pool", *ARMS):
        if ref == ARMS[-1]:
            continue
        choice_diffs[ref] = [
            [row["uid"], row["options"][ref]["letter"], row["options"][ARMS[-1]]["letter"]]
            for row in rows if row["options"][ref]["letter"] != row["options"][ARMS[-1]]["letter"]
        ]
    return {
        "full": {arm: counts(rows, arm) for arm in ("pool", "difference_reader", *ARMS)},
        "clean": {arm: counts(clean, arm) for arm in ("pool", "difference_reader", *ARMS)},
        "pair_clean": clean_pairs,
        "choice_differences": choice_diffs,
    }


if __name__ == "__main__":
    print(json.dumps(verify(read("DRAFT_VISIBILITY.json"), read("SEMANTIC_RESULTS.json")), indent=2, sort_keys=True))
