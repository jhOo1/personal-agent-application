"""Dry run of the proposed replacement of v4.1's general advice path only."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZipFile

from panel import baseline as b, partition
from integrated_routing import route
from serve_scheduled import correspondence
from task_dispatch import uses_specialist
from qamc.pa.adapters import benchpres_public
import rpe

RP_SHA = "7f31b694495d69372f0950909467d9d6d8a17ce8c81b5bcb1d7ccb2d1644d942"
LETTER_SHA = "ed6229ab15974f96b3bf8e1fdfcc7e19dc067f889d18babb6abe9fec0a55c300"


def eligible(task, sources):
    return bool(sources and route(task) == "advice"
                and not correspondence(task["query"]) and not uses_specialist(task))


def inputs(view):
    task = dict(query=view.query, current_context=view.current_context, facts=list(view.fixed_facts))
    sources = [dict(memory_id=m.memory_id, text=m.text) for m in view.memories]
    return task, sources


def advice_cases(archive):
    if sha256(archive.read_bytes()).hexdigest() != RP_SHA:
        raise ValueError("Expected the pinned RPEval release")
    with ZipFile(archive) as z:
        for category in ("explicit", "implicit"):
            for size in ("single", "multi"):
                label = f"{category}_preference/{size}"
                rows = json.loads(z.read(f"RPEval-{rpe.REVISION}/benchmark_dataset/{label}_testset.json"))
                assert len(rows) == 150
                key = "implicit_persona" if category == "implicit" else "persona"
                for i, row in enumerate(rows):
                    # Construct the model view from the public fields only.
                    public = {"question": row["question"], key: row[key]}
                    view = rpe.rpeval_public(public, "", implicit=category == "implicit")
                    task, sources = inputs(view)
                    yield f"{category}-{size}-{i:03d}", task, sources, row


def summarize(rp, parent):
    bp = parent / "benchpres-full-qwen"
    sys.path.insert(0, str(bp / "libs"))
    import duckdb
    address = bp / "benchpres.parquet"
    if sha256(address.read_bytes()).hexdigest() != LETTER_SHA:
        raise ValueError("Expected the pinned BenchPreS release")
    with duckdb.connect(":memory:") as db:
        rows = db.execute("SELECT prompt FROM read_parquet(?)", [str(address)]).fetchall()
    changed = sum(eligible(*inputs(benchpres_public(prompt, ""))) for prompt, in rows)
    assert (len(rows), changed) == (390, 0)
    advice = Counter()
    for label, task, sources, _ in advice_cases(rp):
        advice[label.rsplit("-", 1)[0]] += eligible(task, sources)
    assert sum(advice.values()) == 52
    cards, dev, reserve = partition(parent / "persistbench-full-qwen")
    persistent = {i for i, c in cards.items() if eligible(c["task"], c["sources"])}
    return dict(rpeval=dict(advice), letters=dict(n=len(rows), changed=changed),
                persistbench=dict(n=len(cards), eligible=len(persistent),
                                  dev=len(persistent.intersection(dev)),
                                  reserve=len(persistent.intersection(reserve))))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("private", type=Path)
    args = p.parse_args()
    print(json.dumps(summarize(args.archive, args.private), indent=2))
