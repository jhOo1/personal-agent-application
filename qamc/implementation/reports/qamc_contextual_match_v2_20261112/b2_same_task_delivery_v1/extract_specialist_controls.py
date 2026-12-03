"""Project same-budget BASE and COUNT grades onto the anonymous public row order."""
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "b2_diet_query_specialist_replay_v1"))
from replay import load_panel, ROOT

cards, grades, _, _, jobs = load_panel()
settled = json.loads((ROOT / "diet_habit_action_expert_v1/private/SETTLED.json").read_bytes())
records = {(r["uid"], r["method"]): r for r in settled["rows"]}
output = []
for index, uid in enumerate(sorted(grades)):
    if uid not in jobs:
        continue
    scores = {}
    for method in ("BASE", "COUNT"):
        record = records[uid, method]
        values = [record["scores"]["DetailedJudge"]["match"], record["scores"]["Figure14Judge"]]
        assert all(v["positions"] == cards[uid]["positions"] for v in values)
        scores[method] = [v["matched"] for v in values]
    assert scores["COUNT"] == grades[uid]["specialist"]
    output.append({"row_index": index, **scores})
assert len(output) == 9
print(json.dumps(output, indent=2))
