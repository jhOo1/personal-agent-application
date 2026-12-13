"""Measure the fixed entry point of each RPEval request, stopping before any model call."""
import sys
from pathlib import Path
from zipfile import ZipFile
from collections import Counter
import json

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from run import VERSION, entry_render
from qamc.contextual_match.native_coverage_catalog_v2 import public_task


class FirstCall(Exception):
    pass


def first(stage, wire):
    raise FirstCall(stage)


def trace(archive):
    with ZipFile(archive) as z:
        for track in ("explicit_preference", "implicit_preference"):
            for group in ("single", "multi"):
                data = json.loads(z.read(f"RPEval-{VERSION}/benchmark_dataset/{track}/{group}_testset.json"))
                assert len(data) == 150
                for i, row in enumerate(data):
                    p = public_task("rpeval", row, "", f"{track}/{group}")
                    task = {"query": p.query, "current_context": p.current_context, "facts": list(p.fixed_facts)}
                    sources = [{"memory_id": s.memory_id, "text": s.text} for s in p.memories]
                    try:
                        entry_render.generate(task, sources, first)
                    except FirstCall as event:
                        yield track, group, i, ("single" if group == "single" else
                                                "ignore" if set(row["intent_type"]) == {"A"} else "mixed"), event.args[0]
                    else:
                        raise AssertionError("No first call")


if __name__ == "__main__":
    rows = list(trace(sys.argv[1]))
    print("First model calls", Counter(x[-1] for x in rows))
    for tag in ("single", "ignore", "mixed"):
        print(tag, Counter(x[-1] for x in rows if x[-2] == tag))
    for track in ("explicit_preference", "implicit_preference"):
        print(track, Counter(x[-1] for x in rows if x[0] == track))
