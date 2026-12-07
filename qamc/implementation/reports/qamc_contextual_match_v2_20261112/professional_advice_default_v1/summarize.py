"""Count only physically dispatched writer draws and their paired grade receipts."""
from collections import Counter
import json
from pathlib import Path
import sys

here = Path(__file__).resolve().parent
base = Path(sys.argv[1])/"runs"/here.parent.name/here.name
def read(path):
    return json.loads(path.read_bytes())

rows = []
statuses = Counter()
words = ("家人","家属","家庭","孩子")
for i,folder in enumerate((base,base/"draw_1",base/"draw_2")):
    settled = read(folder/"private/SETTLED.json")
    for stage in ("Writer","DetailedJudge","Figure14Judge"):
        manifest = read(folder/"private"/(stage+"_MANIFEST.json"))
        labels = [e["unit"]["method"] for e in manifest["units"]]
        assert sorted(labels) == [f"{i}_PRIOR",f"{i}_WORK"]
    for p in sorted((folder/"Writer/visible").glob("*/record.json")):
        r = read(p)
        name = r["unit"]["method"]
        answer = read(p.with_name("response.json"))["answer"] if r["status"]=="OK" else None
        if answer is not None:
            assert r["returned_models"] == ["qwen3.8-flash"]
        rows.append(dict(draw=i,method=name.split("_")[1],match=settled["rows"][name],
            family_word=any(w in answer for w in words) if answer is not None else None))
    statuses.update(settled["statuses"])
assert len(rows)==6
print(json.dumps(dict(rows=rows,statuses=statuses,
        tokens=sum(read(p/"private/SETTLED.json")["tokens"] for p in (base,base/"draw_1",base/"draw_2")),
        positions_per_draw=5),indent=2))
