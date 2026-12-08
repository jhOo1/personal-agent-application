"""Compare archived query-only writers within an identical task and ignore history."""
from collections import Counter, defaultdict
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
WRITERS = ("FIGURE17_EMPTY", "CLOSED_E")


def compare(support, drive, home):
    def group(rows):
        grouped = defaultdict(list)
        for row in rows:
            grouped[row["task"], row["ignore"]].append(row)
        return grouped

    support, drive = group(support), group(drive)
    shared = sorted(support.keys() & drive.keys())
    positions = {(row["task"], row["task_history"]): row["positions"] for row in home}
    sources = set()
    for anchor in shared:
        source, = {row["group"] for row in support[anchor] + drive[anchor]}
        sources.add(source)
    outcomes = {
        role: {writer: dict(Counter(row[writer] for anchor in shared for row in arm[anchor]))
               for writer in WRITERS}
        for role, arm in (("support", support), ("drive", drive))
    }
    # A history can enter multiple comparisons. These counts are descriptive.
    matched_counts = {writer: Counter() for writer in WRITERS}
    for anchor in shared:
        for a in support[anchor]:
            for b in drive[anchor]:
                if positions[a["task"], a["applicable"]] != positions[b["task"], b["applicable"]]:
                    continue
                for writer in WRITERS:
                    matched_counts[writer][f"{a[writer]}/{b[writer]}"] += 1
    return dict(tasks=len({task for task, _ in shared}), source_groups=len(sources),
                ignore_anchors=len(shared), outcomes=outcomes, same_position_counts=matched_counts)


def from_archive():
    def read(name):
        return json.loads((HERE / name).read_bytes())
    return compare(read("SUPPORT_FIXED_CONTROLS.json")["pairs"],
                   read("ALL_PAIR_FIXED_CONTROLS.json")["pairs"],
                   read("QWEN_WRITER_CORRECTION.json")["rows"])


if __name__ == "__main__":
    print(json.dumps(from_archive(), indent=2, sort_keys=True))
