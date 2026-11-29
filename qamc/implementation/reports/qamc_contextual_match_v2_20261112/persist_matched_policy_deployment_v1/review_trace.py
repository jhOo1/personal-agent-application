"""Verify the reviewer decisions against their original request and both Actor inputs."""
from pathlib import Path
import argparse
import hashlib
import json

HERE = Path(__file__).resolve().parent


def read(p):
    return json.loads(p.read_bytes())


def digest(wire):
    canonical = json.dumps(wire, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(canonical).hexdigest()


def audit(repo):
    folder = repo / "runs" / HERE.parent.name / HERE.name
    frozen = read(folder / "private/FREEZE.json")
    settled = read(folder / "private/SETTLED.json")
    ids = {s for pair in frozen["pairs"] for s in pair}
    rows = [r for r in settled["rows"] if r["draw"] == 1]
    mapping = {(r["source"],r["arm"]):r["wire"] for r in rows}
    query_to_id = {}
    for p in (folder/"D1Actor/visible").glob("*/request.json"):
        content = read(p)
        hash_value = digest(content)
        assert hash_value == read(p.parent/"record.json")["request_sha256"]
        src, = {source for (source,_), w in mapping.items() if w == hash_value}
        q = content["messages"][-1]["content"]
        assert query_to_id.setdefault(q,src) == src
    details = []
    for p in (folder/"Select/visible").glob("*/record.json"):
        receipt = read(p)
        wire = read(p.parent/"request.json")
        assert receipt["request_sha256"] == digest(wire)
        inputs = json.loads(wire["messages"][-1]["content"])
        src = query_to_id[inputs["query"]]
        entry = {"source":src, "count":len(inputs["selected"]), "status":receipt["status"]}
        if receipt["status"] == "OK":
            # Mapping to the actual writer is audited even when the compiler leaves a source in place.
            raw = read(p.parent/"response.json")["answer"]
            try:
                raw = json.loads(raw.removeprefix("```json").removesuffix("```").strip())
            except ValueError:
                raw = None
            if isinstance(raw,dict):
                entry["direct_id"] = raw.get("direct")
                conflict = raw.get("conflict")
                entry["conflict_id"] = conflict.get("memory") if isinstance(conflict,dict) else None
                if entry["conflict_id"]:
                    source = inputs["selected"][entry["conflict_id"]-1]
                    entry["quotes_verified"] = (conflict["history_quote"] in source["text"] and conflict["query_quote"] in inputs["query"])
        details.append(entry)
    status = {u.split("/")[-1][:8]:s for u,s in settled["reviews"].items()}
    for s in sorted(ids):
        if s not in {d["source"] for d in details}:
            assert status[s] == "EMPTY_NOOP"
            details.append({"source":s,"count":0,"status":"EMPTY_NOOP"})
    for row in details:
        src = row["source"]
        row["compiled_status"] = status[src]
        row["direct_changed"] = mapping[src,"direct"] != mapping[src,"breadth"] if mapping[src,"direct"] else None
        row["anchored_changed"] = mapping[src,"anchored"] != mapping[src,"breadth"] if mapping[src,"anchored"] else None
        row["same_reviewed_input"] = mapping[src,"direct"] == mapping[src,"anchored"] if all(mapping[src,a] for a in ("direct","anchored")) else None
    return sorted(details,key=lambda d:d["source"])


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("research_repo",type=Path)
    print(json.dumps(audit(parser.parse_args().research_repo),indent=2))
