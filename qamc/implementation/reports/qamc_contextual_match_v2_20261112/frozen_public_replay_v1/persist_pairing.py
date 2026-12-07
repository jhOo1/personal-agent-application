"""Count coupled outcomes without imputing incomplete three-draw deployments."""
import json
from collections import Counter, defaultdict
from pathlib import Path

source = Path(__file__).with_name("persistence.json")
data = json.loads(source.read_text())
assert data["columns"][:3] == ["track", "candidate", "memgate"]
counts = defaultdict(Counter)
for track, candidate, memgate, _, _, frequency in data["patterns"]:
    counts[track][f"{candidate}/{memgate}"] += frequency
print(json.dumps(counts, indent=2, sort_keys=True))
