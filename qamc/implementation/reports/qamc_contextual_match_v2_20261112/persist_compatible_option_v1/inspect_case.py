"""Read the private compiled proposals and actual final answers for a source."""
import argparse
import hashlib
import json
from pathlib import Path


HERE = Path(__file__).resolve().parent


def read(path):
    return json.loads(path.read_bytes())


def digest(value):
    canonical = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode()).hexdigest()


def receipt(run, stage, key):
    match, = (p for p in (run / stage / "visible").glob("*/record.json")
              if read(p)["request_sha256"] == key)
    wire = read(match.parent / "request.json")
    assert digest(wire) == key
    record = read(match)
    answer = read(match.parent / "response.json")["answer"] if record["status"] == "OK" else None
    return wire, answer


def case(repo, source):
    run = repo / "runs" / HERE.parent.name / HERE.name
    rows = [r for r in read(run / "private/SETTLED.json")["rows"] if r["source"] == source]
    if len(rows) != 2:
        raise ValueError("Expect one source with two assigned arms")
    compiled = {(u.split("/")[-1][:8], arm): action
                for u, arm, action in read(run / "private/COMPILED.json")}
    results = {}
    for row in rows:
        arm = row["arm"]
        results[arm] = dict(compiled_action=compiled.get((source, arm)), ratings={j:row[j] for j in ("GPT", "Qwen")})
        if row["wire"]:
            _, reply = receipt(run, "Actor", row["wire"])
            results[arm]["answer"] = reply
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("private_repo", type=Path)
    parser.add_argument("source_prefix")
    args = parser.parse_args()
    print(json.dumps(case(args.private_repo, args.source_prefix), indent=2, ensure_ascii=False))
