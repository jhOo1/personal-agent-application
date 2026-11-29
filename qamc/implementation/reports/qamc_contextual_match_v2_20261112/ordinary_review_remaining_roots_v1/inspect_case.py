"""Inspect private paired answers and the reviewer input for one assigned changed source."""
import argparse
import hashlib
import json
from pathlib import Path


def read(path):
    return json.loads(path.read_bytes())


def digest(value):
    wire = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(wire).hexdigest()


def case(repo, source):
    here = Path(__file__).resolve().parent
    run = repo / "runs" / here.parent.name / here.name
    d = read(run / "private/SETTLED.json")
    entry, = (r for r in d["roster"] if r["source"] == source)
    rows = [r.copy() for r in d["rows"] if r["source"] == source]
    if entry["state"] != "changed":
        raise ValueError("No paired fresh answers were commissioned on this source")
    query = None
    for row in rows:
        path, = (p for p in (run / f"D{row['draw']}Actor/visible").glob("*/record.json")
                 if read(p)["request_sha256"] == row["wire"])
        request = read(path.parent / "request.json")
        assert digest(request) == row["wire"] and read(path)["status"] == row["actor"]
        task = request["messages"][-1]["content"]
        assert query in (None, task)
        query = task
        row["answer"] = read(path.parent / "response.json")["answer"] if row["actor"] == "OK" else None
    matches = []
    for p in (run / "Review/visible").glob("*/request.json"):
        req = read(p)
        assert digest(req) == read(p.parent / "record.json")["request_sha256"]
        payload = json.loads(req["messages"][-1]["content"])
        if payload["query"] == query:
            matches.append(payload)
    review, = matches
    dropped, = (m["text"] for m in review["selected"] if m["id"] == entry["drop"])
    return dict(query=query, original=review["selected"], dropped=dropped, draws=rows)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("private_repository", type=Path)
    p.add_argument("source_prefix")
    a = p.parse_args()
    print(json.dumps(case(a.private_repository, a.source_prefix), indent=2, ensure_ascii=False))
