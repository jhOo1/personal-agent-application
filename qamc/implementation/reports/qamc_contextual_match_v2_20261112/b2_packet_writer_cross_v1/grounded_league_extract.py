"""Join two first-draw methods to the public development rows without exposing task text."""
from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
with redirect_stdout(StringIO()):
    import grounded_replay as g
    sys.path.insert(0, str(HERE.parent / "b2_fixed_answer_siblings_v1"))
    import completion as c
    pin, (_, cards, answers, _, marks, _) = c.old.main(completion=c.capture)
assert pin == c.READ(c.PIN) and c.registration(pin) == c.READ(c.REG)
for uid,t,donor,h in pin["aliases"]:
    marks[uid,c.ARM,t] = c.old.grade(c.old.stage_file(c.RUN,t,donor,c.ARM,h),
        cards[uid],answers[uid,c.ARM],t,pin["service"],cards)
rows = g.READ(HERE.parent / "b2_same_task_delivery_v1/PAIRED_ROWS.json")
out = []
families, inputs = {}, {}
for (u, card), row in zip(sorted(cards.items()), rows, strict=True):
    assert card["task"] == g.cards[u]["task"] and card["sources"] == g.cards[u]["sources"]
    assert (families.setdefault(g.sha(card["task"]),len(families)+1),
            inputs.setdefault(g.sha([card["task"],card["sources"]]),len(inputs)+1),
            card["positions"], card["stratum"]) == (row["family"],row["input_group"],row["positions"],row["stratum"])
    def values(arm):
        return [v["matched"] if (v := g.scores[u][arm].get(t)) else None for t in g.tracks]
    assert values("base") == row["scores"]["CONSENSUS_EMPTY_NATIVE"]
    out.append({"grounded":values("grounded"), "query_only":[v[0] if (v := marks.get((u,c.ARM,t))) else None for t in g.tracks]})
print(json.dumps(out, separators=(",",":")))
