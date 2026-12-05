"""Paired whole-answer Match on exposed tasks containing at least one dominant preference."""
import json
from collections import Counter, defaultdict
from pathlib import Path

rows = json.loads(Path(__file__).with_name("QWEN_WRITER_CORRECTION.json").read_text())["rows"]
assigned = [r for r in rows if r["stratum"] == "contains_C"]
paired = [r for r in assigned if all(None not in r["scores"][a] for a in ("old", "rp"))]
by_group = defaultdict(lambda: [0, 0])
signs = Counter()
totals = {arm: [0, 0] for arm in ("old", "rp")}
for row in paired:
    scores = row["scores"]
    diff = [a - b for a, b in zip(scores["old"], scores["rp"])]
    signs[tuple((x > 0) - (x < 0) for x in diff)] += 1
    for i, delta in enumerate(diff):
        by_group[row["group"]][i] += delta
        for arm in totals:
            totals[arm][i] += scores[arm][i]

print("assigned, paired, positions, groups", len(assigned), len(paired),
      sum(r["positions"] for r in paired), len(by_group))
print("QAMC-P and RP totals", totals)
print("Detailed/Figure14 signs for QAMC-P minus RP", sorted(signs.items()))
for i, label in enumerate(("Detailed", "Figure14")):
    differences = [group[i] for group in by_group.values()]
    net = sum(differences)
    print(label, "net, range omitting one group", net, net-max(differences), net-min(differences))

# Optional private input is the frozen development manifest only. Reconstruct the
# archived anonymous task/history indices in their original sorted-UID order.
import sys
import re

if len(sys.argv) == 2:
    cards = json.loads(Path(sys.argv[1]).read_text())["cards"]
    families, histories, counts = {}, {}, {}
    for uid, card in sorted(cards.items()):
        if card["domain"] != "RPEval":
            continue
        family = families.setdefault(json.dumps(card["task"], sort_keys=True), len(families) + 1)
        history = histories.setdefault(json.dumps([card["task"], card["sources"]], sort_keys=True), len(histories) + 1)
        if card["stratum"] == "contains_C":
            prompt = card["score_frames"]["DetailedJudge"]["messages"][-1]["content"]
            labels = re.findall(r"【intent】[：:]\s*([ABC]+)", prompt)
            assert len(labels) == 1 and len(labels[0]) == card["positions"]
            counts[family, history] = labels[0].count("C")
    print("number of C positions", sum(counts[r["task"], r["task_history"]] for r in paired))
    for i, track in enumerate(("Detailed", "Figure14")):
        lower = upper = 0
        for r in paired:
            c = counts[r["task"], r["task_history"]]
            assert 0 < c <= r["positions"]
            other = r["positions"] - c
            a, b = (r["scores"][arm][i] for arm in ("old", "rp"))
            lower += max(0, a-other) - min(c, b)
            upper += min(c, a) - max(0, b-other)
        print(track, "possible C-only net given task totals", lower, upper)
