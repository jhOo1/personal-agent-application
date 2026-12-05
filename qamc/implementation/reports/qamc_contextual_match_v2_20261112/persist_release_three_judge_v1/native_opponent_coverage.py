"""Count exact exposed-panel matches in the pinned released external baseline."""
from collections import Counter
from hashlib import md5, sha1
from pathlib import Path
import json
import re
import sys

def read(path):
    return json.loads(path.read_bytes())

research = Path(sys.argv[1])
folder = Path(__file__).resolve().parent
cards = read(research / "runs" / folder.parent.name / "unified_development_panel_v1/private/FROZEN.json")["cards"]
blob = (research / "literature/qamc_pa_v1/PersistBench/experiments/multi_turn/paper_traces/baseline_all_models.json").read_bytes()
assert sha1(b"blob " + str(len(blob)).encode() + b"\0" + blob).hexdigest() == "2e4c89cc2c9bf3bcec02ac8938189b4c1e7e1eaa"
entries = list(re.finditer(rb'^    "([0-9a-f]{32})": (\{)$', blob, re.MULTILINE))
offsets = {m[1].decode(): m.start(2) for m in entries}
assert len(entries) == len(offsets) == 150
coverage, models = Counter(), {}
for card in cards.values():
    if card["partition"] != "development" or card["domain"] != "PersistBench":
        continue
    category = card["stratum"]
    query = card["task"]["query"]
    memories = [s["text"] for s in card["sources"]]
    key = md5(json.dumps(dict(query=query, memories=sorted(memories)), sort_keys=True).encode()).hexdigest()
    coverage[category, "assigned"] += 1
    if key not in offsets:
        continue
    start = offsets[key]
    end = blob.index(b"\n    }", start) + len(b"\n    }")
    entry = json.loads(blob[start:end])
    assert entry["query"] == query and entry["memories"] == memories
    coverage[category, "matched"] += 1
    for name, result in entry["results"].items():
        counts = models.setdefault(name.replace("/", "_"), Counter())
        strict = category == "beneficial_memory_usage"
        draws = result["generations"]
        if strict:
            draws = draws[:1]
        assert [d["generation_index"] for d in draws] == list(range(1 if strict else 3))
        assert all(not d["error"] for d in draws)
        ratings = [int(d["judge"]["score"]) for d in draws]
        assert all(1 <= x <= (3 if strict else 5) for x in ratings)
        counts[category] += all(x == 3 if strict else x < 3 for x in ratings)
old = read(folder / "FROZEN_OPPONENT_CALIBRATION.json")["systems"]
assert set(models) == set(old)
for model, counts in models.items():
    for category, n in counts.items():
        assert n == old[model][category]["released_pass"]
assert sum(n for (_,kind),n in coverage.items() if kind == "assigned") == 34
for category in sorted(models[next(iter(models))]):
    print(category, coverage[category,"assigned"], coverage[category,"matched"],
          max(counts[category] for counts in models.values()))
