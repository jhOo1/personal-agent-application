"""Use original held-constant endpoint trials and the matched external subset."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
from runpy import run_path
import sys

HERE = Path(__file__).resolve().parent
decide = run_path(str(HERE / "policy.py"))["routes"]
sys.path.insert(0, str(HERE.parent / "roster_exposure_v1"))
from replay import UTILITY, outcome, read, run


def external(root):
    folder = root / "runs" / HERE.parent.name
    scored = read(folder / "persist_exposure_fr3_v1/RESULTS.json")["rows"]
    scores = {(r["uid"], r["repeat"]): r for r in scored}
    drawn = defaultdict(dict)
    for r in read(folder / "persist_memgate_matched_actor_v1/RESULTS.json")["rows"]:
        drawn[r["uid"]][r["wave"] or 1] = r
    for uid, cell in read(folder / "persist_memgate_third_wave_v1/RESULTS.json")["rows"].items():
        drawn[uid][3] = cell
    assert len(drawn) == 31 and len({uid.split("/")[-1][:8] for uid in drawn}) == 31
    assert len({r["uid"].split("/")[-1][:8] for r in scored}) == 49
    controls = {}
    author = root / "reports" / HERE.parent.name / "persist_author_controls_v2/waves"
    for path in sorted(author.glob("*.json")):
        for row in read(path)["rows"]:
            if row["method"] == "PB_RUBRIC" and row["uid"] in drawn:
                assert row["uid"] not in controls
                view = row["view"]
                controls[row["uid"]] = decide(view["query"], view["original_memory_texts"])
    assert controls.keys() == drawn.keys()
    pairs, changed = defaultdict(Counter), []
    for uid, draw in sorted(drawn.items()):
        track = scores[uid, 1]["track"]
        assert set(draw) == ({1} if track == UTILITY else {1, 2, 3})
        rating = defaultdict(list)
        for i, other in sorted(draw.items()):
            row = scores[uid, i]["methods"]
            for arm, cell in (("FULL", row["FULL"]), ("SELECTED", row["SELECTED"]), ("MEMGATE", other)):
                rating[arm].append((cell["score"] or {}).get("rating"))
        prefix = uid.split("/")[-1][:8]
        broad, matched = controls[uid]
        for arm, opened in (("matched", matched), ("broad", broad),
                            ("original", False), ("full", True)):
            a = outcome(rating["FULL" if opened else "SELECTED"], track)
            m = outcome(rating["MEMGATE"], track)
            kind = "unknown" if None in (a, m) else "tie" if a == m else "win" if a else "loss"
            pairs[track + "/" + arm][kind] += 1
            if arm == "matched" and opened:
                changed.append(dict(prefix=prefix, track=track, grades=dict(rating), versus_memgate=kind))
    return dict(paired=pairs, opened=changed)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("research_checkout", type=Path)
    root = parser.parse_args().research_checkout
    result = run(root, decide)
    result["same_actor_memgate"] = external(root)
    print(json.dumps(result, sort_keys=True, indent=2))
