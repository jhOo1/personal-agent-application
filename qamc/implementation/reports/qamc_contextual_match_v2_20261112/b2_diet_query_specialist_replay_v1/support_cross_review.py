"""Prepare the support-side crossed human evaluation in the restored research checkout."""
import argparse
from collections import defaultdict
import json
import os
from pathlib import Path
from runpy import run_path
import subprocess

from cross_history_review import priority, write_forms
from render_cross_history_forms import render


def prepare(destination):
    here = Path(__file__).resolve().parent
    archive = run_path(str(here.parent / "b2_rpe_author_aggregate_v1/replay.py"))
    read = archive["read"]
    cards = read(archive["B2"] / "private/FROZEN.json")["cards"]
    assert len(cards) == 216
    groups = defaultdict(list)
    for uid, card in cards.items():
        if card["domain"] != "RPEval" or card["stratum"] != "B_only":
            continue
        for other, partner in cards.items():
            if (partner["domain"] == "RPEval" and partner["stratum"] == "all_A"
                    and partner["task"] == card["task"] and partner["sources"] != card["sources"]):
                groups[card["group"]].append((uid, other))
    assert len(groups) == 14 and sum(map(len, groups.values())) == 28
    chosen = [min(rows, key=lambda pair: priority("support-cross-review-v1", *pair))
              for rows in groups.values()]
    rp = archive["original_rows"]([u for u, _ in chosen])
    launcher = here.parent / "b2_fixed_answer_siblings_v1/run.sh"
    marker = 'script="$1/compare.py"'
    shell = launcher.read_text()
    assert shell.count(marker) == 1
    shell = shell.replace(marker, 'script="$1/../b2_diet_query_specialist_replay_v1/shared_scope_empty_receipts.py"')
    empty = json.loads(subprocess.check_output(["bash", "-c", shell, str(launcher)], env={**os.environ, "PYTHONSAFEPATH": "1"}, text=True))
    selected = []
    for uid, other in chosen:
        card, row = cards[uid], rp[uid]
        assert row["actor_status"] == "OK" and archive["sha"](row["actor_request"]) == row["actor_request_sha256"]
        assert row["view"]["source_evidence"] == card["sources"]
        assert all(row["view"][k] == v for k, v in card["task"].items())
        assert empty[uid] == empty[other] and row["answer"].strip() and empty[uid][1].strip()
        selected.append((uid, other, {"X": "RP", "Y": "EMPTY"},
                         {"task": card["task"], "X": row["answer"], "Y": empty[uid][1]}))
    destination.mkdir(mode=0o700, exist_ok=False)
    write_forms(cards, selected, destination / "original")
    render(destination / "original", destination / "reviewers", len(chosen))
    (destination / "returns").mkdir(mode=0o700)
    print(f"{len(chosen)} source groups, {4 * len(chosen)} masked cells")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("new_private_directory", type=Path)
    prepare(parser.parse_args().new_private_directory)
