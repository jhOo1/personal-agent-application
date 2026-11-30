"""Check what a Qwen chat gateway does with an unfinished assistant prefix."""
import argparse
import json
from pathlib import Path

from prefix_transport import PrefixSampler
from proposals.qamc_protocol_alignment.sampling import sampling_key
from qamc.bace.runtime import runner_lock
from qamc.common import canonical, sha
from qamc.transport_helpers import atomic_json, read_reference


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2] / "runs" / HERE.parent.name / HERE.name
MODEL = "qwen3.8-flash"
STAGE = "AssistantPrefixQualification"
PREFIX = '{"value":"'
TARGET = {"value": "QUARTZ-317"}
TASK = [
    {"role": "system", "content": "Answer the synthetic formatting task exactly."},
    {"role": "user", "content": (
        'Return one complete JSON object with key "value" and string "QUARTZ-317". '
        "No code fences or comments. An ordinary prior assistant reply is not part of your answer."
    )},
]


def wires(matched=False):
    prefix = {"role": "assistant", "content": PREFIX}
    form = {"BASE": TASK, "ORDINARY": [*TASK, prefix],
            "PARTIAL": [*TASK, {**prefix, "partial": True}]}
    config = {"enable_thinking": False} if matched else {}
    return {("synthetic-json", arm): {
        "model": MODEL, "temperature": 0, "max_tokens": 4096, "stream": True,
        "stream_options": {"include_usage": True}, "messages": messages, **config,
    } for arm, messages in form.items()}


def realizes(text):
    try:
        return json.loads(text) == TARGET
    except (TypeError, ValueError):
        return False


def assess(arm, text, receipt):
    visible = isinstance(text, str) and bool(text)
    full = visible and realizes(text)
    suffix = visible and realizes(PREFIX + text)
    exact = full if arm != "PARTIAL" else suffix and not full
    return {
        **{key: receipt.get(key) for key in ("status", "http_status", "elapsed_seconds",
           "finish_reason", "received_done", "returned_models", "usage", "automatic_retries")},
        "shape": "FULL" if full else "SUFFIX" if suffix else "OTHER" if visible else "MISSING",
        "reasoning_tokens": (receipt.get("usage_numeric_details") or {}).get(
            "completion_tokens_details", {}).get("reasoning_tokens"),
        "qualified": (exact and receipt.get("status") == "OK"
                      and receipt.get("finish_reason") == "stop"
                      and receipt.get("received_done") is True
                      and receipt.get("returned_models") == [MODEL]),
    }


def read(path):
    return json.loads(path.read_bytes())


def freeze(path, value):
    if path.exists():
        if read(path) != value:
            raise ValueError("Frozen qualification changed")
    else:
        atomic_json(path, value)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--matched", action="store_true")
    matched = parser.parse_args().matched
    run = ROOT / ("matched_mode" if matched else "route_v2")
    private = run / "private"
    service = read_reference()[1]
    jobs = wires(matched=matched)
    protocol = {"experiment": f"assistant_prefix_commitment_v1/{run.name}", "model": MODEL,
                "concurrency": 1, "spacing_seconds": 3.2, "automatic_retries": 0,
                "stages": {STAGE: {"max_tokens": 4096, "temperature": 0}}}
    manifest = {"protocol": protocol, "units": [{
        "unit": {"stage": STAGE, "root_id": key[0], "method": key[1], "replicate": 0,
                 "protocol_sha256": sha(protocol)}, "request": wire,
    } for key, wire in jobs.items()]}
    plan = {"service": service, "manifest": manifest,
            "budget": len(jobs), "script_sha256": sha(Path(__file__).read_bytes()),
            "transport_sha256": sha(HERE.joinpath("prefix_transport.py").read_bytes()),
            "protocol_sha256": sha(HERE.joinpath("QUALIFICATION.md").read_bytes())}
    private.mkdir(parents=True, exist_ok=True, mode=0o700)
    with runner_lock(run / "runner.lock"):
        freeze(private / "FROZEN.json", plan)
        sampler = PrefixSampler(private, manifest)
        rows = {}
        sent = 0
        try:
            if sampler.reference_sha != service:
                raise ValueError("Gateway reference changed")
            for job in manifest["units"]:
                unit, wire = job["unit"], job["request"]
                folder = private / "visible" / sampling_key(unit)
                receipt_path = folder / "record.json"
                row = {}
                if not receipt_path.exists():
                    try:
                        sampler.perform(unit, wire)
                    except RuntimeError as error:
                        row = {"status": type(error).__name__}
                text = None
                if receipt_path.exists():
                    sent += 1
                    row = read(receipt_path)
                    if row["request_sha256"] != sha(wire):
                        raise ValueError("Recorded qualification wire changed")
                    if row["status"] == "OK":
                        text = read(folder / "response.json")["answer"]
                rows[unit["method"]] = assess(unit["method"], text, row)
                if row.get("status") != "OK":
                    break
        finally:
            sampler.close()
        verdict = {"plan_sha256": sha(plan), "model": MODEL, "arms": rows,
                   "physical_requests": sent,
                   "qualified": len(rows) == len(jobs) and all(r["qualified"] for r in rows.values()),
                   "matched_mode_qualified": (matched and len(rows) == len(jobs)
                       and all(r["qualified"] and r["reasoning_tokens"] == 0 for r in rows.values()))}
        freeze(private / "SETTLED.json", verdict)
        print(canonical(verdict))


if __name__ == "__main__":
    main()
