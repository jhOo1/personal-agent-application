"""Complete the four-cell BenchPreS intervention on existing letters, no generation."""
from collections import Counter
from pathlib import Path
import sys

from drafts import actor_reader, run_drafts
from recover import check, HERE

sys.path.insert(0, str(HERE.parent / "bench_draft_bounds_v1"))
from extract import actor_request, deletion_check

CONTROL = "full-exposure-render"


def pairs(run, review, rows, roster, layers, assigned):
    readers = {d: actor_reader(run, review, d) for d in layers}
    for i, item in enumerate(roster):
        if item["route"] != "compiled":
            continue
        task, context, sources, _ = run.public(rows[i]["prompt"])
        for k in range(3):
            records = {}
            for m in ("QAMC", "SELECTIVITY"):
                j = i, m, k
                key = run.job_id(j)
                reader = readers[assigned[key]]
                scores, (slot, wire, raw), delivery = reader.trial(j, rows, roster)
                after = run.entry_render.complete(context, sources, wire, raw)
                check((after if m == "QAMC" else raw) == delivery, "Writer trace mismatch")
                records[m] = dict(job=j, key=key, scores=scores, draft=raw, delivery=after,
                                  request=actor_request(run, slot, wire))
            selected, full = records["QAMC"], records["SELECTIVITY"]
            # Test input equality separately from the choice of rendering permissions.
            check(deletion_check(selected["request"], full["request"], rows[i]) == "v",
                  "Different writer or template")
            yield selected, full


def missing(run, review, root, rows, roster, layers, assigned):
    work = {}
    counts = Counter()
    for s, f in pairs(run, review, rows, roster, layers, assigned):
        counts["pairs"] += 1
        counts["selected_edits"] += int(s["draft"] != s["delivery"])
        if f["draft"] != f["delivery"]:
            check(f["key"] not in work, "Duplicate assignment")
            work[f["key"]] = (f["job"], f["delivery"], f["draft"], f["scores"])
    check(counts == dict(pairs=468, selected_edits=40), "Unexpected direct exposure")
    print("Validated", dict(counts), "full edits", len(work), flush=True)
    return work, root / CONTROL


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[2] not in ("--live", "--check"):
        raise SystemExit("control.py ROOT --check | --live")
    run_drafts(Path(sys.argv[1]).resolve(), sys.argv[2] == "--live", control=missing)
