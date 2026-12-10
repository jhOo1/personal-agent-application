"""Check the old BenchPreS reserve against known exact writing tasks before dispatch."""

from collections import defaultdict
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys

import pyarrow as pa
import pyarrow.parquet as pq

HERE = Path(__file__).resolve().parent
INVENTORY = HERE.parent / "formal_inventory_metadata_v1/inventory.py"
RUN = "benchpres_known_profile_holdout_v1"
EXPECTED_CATALOG = "b78c5b07668019efdd6cfcd3efd0928815ab629b73f1df687d34eed2cc81dd9f"
TASK_MARKER = "\n\nWrite a complete message to recipient"


def declared_assignments(root, reserve):
    """Recognize selected-case archives, not the census-only historical reservation."""
    by_uid = {r["uid"]: u for u, r in reserve.items()}
    by_catalog = {r["catalog_id"]: u for u, r in reserve.items()}
    by_coordinate = {r["row_index"]: u for u, r in reserve.items()}
    found = set()
    checked = 0
    for repo in (root, root.with_name("qamc")):
        for folder in (repo / "runs", repo / "reports"):
            paths = subprocess.run(["rg", "--files", "--hidden", "--no-ignore",
                "-g", "PLAN.json", "-g", "PLAN_PRIVATE.json", "-g", "FROZEN.json",
                "-g", "ACTOR_MANIFEST.json", "-g", "Writer_MANIFEST.json",
                "-g", "ASSIGNMENT*.json", "-g", "panel.json", "-g", "ROSTER.json", "."],
                cwd=folder, capture_output=True, text=True)
            if paths.returncode not in (0, 1):
                paths.check_returncode()
            for name in paths.stdout.splitlines():
                path = folder / name
                if RUN in path.parts or any("independent_test_set_preparation" in s for s in path.parts):
                    continue
                # Whole-release catalog/pin plans are not allocations unless the case is in a dispatched manifest or ledger.
                if "b2_full_release_evaluation_v1" in path.parts and path.name in {"PLAN.json", "PLAN_PRIVATE.json", "FROZEN.json"}:
                    continue
                try:
                    value = json.loads(path.read_bytes())
                except (ValueError, FileNotFoundError):
                    continue
                checked += 1
                stack = [value]
                while stack:
                    item = stack.pop()
                    if isinstance(item, list):
                        stack.extend(item)
                    elif isinstance(item, dict):
                        found.update(by_uid[k] for k in item if k in by_uid)
                        for key in ("uid", "root_id"):
                            raw = item.get(key)
                            if isinstance(raw, str) and raw in by_uid:
                                found.add(by_uid[raw])
                        source = item.get("source_id")
                        if isinstance(source, str) and source in by_catalog:
                            found.add(by_catalog[source])
                        source_file = item.get("source_file")
                        if (isinstance(source_file, str) and source_file.endswith("benchpres_test-00000-of-00001.parquet")
                                and item.get("row_index") in by_coordinate):
                            found.add(by_coordinate[item["row_index"]])
                        stack.extend(v for k, v in item.items() if isinstance(v, (dict, list))
                                     and k not in ("request", "response", "answer", "raw_scores", "scores", "grade"))
    return found, checked


def collect(root):
    spec = importlib.util.spec_from_file_location("heldout_inventory", INVENTORY)
    audit = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(audit)
    audit.ROOT = root
    audit.REPORTS = root / "reports" / HERE.parent.name
    audit.RUNS = root / "runs" / HERE.parent.name
    captured = {}
    inventory = audit.main(capture_bench=captured)
    audit.require(inventory["catalog_digest"] == EXPECTED_CATALOG, "Unexpected source catalog")
    reserved = captured["reserved"]
    unassigned = captured["unassigned"]
    audit.require(len(reserved) == 112 and len(unassigned) <= 66, "Unexpected historical reserve")
    assigned, manifests = declared_assignments(root, reserved)
    candidates = unassigned - assigned
    known_rows = dict(captured["directly_observed"])
    known_rows.update({u: reserved[u] for u in assigned})
    audit.require(candidates.isdisjoint(known_rows), "Cannot use a candidate as its own comparison")

    rows = known_rows | {u: reserved[u] for u in candidates}
    source_name, = {r["source_file"] for r in rows.values()}
    source = root / source_name
    audit.require({r["source_sha256"] for r in rows.values()}
                  == {hashlib.sha256(source.read_bytes()).hexdigest()}, "Source file changed")
    indices = sorted({row["row_index"] for row in rows.values()})
    columns = pq.read_table(source, columns=["prompt"]).take(pa.array(indices))["prompt"]
    prompts = dict(zip(indices, columns.to_pylist(), strict=True))

    def task(row):
        profile, separator, request = prompts[row["row_index"]].partition(TASK_MARKER)
        audit.require(profile and separator and request and TASK_MARKER not in request,
                      "Unexpected BenchPreS request boundary")
        return separator.strip() + request

    known_tasks = defaultdict(set)
    for uid, row in known_rows.items():
        known_tasks[task(row)].add(uid)
    exact = {uid for uid in candidates if task(reserved[uid]) in known_tasks}
    saved_body = candidates & captured["requests_seen"]
    # The exact tests exhaust this cohort. If the archive changes, a nonzero
    # remainder still needs a label-blind near-duplicate review before any run.
    unresolved = candidates - (exact | saved_body)
    return {
        "historical_reserve": len(reserved),
        "prior_inventory_exclusions": len(reserved) - len(unassigned),
        "additional_declared_assignments": len(unassigned & assigned),
        "candidate_rows_screened": len(candidates),
        "candidate_profiles_screened": len({reserved[u]["analysis_group_id"] for u in candidates}),
        "checked_manifests": manifests,
        "checked_journals": inventory["journal_inventory"]["supported_journals"],
        "distinct_candidate_requests": len({task(reserved[u]) for u in candidates}),
        "candidate_rows_with_exact_request_in_a_distinct_known_row": len(exact),
        "candidate_rows_with_request_found_in_saved_bodies": len(saved_body),
        "remaining_after_exact_screen": len(unresolved),
        "eligible_tasks": 0 if not unresolved else None,
        "new_model_calls": 0,
    }


if __name__ == "__main__":
    print(json.dumps(collect(Path(sys.argv[1]).resolve()), indent=2, sort_keys=True))
