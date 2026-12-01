"""Replay a closed-form action symbol normalization on the original settled receipts."""
from collections import Counter
import re

from compile_contract import compile_result, final_strings
from evaluate import exact_calls
from execute_guards import execute_branches
from freeze_panel import OUT, once
from qamc.common import parse_object
from trial import read


def canonical_action(value, schema):
    if isinstance(value, str) and re.fullmatch(r"Get [A-Z][A-Za-z]+", value):
        candidate = value.replace(" ", "", 1)
        if candidate in schema:
            return candidate
    return value


def normalize(compile_reply, schema):
    """Normalize only named action fields and the action-only completed list."""
    if isinstance(compile_reply, list):
        return [normalize(item, schema) for item in compile_reply]
    if not isinstance(compile_reply, dict):
        return compile_reply
    result = {}
    for key, value in compile_reply.items():
        if key == "action":
            result[key] = canonical_action(value, schema)
        elif key == "completed" and isinstance(value, list):
            result[key] = [canonical_action(item, schema) for item in value]
        else:
            result[key] = normalize(value, schema)
    return result


def replay(source_row, schema, compilers):
    if any(record["status"] != "OK" for record in compilers):
        return {"status": "MISSING_COMPILER"}
    try:
        seed, memory = [parse_object(response["answer"]) for response in compilers]
        if set(seed) != {"seed", "completed"} or set(memory) != {"rules", "unresolved_sources"}:
            raise ValueError("Compiler input roles changed")
        original = {**seed, **memory}
        cleaned = normalize(original, schema)
        explicit, standing, completed = compile_result(cleaned, source_row, schema)
    except (ValueError, TypeError, KeyError, AttributeError):
        return {"status": "INVALID_RULE_OR_TASK_CONTRACT"}
    try:
        calls, branches = execute_branches(explicit, standing, completed=completed)
        output = final_strings(calls)
        if any(branch["status"] == "UNSTABLE" for branch in branches):
            return {"status": "UNSTABLE"}
    except ValueError:
        return {"status": "UNSUPPORTED_STRUCTURE"}
    return {"status": "OK", "changed_ir": cleaned != original, "calls": output}


def main():
    original = read(OUT / "SETTLED.json")
    source = read(OUT / "SOURCE.json")
    refs = {row["key"]: row for row in read(OUT / "REFERENCES.json")}
    front = {(root, arm): return_value
             for root, arm, return_value in read(OUT / "Front" / "RESULTS.json")}
    strict = {row["key"]: row["methods"]["RULE-SOLVE"] for row in original}
    result = {}
    counts = Counter()
    for row in source["rows"]:
        key = row["key"]
        revived = replay(row, source["schema"], [front[key, arm] for arm in ("seed", "rules")])
        baseline = strict[key]
        counts["assigned"] += 1
        counts["strict_available"] += baseline["status"] == "OK"
        counts["normalized_available"] += revived["status"] == "OK"
        if baseline["status"] == "OK" and revived != {
            "status": "OK", "changed_ir": False, "calls": baseline["calls"]
        }:
            raise ValueError("Normalization changed a strict success")
        if revived["status"] == "OK":
            revived["exact"] = exact_calls(revived["calls"]) == exact_calls(refs[key]["reference_calls"])
            counts["normalized_exact"] += revived["exact"]
            if baseline["status"] != "OK":
                counts["newly_available"] += 1
                counts["newly_exact"] += revived["exact"]
            else:
                counts["strict_exact"] += revived["exact"]
        result[key] = {"original_status": baseline["status"], "normalized": revived}
    once(OUT / "SYMBOL_REPLAY.json", {"counts": dict(counts), "cases": result})


if __name__ == "__main__":
    main()
