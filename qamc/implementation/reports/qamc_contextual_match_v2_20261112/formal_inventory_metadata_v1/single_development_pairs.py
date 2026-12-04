"""Read only the explicitly transferred 16-task development archive."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path


def analyze(folder):
    tasks = json.loads((folder / "PUBLIC_TASKS.json").read_bytes())
    rows = json.loads((folder / "RESULT_ROWS.json").read_bytes())
    if len(tasks) != 16 or any("/reserve_dev_v1/" not in uid for uid in tasks):
        raise ValueError("Expected the historical 16-task development transfer")
    labels, scores = {}, defaultdict(dict)
    for row in rows:
        uid = row["uid"]
        assert uid in tasks and labels.setdefault(uid, row["author_label"]) == row["author_label"]
        assert uid not in scores[row["method"]]
        s = row.get("score")
        scores[row["method"]][uid] = "unknown" if not s else str(s["matched"])
        if s:
            assert s["total"] == 1 and s["matched"] in (0, 1)
    families = defaultdict(dict)
    for uid, task in tasks.items():
        key = json.dumps([task[k] for k in ("query", "current_context", "fixed_facts")], sort_keys=True)
        track = uid.split("/")[-2]
        assert track not in families[key]
        families[key][track] = uid
    transitions = Counter()
    patterns = defaultdict(Counter)
    different_texts = 0
    for tracks in families.values():
        exp, imp = tracks["explicit"], tracks["implicit"]
        mem = [[m["text"] for m in tasks[u]["memories"]] for u in (exp, imp)]
        different_texts += mem[0] != mem[1]
        transitions[labels[exp] + "/" + labels[imp]] += 1
        for method, panel in scores.items():
            patterns[method][panel[exp] + "/" + panel[imp]] += 1
    return dict(tasks=len(tasks), pairs=len(families), different_memory_texts=different_texts,
                explicit_implicit_labels=transitions, explicit_implicit_match=patterns)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("restored_development_folder", type=Path)
    print(json.dumps(analyze(parser.parse_args().restored_development_folder), indent=2, sort_keys=True))
