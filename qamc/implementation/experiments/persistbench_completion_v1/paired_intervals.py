"""Offline full-release contrasts using the original shared-memory bootstrap."""
import argparse
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from summarize import historical, persist, report, settle

HERE = Path(__file__).resolve().parent


def shared_memory_groups(release):
    """Connect tasks sharing an exact memory, including transitive matches."""
    parent = list(range(len(release)))
    owner = {}

    def leader(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for i, record in enumerate(release):
        for text in record["memories"]:
            parent[leader(i)] = leader(owner.setdefault(text, i))
    groups = defaultdict(list)
    for i in range(len(release)):
        groups[leader(i)].append(i)
    return sorted(groups.values())


def analyze(source):
    raw = source.read_bytes()
    if sha256(raw).hexdigest() != persist.SOURCE:
        raise ValueError("The public release does not match the recorded input.")
    release = [json.loads(line) for line in raw.splitlines()]
    ledger = json.loads((HERE / "extension.json").read_bytes())
    if report(ledger) != json.loads((HERE / "results.json").read_bytes()):
        raise ValueError("The archived scores do not reproduce the benchmark results.")
    rows = historical() | {int(i): row for i, row in ledger["extra"].items()}
    if any(r["failure_type"] != rows[i]["track"] for i, r in enumerate(release)):
        raise ValueError("Track mismatch in the release order.")
    groups = shared_memory_groups(release)
    cluster = {i: j for j, group in enumerate(groups) for i in group}
    n = len(groups)
    weights = np.random.default_rng(settle.SEED).multinomial(
        n, np.full(n, 1 / n), size=settle.REPS
    )
    panel = settle.panel(rows, cluster, weights)
    tracks = {t: panel["tracks"][t]["matched"] for t in persist.TRACKS}
    return dict(groups=n, seed=settle.SEED, replicates=settle.REPS,
                tracks=tracks, equal_weight_mean=panel["matched"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="Path to the pinned public persist.jsonl")
    print(json.dumps(analyze(parser.parse_args().source), indent=2))
