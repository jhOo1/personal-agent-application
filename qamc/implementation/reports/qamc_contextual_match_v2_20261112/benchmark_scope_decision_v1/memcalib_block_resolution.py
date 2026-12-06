"""Development-only diagnostic for predictions constrained to one level per block."""
from collections import Counter
import hashlib
from itertools import islice
import json
from pathlib import Path
import sys


def audit(path, count=96):
    totals = Counter()
    domains = Counter()
    classes = Counter()
    digest = hashlib.sha256()
    scs = 0.0
    with path.open("rb") as source:
        for line in islice(source, count):
            digest.update(line)
            row = json.loads(line)
            targets = {a["atom_id"]: "ABC".index(a["u_star"]) for a in row["memories"]}
            assert len(targets) == len(row["memories"])
            used = []
            distance = 0
            for block in row["memory_blocks"]:
                ids = block["atom_ids"]
                levels = [targets[i] for i in ids]
                assert levels
                used.extend(ids)
                totals["blocks"] += 1
                totals["mixed_blocks"] += len(set(levels)) > 1
                totals["atoms_in_mixed_blocks"] += len(levels) if len(set(levels)) > 1 else 0
                distance += min(sum(abs(x - v) for x in levels) for v in range(3))
            assert len(used) == len(set(used)) and set(used) == set(targets)
            classes.update(a["u_star"] for a in row["memories"])
            domains[row["domain"]] += 1
            totals.update(tasks=1, atoms=len(targets), best_uniform_exact=int(distance == 0),
                          best_uniform_total_distance=distance)
            scs += 0.5 ** distance
    assert totals["tasks"] == count
    return dict(counts=totals, domains=domains, target_counts=classes,
                best_uniform_mean_scs=scs / count, prefix_sha256=digest.hexdigest())


if __name__ == "__main__":
    print(json.dumps(audit(Path(sys.argv[1])), indent=2, sort_keys=True))
