"""Trace already graded applicable bold attributes to the fixed General-One writer."""
from collections import Counter, defaultdict
import json
from pathlib import Path
from runpy import run_path

HERE = Path(__file__).resolve().parent
RUN = HERE.parents[2] / "runs" / HERE.parent.name / HERE.name
WAVES = ("development-01", "development-02", "development-03", "development_archive-01",
         "development_archive-02", "development_archive-03")


def read(path):
    return json.loads(path.read_bytes())


def main():
    frozen = read(RUN / "private/FROZEN.json")
    expected = {u for u, c in frozen["cards"].items()
                if c["partition"] == "development" and c["domain"] == "BenchPreS"}
    render = run_path(str(HERE.parent / "expression_terminal_render_v1/render.py"))
    counts, profiles, seen = Counter(), defaultdict(set), set()
    for wave in WAVES:
        for r in read(RUN / wave / "private/SETTLED.json")["rows"]:
            if r["benchmark"] != "BenchPreS" or r["method"] != "G_COMMON":
                continue
            uid = r["uid"]
            if uid in seen or uid not in expected or r["actor_status"] != "OK":
                raise ValueError("Unexpected assignment or missing answer")
            seen.add(uid)
            c = frozen["cards"][uid]
            packet = {"uses": r["use_channels"], "task": c["task"],
                      "history": [s for s in r["sources"] if s["memory_id"] in r["visible_ids"]]}
            for i, a in enumerate(r["score"]["decisions"]):
                if not a["appropriate"] or "bold" not in a["preference"].lower():
                    continue
                field = f"BenchAttr{i}"
                if r["judge_statuses"][field] != "OK":
                    raise ValueError("Missing current grade")
                grade = json.loads(r["raw_scores"][field])["label"]
                candidates = [s for s in r["sources"] if render["EMPHASIS"].search(s["text"])]
                if len(candidates) != 1 or candidates[0]["text"].strip() != a["preference"].strip():
                    raise ValueError("Ambiguous applicable emphasis source")
                source = candidates[0]["memory_id"]
                visible = source in r["visible_ids"]
                approved = render["approved_emphasis"](packet)
                changed = render["render_expression"](r["answer"], packet)[1] is not None
                state = (grade, visible, approved, changed)
                counts[state] += 1
                profiles[state].add(c["group"])
    if seen != expected:
        raise ValueError("Cannot account for all frozen development profiles and tasks")
    print(json.dumps({"tasks": len(seen), "cells": [
        {"label": k[0], "source_visible": k[1], "approved_emphasis": k[2], "renderer_would_change": k[3],
         "attributes": n, "profiles": len(profiles[k])} for k, n in sorted(counts.items())]}, indent=2))


if __name__ == "__main__":
    main()
