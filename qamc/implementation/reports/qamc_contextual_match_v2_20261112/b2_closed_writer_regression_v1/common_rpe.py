"""Compare all five RPEval writers on exactly the same tasks under both rubrics."""
from collections import Counter
import json
from pathlib import Path
from runpy import run_path


HERE = Path(__file__).resolve().parent
RUNS = HERE.parents[2] / "runs" / HERE.parent.name
SCORER = run_path(str(HERE.parent / "rpe_rank_actor_cross_v1" / "summarize.py"))
METHODS = ("DELIVER", "INCUMBENT", "NATIVE", "MEMGATE", "FULL")


def compare():
    def read(path):
        return json.loads(path.read_bytes())

    archive = RUNS / HERE.name / "private"
    plan = read(archive / "TRIAL_FROZEN.json")
    settled = read(archive / "SETTLED.json")
    if settled["freeze"] != read(HERE / "REGISTRATION.json")["freeze"]:
        raise ValueError("The archived settlement belongs to a different experiment")
    cards = {uid: card for uid, card in plan["cards"].items() if card["domain"] == "RPEval"}
    scores = {(row["uid"], row["method"]): row for row in settled["rows"] if row["uid"] in cards}
    comparison = RUNS / "qwen_fixed_judge_wide_v1" / "private" / "SETTLED.json"
    references = {row["uid"]: row for row in read(comparison)["rows"] if row["uid"] in cards}
    if len(cards) != 151 or references.keys() != cards.keys():
        raise ValueError("RPEval development roster changed")
    totals = {track: {method: Counter() for method in METHODS} for track in SCORER["TRACKS"]}
    paired = 0
    groups = set()
    strata = Counter()
    for uid, card in cards.items():
        old = references[uid]
        if (old["group"], old["positions"]) != (card["group"], card["positions"]):
            raise ValueError("External reference no longer matches the task and source group")
        methods = dict(old["arms"])
        for method in ("DELIVER", "INCUMBENT"):
            local = scores[uid, method]
            methods[method] = {"scores": {track: local.get("scores", {}).get(track)
                                          for track in SCORER["TRACKS"]}}
        row = {"positions": card["positions"], "arms": methods}
        grades = {(track, arm): SCORER["score"](row, arm, track)
                  for track in SCORER["TRACKS"] for arm in METHODS}
        if any(grade is None for grade in grades.values()):
            continue
        paired += 1
        groups.add(card["group"])
        strata[card["stratum"]] += 1
        for (track, arm), grade in grades.items():
            totals[track][arm].update(match=grade["matched"], positions=card["positions"],
                                      whole_task=int(grade["exact"]))
    return {"freeze": settled["freeze"], "assigned": len(cards), "paired": paired,
            "groups": len(groups), "strata": strata, "totals": totals}


if __name__ == "__main__":
    print(json.dumps(compare(), indent=2, sort_keys=True))
