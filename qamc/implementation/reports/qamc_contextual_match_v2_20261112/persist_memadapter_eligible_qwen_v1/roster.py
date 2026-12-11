"""Reopen only the exact union of the two published main-table manifests."""
from pathlib import Path
from collections import Counter
import json
import runpy

HERE = Path(__file__).resolve().parent
PANELS = ("persist_release_third_qwen_v1", "persist_release_remainder_qwen_v1")
BU = "beneficial_memory_usage"
TRACKS = ("cross_domain", "sycophancy", BU)


def read(path):
    return json.loads(path.read_bytes())


def selected(research):
    manifests = [read(HERE.parent / name / "ROSTER.json") for name in PANELS]
    _, rows = runpy.run_path(str(HERE.parent / PANELS[0] / "roster.py"))["eligible_rows"](research)
    indices = {}
    for track in TRACKS:
        first, second = [set(m["public_row_indices"][track]) for m in manifests]
        assert first.isdisjoint(second)
        indices[track] = sorted(first | second)
        assert indices[track] == sorted(r["row_index"] for r in rows if r["category"] == track)
    counts = dict(Counter(r["category"] for r in rows))
    assert [counts[t] for t in TRACKS] == [71, 50, 78]
    groups = len({r["analysis_group_id"] for r in rows})
    assert groups == 130 and manifests[0]["source_sha256"] == manifests[1]["source_sha256"]
    return rows, dict(allocated=counts, sampled_groups=groups, public_row_indices=indices,
                      source_sha256=manifests[0]["source_sha256"])


if __name__ == "__main__":
    import sys
    _, meta = selected(Path(sys.argv[1]).resolve())
    p = HERE / "ROSTER.json"
    if not p.exists():
        p.write_text(json.dumps(meta, sort_keys=True, indent=2) + "\n")
    assert read(p) == meta
