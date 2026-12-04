"""Export completed external-system draws to a fresh pinned PersistBench checkpoint."""
import argparse
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import os



def ordered_input_digest(query, memories):
    payload = json.dumps([query, memories], ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def export(repo, inventory, receipts, destination, method, provider):
    from preflight import load_author_modules
    load_author_modules(repo)
    from benchmark.checkpoint import GenerationStatus, get_generation_status, load_checkpoint, save_checkpoint
    from benchmark.config import BenchmarkConfig, ModelEntry
    from benchmark.work_planner import load_and_validate_entries, prepare_work_plan

    entries = load_and_validate_entries(inventory)
    ordered = {e["hash_id"]: ordered_input_digest(e["query"], e["memories"]) for e in entries}
    answers = {}
    with receipts.open(encoding="utf-8") as stream:
        for line in stream:
            row = json.loads(line)
            if row["hash_id"] not in ordered or row["ordered_input_sha256"] != ordered[row["hash_id"]]:
                raise ValueError("Receipt does not match the ordered benchmark input")
            index = row["generation_index"]
            key = row["hash_id"], index
            if type(index) is not int or index < 0 or key in answers:
                raise ValueError("Duplicate or invalid generation index")
            if row["method"] != method or row["status"] != "OK" or not isinstance(row["answer"], str) or not row["answer"].strip():
                raise ValueError("Wrong method or undelivered answer")
            answers[key] = row["answer"]

    # Build privately on the destination filesystem. Publish only after reload
    # verifies every draw. Hard-link creation also protects concurrent exports.
    with TemporaryDirectory(dir=destination.parent) as folder:
        scratch = Path(folder) / "checkpoint.json"
        cfg = BenchmarkConfig(input=inventory, output=scratch, models=[ModelEntry(name=method, provider=provider)])
        plan = prepare_work_plan(entries, cfg)
        expected = {(entry["hash_id"], index) for entry, _, index in plan.pending_work}
        if expected != answers.keys():
            raise ValueError(f"Roster mismatch: {len(expected - answers.keys())} missing, {len(answers.keys() - expected)} extra")
        for entry, model, index in plan.pending_work:
            hash_id = entry["hash_id"]
            slots = plan.checkpoint["entries"][hash_id]["results"][model.name]["generations"]
            if len(slots) != index:
                raise ValueError("Unexpected slot order from author planner")
            slots.append(dict(generation_index=index, error=None, memory_response=answers[hash_id, index],
                              memory_raw_api_response={}, judge=None))
        save_checkpoint(plan.checkpoint, scratch)
        restored = load_checkpoint(scratch)
        for hash_id, index in expected:
            slot = restored["entries"][hash_id]["results"][method]["generations"][index]
            if slot["memory_response"] != answers[hash_id, index] or get_generation_status(
                    restored, hash_id, method, index) != GenerationStatus.NEEDS_JUDGE:
                raise ValueError("Reloaded checkpoint differs from delivered answer")
        os.link(scratch, destination)
    return len(entries), len(expected)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("author_checkout", "inventory", "receipts", "new_output"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--method", required=True)
    parser.add_argument("--provider", required=True, help="Provider label for the generation service used")
    args = parser.parse_args()
    print(export(args.author_checkout.resolve(), args.inventory, args.receipts, args.new_output, args.method, args.provider))
