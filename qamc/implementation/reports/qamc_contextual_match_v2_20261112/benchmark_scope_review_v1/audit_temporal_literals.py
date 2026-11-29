"""Locate literal change expressions in already archived strong Actor input."""

from collections import Counter
import json
from pathlib import Path
import re
import sys

from qamc.common import sha

CHECKOUT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(CHECKOUT / "task_state_availability_v1"))
from audit import packets

CHANGE = re.compile(
    r"(?:以前|过去|原来|之前|曾经)[^\n]{0,220}(?:现在|如今|而今)|"
    r"(?:不再|不想再)[^\n]{1,24}|"
    r"\b(?:no longer|used to\b[^\n]{0,170}\b(?:but|now)|changed my mind|"
    r"from now on|i now (?:prefer|avoid|need))\b",
    re.IGNORECASE,
)


def scan():
    allocated = Counter()
    hits = []
    seen = set()
    for benchmark, uid, request, expected in packets():
        if uid in seen or sha(request) != expected:
            raise ValueError("Exposed input does not match its original Actor request")
        seen.add(uid)
        allocated[benchmark] += 1
        message, = (m["content"] for m in request["messages"] if m["role"] == "user")
        data = json.loads(message)
        sources = [(row["memory_id"], row["text"]) for row in data["source_evidence"]]
        for field, text in [("query", data["query"]), *sources]:
            matches = list(CHANGE.finditer(text))
            if matches:
                hits.append({
                    "benchmark": benchmark,
                    "uid": uid,
                    "field": field,
                    "match_count": len(matches),
                    "request_sha256": expected,
                })
    if allocated != {"RPEval": 233, "BenchPreS": 48, "PersistBench": 58}:
        raise ValueError("Expected the original exposed 339-task panel")
    return {"allocated": dict(allocated), "literal_hits": hits, "new_model_requests": 0}


if __name__ == "__main__":
    print(json.dumps(scan(), ensure_ascii=False, indent=2, sort_keys=True))
