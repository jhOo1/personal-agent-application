"""Measure a deployment scheduling change on exactly bound, archived generation calls."""
from collections import Counter, defaultdict
import json
from pathlib import Path
import sys

import deferred
from generate import generate as baseline

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
RUNS = REPO / "runs" / HERE.parent.name
sys.path.insert(0, str(REPO / "src"))
from qamc.common import sha


def read(path):
    return json.loads(path.read_bytes())


def rows():
    cache = read(RUNS / "b2_full_release_evaluation_v1/private/candidate_cache.json")
    parent_pin = read(HERE.parent / "b2_full_release_evaluation_v1/REGISTRATION.json")
    if len(cache) != 216 or sha(cache) != parent_pin["development_cache"]:
        raise ValueError("Expected the bound development cache")
    for item in cache.values():
        for stages in item["draws"].values():
            yield "development", item["domain"], item["input"], {
                name: REPO / source for name, source in stages.items() if not name.startswith("grade/")
            }, None, False
    folder = RUNS / "b2_typical_unrun_v1/private"
    panel = read(folder / "panel.json")
    pin = read(HERE.parent / "b2_typical_unrun_v1/REGISTRATION.json")
    if sha(panel) != pin["panel_sha256"]:
        raise ValueError("Panel digest changed")
    for uid in panel["uids"]:
        first = read(folder / "deliveries" / (sha(["CONSENSUS_EMPTY_NATIVE", uid, 1]) + ".json"))
        domain = first["domain"]
        count = 3 if domain == "BenchPreS" else sum(
            (folder / "deliveries" / (sha(["CONSENSUS_EMPTY_NATIVE", uid, i]) + ".json")).exists()
            for i in (1, 2, 3))
        for draw in range(1, count + 1):
            item = read(folder / "deliveries" / (sha(["CONSENSUS_EMPTY_NATIVE", uid, draw]) + ".json"))
            if (item["uid"], item["draw"], item["registration"]) != (uid, draw, sha(pin)):
                raise ValueError("Typical draw identity mismatch")
            yield "typical", domain, item["public_input"], {
                stage: REPO / binding["receipt"] for stage, binding in item["stages"].items()
            }, item, domain == "BenchPreS"


def run():
    service = read(HERE.parent / "b2_full_release_evaluation_v1/REGISTRATION.json")["service"]
    totals = defaultdict(Counter)
    for panel, domain, input_digest, paths, delivery, use_t1 in rows():
        wires = {stage: read(path.with_name("request.json")) for stage, path in paths.items()}
        receipts = {stage: read(path) for stage, path in paths.items()}
        if any(r["reference_config_sha256"] != service for r in receipts.values()):
            raise ValueError("Historical service differs from the pinned service")
        route = json.loads(wires["ExtensionRoute"]["messages"][1]["content"])
        task, sources = route["task"], route["history"]
        if sha([task, sources]) != input_digest:
            raise ValueError("Original public input mismatch")

        def simulate(fn):
            used = set()

            def lookup(stage, wire):
                if use_t1 and stage == "Writer":
                    wire = {**wire, "temperature": 1.0}
                receipt = receipts[stage]
                if stage in used or wires[stage] != wire or receipt["request_sha256"] != sha(wire):
                    raise ValueError(f"Repeated stage or different wire at {stage}")
                used.add(stage)
                answer = read(paths[stage].with_name("response.json"))["answer"] if receipt["status"] == "OK" else None
                return {"status": receipt["status"], "answer": answer}

            return fn(task, sources, lookup), used

        eager, original = simulate(baseline)
        late, actual = simulate(deferred.generate)
        if original != set(paths):
            raise ValueError("Unaccounted original request")
        if delivery and any(eager[k] != delivery[k] for k in eager):
            raise ValueError("Frozen entry point differs from original delivery")
        removed = original - actual
        if (removed not in (set(), {"ExtensionPlan"}) or not actual <= original
                or any(eager[k] != late[k] for k in ("answer", "action", "status", "lanes"))
                or {k:v for k,v in eager["statuses"].items() if k not in removed} != late["statuses"]
                or (removed and late["action"] not in ("MISSING", "EMPTY_NATIVE"))):
            raise ValueError("Changed path, retained status, writer input or final answer")
        row = totals[panel,domain]
        row["deployments"] += 1
        row["ok_deliveries"] += int(late["status"] == "OK")
        row["retained_missing"] += int(late["status"] != "OK")
        row["writer_wires_matched"] += int("Writer" in actual)
        row["baseline_calls"] += len(original)
        row["candidate_calls"] += len(actual)
        for stage, receipt in receipts.items():
            tokens = (receipt.get("usage") or {}).get("total_tokens")
            if tokens is None:
                row["baseline_usage_unknown"] += 1
            else:
                row["baseline_known_tokens"] += tokens
            if stage in removed:
                row["skipped_" + late["action"]] += 1
                if tokens is None:
                    row["saved_usage_unknown"] += 1
                else:
                    row["saved_known_tokens"] += tokens
    expected = {"development": 264, "typical": 70}
    if any(sum(row["deployments"] for (part, _), row in totals.items() if part == key) != n
           for key, n in expected.items()):
        raise ValueError("Incomplete candidate draw coverage")
    return {"/".join(key):dict(row) for key,row in sorted(totals.items())}


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, sort_keys=True))
