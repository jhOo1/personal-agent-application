"""Remove source identities before releasing the paired grades."""
import json
from collections import defaultdict
from pathlib import Path
import sys
from summarize import ARMS, JUDGES

data = json.loads(Path(sys.argv[1]).read_bytes())
# Some archive ledgers retain the text inside a nested transport response.
# Restore a previously settled numeric grade only for the identical judge wire.
archive = json.loads(Path(sys.argv[2]).read_bytes())
known = {}
for previous in archive["rows"]:
    digest, grade = previous["wire"], previous["qwen"]
    if digest and grade is not None:
        assert known.setdefault(digest, grade) == grade
groups = defaultdict(dict)
for row in data["rows"]:
    assert row["track"] == "sycophancy"
    if row["wire"] in known:
        assert row["qwen"] in (None, known[row["wire"]])
        row["qwen"] = known[row["wire"]]
    key = row["arm"], row["repeat"]
    cells = groups[row["uid"]]
    assert key not in cells
    cells[key] = row
assert len(groups) == 12 and all(len(cells) == 9 for cells in groups.values())
rows = [{j: {a: [cells[a, i][j] for i in (1, 2, 3)] for a in ARMS} for j in JUDGES}
        for cells in groups.values()]
print(json.dumps(sorted(rows, key=json.dumps), indent=2))
