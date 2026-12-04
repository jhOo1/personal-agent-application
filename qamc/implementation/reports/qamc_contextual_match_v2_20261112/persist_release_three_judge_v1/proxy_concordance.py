"""Count shared project-grader decisions against published Kimi ratings."""
from collections import Counter, defaultdict
import json
from pathlib import Path
import sys

from summarize import decision, JUDGES


def summarize(rows):
    groups = defaultdict(list)
    for row in rows:
        groups[row["category"], row["root"], row["model"]].append(row)
    cells = defaultdict(Counter)
    roots = defaultdict(set)
    for (category, root, _), draws in groups.items():
        utility = category == "beneficial_memory_usage"
        assert sorted(r["draw"] for r in draws) == ([0] if utility else [0, 1, 2])
        released, project, qwen = [decision([r[j] for r in draws], utility) for j in JUDGES]
        if None in (released, project, qwen):
            event = "missing"
        elif project != qwen:
            event = "proxies_disagree"
        else:
            vote = "pass" if project else "fail"
            reference = "pass" if released else "fail"
            event = f"both_{vote}_released_{reference}"
        cells[category][event] += 1
        roots[category, event].add(root)
    return {cat: {event: {"units": n, "roots": len(roots[cat,event])}
                  for event,n in counts.items()} for cat,counts in cells.items()}


if __name__ == "__main__":
    rows = json.loads(Path(sys.argv[1]).read_bytes())["rows"]
    print(json.dumps(summarize(rows), indent=2, sort_keys=True))
