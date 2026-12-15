"""Offline sensitivity to unescaped double quotes, leaving the primary screen untouched."""
from argparse import ArgumentParser
from collections import Counter
import json
from pathlib import Path
import re

import omission_run as run
from paired_jobs import local_client, ask
from confirmation_results import require
from support_results import load


def sensitivity(raw, body):
    try:
        return run.probe.check(raw, **body), "strict"
    except json.JSONDecodeError:
        pass
    except (TypeError, ValueError):
        return None, "span_or_schema"
    # Only accept the three requested fields in their original order.
    # Permit internal quotes but no extra keys, alternate schema or replacement text.
    pattern = r'\s*\{\s*"request"\s*:\s*"(.*?)"\s*,\s*"record"\s*:\s*"(.*?)"\s*,\s*"decision"\s*:\s*"(.*?)"\s*\}\s*'
    match = re.fullmatch(pattern, raw, flags=re.S)
    if not match or any(re.search(r'"\s*,\s*"[^"]+"\s*:', s) for s in match.groups()):
        return None, "unresolved_format"
    try:
        repaired = json.dumps(dict(zip(("request", "record", "decision"), match.groups())))
        return run.probe.check(repaired, **body), "quotes"
    except (ValueError, TypeError):
        return None, "unresolved_span"


def replay(args):
    data, jobs = run.prepare(args)
    public = load("omission")
    require(public["inputs"] == run.b.fill.sha(jobs) and public["version"] == run.LOCK, "Wrong parent")
    client = local_client(args.out)
    require(client.api is None, "Offline replay only")
    status = Counter()
    recovered = []
    for k, req in data.items():
        raw = ask(client, run.NAME+"/"+k, "Review", req)
        flag, label = sensitivity(raw, json.loads(req["messages"][1]["content"]))
        status[label] += 1
        require(public["rows"][k] is (flag if label == "strict" else None), "Changed original flag")
        if label == "quotes" and flag is True:
            recovered.append(k)
    return dict(recovered=sorted(recovered), counts=dict(status))


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for name in ("root", "out", "assets"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--save", type=Path)
    parser.add_argument("--check", type=Path)
    args = parser.parse_args()
    result = replay(args)
    if args.save:
        run.b.fill.save(args.save, result)
    if args.check:
        require(result == json.loads(args.check.read_bytes()), "Changed repair set")
    print(result["counts"])
