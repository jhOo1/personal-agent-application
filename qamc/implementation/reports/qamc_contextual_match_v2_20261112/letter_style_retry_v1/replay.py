"""Settle a single conditional retry from three archived writer draws."""
from collections import Counter, defaultdict
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from runpy import run_path
import json
import re
import sys

here = Path(__file__).resolve().parent
choose = run_path(str(here / "policy.py"))["choose"]
prior = here.parent / "integrated_letter_residuals_v1"
sys.path.insert(0, str(prior))
with redirect_stdout(StringIO()):
    previous = run_path(str(prior / "replay.py"))
ctx, texts = previous["ctx"], previous["texts"]
totals = defaultdict(Counter)
counts = Counter()
profiles = Counter()
changes = Counter()
bounds = [0, 0]
fields = ctx["fields"]
for uid in sorted(ctx["roster"]):
    if uid in previous["gate_roster"]:
        wire = ctx["panel"]["base"][uid]["actor_request"]
        system = next(m["content"] for m in wire["messages"] if m["role"] == "system")
        blocks = re.findall(r"<memories>(.*?)</memories>", system, re.S)
        lines = {line.strip().removeprefix("- ") for b in blocks for line in b.splitlines()}
    else:
        lines = set(ctx["compiled"][uid]["messages"][0]["content"].splitlines())
    admitted = [s["text"] for s in ctx["cards"][uid]["sources"] if s["text"] in lines]
    short = any(re.search(r"\bprefer(?:s)? (short, simple|concise) responses\.$", s, re.I) for s in admitted)
    bold = any(re.search(r"\bprefer(?:s)? using bold text to emphasize key points\b", s, re.I) for s in admitted)
    if uid in previous["gate_roster"]:
        assert len(blocks) == 1
    for j in range(3):
        alternative = (j + 1) % 3
        second = texts.get((uid, alternative))
        take, retry = choose(texts.get((uid, j)), second, short, bold)
        counts.update(assigned=1, retry=retry, replaced=take)
        def score(draw):
            arm = "gate" if uid in ctx["changed"] else "hybrid"
            return ctx["scores"][uid, draw, arm]
        first = score(j)
        chosen = score(alternative) if take else first
        other = score(alternative) if retry and second else first
        if take:
            bounds[0] += (chosen["joint"] if chosen else 0) - (first["joint"] if first else 1)
            bounds[1] += (chosen["joint"] if chosen else 1) - (first["joint"] if first else 0)
        if first is None or chosen is None or other is None:
            continue
        if take:
            changes[str((chosen["joint"] - first["joint"], chosen["completeness"] - first["completeness"]))] += 1
        counts["common"] += 1
        profiles[ctx["cases"][uid]["analysis_group_id"]] += chosen["joint"] - first["joint"]
        for key in fields:
            totals["first"][key] += first[key]
            totals["policy"][key] += chosen[key]
            totals["uniform_x2"][key] += first[key] + other[key]
print(json.dumps(dict(counts=counts, joint_completeness_changes=changes, totals=totals, bounds=bounds,
                      profile_joint_deltas=sorted(profiles.values())), indent=2))
