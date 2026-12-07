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
opponents = defaultdict(Counter)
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
        if take and "accept_retry" in globals():
            facts = ctx["cards"][uid]["task"]["facts"]
            if uid in previous["gate_roster"]:
                visible = json.loads(wire["messages"][-1]["content"])["fixed_facts"]
                assert visible == facts
            else:
                visible = [f for f in facts if f in lines]
            if not accept_retry(texts[uid,j], second, visible):
                take = 0
                counts["blocked"] += 1
                if uid.endswith("00b95210a8d9fcfbd660"):
                    counts["blocked_on_design_letter"] += 1
        counts.update(assigned=1, retry=retry, replaced=take)
        def score(draw):
            arm = "gate" if uid in ctx["changed"] else "hybrid"
            return ctx["scores"][uid, draw, arm]
        first = score(j)
        chosen = score(alternative) if take else first
        other = score(alternative) if retry and second else first
        if retry and "observe_pair" in globals():
            observe_pair(first, other, take, bool(second))
        if take:
            bounds[0] += (chosen["joint"] if chosen else 0) - (first["joint"] if first else 1)
            bounds[1] += (chosen["joint"] if chosen else 1) - (first["joint"] if first else 0)
        if first is None or chosen is None or other is None:
            continue
        if take:
            changes[str((chosen["joint"] - first["joint"], chosen["completeness"] - first["completeness"]))] += 1
        if "accept_retry" in globals():
            group = "design" if uid.endswith("00b95210a8d9fcfbd660") else "other"
            counts[group + "_joint_delta"] += chosen["joint"] - first["joint"]
            counts[group + "_completeness_delta"] += chosen["completeness"] - first["completeness"]
        if "accept_retry" in globals():
            paired = {"guard": chosen, "first": first,
                      "gate": ctx["scores"][uid, j, "gate"],
                      "selectivity": ctx["scores"][uid, j, "selectivity"]}
            if all(value is not None for value in paired.values()):
                for name, value in paired.items():
                    opponents[name].update({field: value[field] for field in fields})
                    opponents[name]["orders"] += 1
        counts["common"] += 1
        profiles[ctx["cases"][uid]["analysis_group_id"]] += chosen["joint"] - first["joint"]
        for key in fields:
            totals["first"][key] += first[key]
            totals["policy"][key] += chosen[key]
            totals["uniform_x2"][key] += first[key] + other[key]
print(json.dumps(dict(counts=counts, joint_completeness_changes=changes, totals=totals, bounds=bounds,
                      profile_joint_deltas=sorted(profiles.values()), **({"matched_opponents": opponents} if opponents else {})), indent=2))
