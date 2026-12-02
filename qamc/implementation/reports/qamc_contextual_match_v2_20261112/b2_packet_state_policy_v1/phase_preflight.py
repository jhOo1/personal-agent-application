"""Verify the pinned runtime. Only an explicit manifest argument opens any panel data."""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
RUNTIME = {"serve.py", "generate.py", "runtime_core.py", "runtime_prompts.json"}
DEV = {"RPEval": (151, 35), "BenchPreS": (31, 8), "PersistBench": (34, 34)}
PHASE_GROUPS = {"RPEval": 9, "BenchPreS": 2, "PersistBench": 9}


def runtime_check(pin, directory):
    expected = pin["runtime_sha256"]
    if set(expected) != RUNTIME or pin["model"] != "qwen3.8-flash":
        raise ValueError("Unexpected runtime or model in the registration")
    for name, digest in expected.items():
        if hashlib.sha256((directory / name).read_bytes()).hexdigest() != digest:
            raise ValueError(f"Runtime differs from registration: {name}")


def roster_check(pin, panel):
    encoded = json.dumps(panel, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()
    if hashlib.sha256(encoded).hexdigest() != pin["roster_manifest_sha256"]:
        raise ValueError("Manifest differs from the registered canonical digest")
    groups = defaultdict(set)
    counts = Counter()
    assignments = panel["cards"]
    for uid, card in assignments.items():
        domain, partition, group = (card[k] for k in ("domain", "partition", "group"))
        if uid != card["uid"] or domain not in DEV or partition not in {"development", "phase_check"}:
            raise ValueError("Unrecognized roster assignment")
        if not isinstance(group, str) or not group.strip():
            raise ValueError("Missing source group")
        groups[domain, partition].add(group)
        counts[domain, partition] += 1
    result = {}
    for domain, (tasks, roots) in DEV.items():
        dev, phase = (domain, "development"), (domain, "phase_check")
        if groups[dev] & groups[phase]:
            raise ValueError(f"Development and phase share a source group in {domain}")
        if (counts[dev], len(groups[dev])) != (tasks, roots) or (
            counts[phase], len(groups[phase])) != (pin["assignments"][domain], PHASE_GROUPS[domain]):
            raise ValueError(f"Assignment counts differ in {domain}")
        result[domain] = {"phase_tasks": counts[phase], "phase_groups": len(groups[phase])}
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, help="Private frozen manifest, only after phase access is authorized")
    args = parser.parse_args()
    registration = json.loads((HERE / "PHASE_CHECK_PIN.json").read_text())
    runtime_check(registration, HERE)
    output = {"pinned_runtime_files": len(RUNTIME), "model": registration["model"], "roster_checked": False}
    if args.manifest is not None:
        output["phase"] = roster_check(registration, json.loads(args.manifest.read_text()))
        output["roster_checked"] = True
    print(json.dumps(output, sort_keys=True))
