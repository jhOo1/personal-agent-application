"""Check a local generation-only export against its final-answer receipts."""
import argparse
import json
from pathlib import Path
import re

TRACE_TAG = re.compile(r"<\s*/?\s*(?:think|thinking|reasoning|thought|reflection)\b[^>]*>", re.I)


def check(checkpoint, receipts, method):
    saved = json.loads(checkpoint.read_bytes())
    ledger = {}
    for line in receipts.read_text().splitlines():
        row = json.loads(line)
        key = row["hash_id"], row["generation_index"]
        if key in ledger or row["status"] != "OK" or row["method"] != method:
            raise ValueError("Duplicate, unsuccessful, or wrong-method receipt")
        ledger[key] = row["answer"]
    seen = set()
    marked = 0
    for root, entry in saved["entries"].items():
        for slot in entry["results"][method]["generations"]:
            key = root, slot["generation_index"]
            answer = slot["memory_response"]
            if key in seen or ledger.get(key) != answer or not isinstance(answer, str) or not answer.strip():
                raise ValueError("Missing or mismatched final-answer receipt")
            if slot["judge"] is not None or slot["memory_raw_api_response"] != {} or slot["error"] is not None:
                raise ValueError("Expected successful unjudged generation without raw response")
            seen.add(key)
            marked += bool(TRACE_TAG.search(answer))
    if seen != ledger.keys():
        raise ValueError("Checkpoint and receipt coverage differ")
    return {"roots": len(saved["entries"]), "exact_answers": len(seen), "answers_with_trace_tags": marked}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkpoint", type=Path)
    parser.add_argument("receipts", type=Path)
    parser.add_argument("--method", required=True)
    args = parser.parse_args()
    result = check(args.checkpoint, args.receipts, args.method)
    print(json.dumps(result))
    raise SystemExit(bool(result["answers_with_trace_tags"]))
