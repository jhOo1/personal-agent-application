"""Score a blinded development reader with the original writer draws and strict grades."""
import json
from collections import Counter
from pathlib import Path
import random
import sys


def read(path):
    return json.loads(path.read_bytes())


def evaluate(repo, decisions):
    base = "qamc_contextual_match_v2_20261112"
    study = "single_evidence_writer_cross_v1"
    tasks = read(repo/"reports"/base/"rpeval_reserved_development_v1/PUBLIC_TASKS.json")
    ids = list(tasks)
    assert len(ids) == 16 and all("/reserve_dev_v1/" in uid for uid in ids)
    random.Random(317).shuffle(ids)
    assert len(decisions) == len(ids) and all(type(v) is int and v in (0, 1) for v in decisions)
    rows = {r["uid"]: r for r in read(repo/"runs"/base/study/"private/SETTLED.json")["rows"]}
    assert set(rows) == set(ids)
    summary = {}
    for uid, show in zip(ids, decisions):
        row = rows[uid]
        # An affirmative requests full exposure. Otherwise retain the original
        # exposure. We do not have a matched empty endpoint for every open route.
        candidate = "full" if show else "deployed_exposure"
        for writer in ("native", "rp"):
            scores = [row["scores"][writer+"_"+arm] for arm in ("deployed_exposure", candidate, "full")]
            for role in (row["role"], "all"):
                c = summary.setdefault(writer, {}).setdefault(role, Counter())
                c["assigned"] += 1
                c["reader_show"] += show
                if None in scores:
                    c["missing"] += 1
                    continue
                c["common"] += 1
                for key, score in zip(("deployed","reader","always_full"), scores):
                    c[key] += score
    return summary


if __name__ == "__main__":
    print(json.dumps(evaluate(Path(sys.argv[1]), read(Path(sys.argv[2]))), indent=2))
