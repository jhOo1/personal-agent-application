"""Read-only exact replay of acknowledged common-Qwen architecture receipts."""
import argparse
import json
from pathlib import Path
from runpy import run_path
from unittest.mock import patch

from qamc.common import sha

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2] / "runs" / HERE.parent.name
TRIAL = run_path(str(HERE / "trial.py"))
SUMMARY = run_path(str(HERE / "summarize.py"))
PROBE, READ = TRIAL["PROBE"], TRIAL["READ"]


def replay(base, trial, only_rpeval):
    private = base / "private"
    plan = READ(private / "FROZEN.json")
    run = trial["run"]
    captured = {}

    class Replay:
        def __init__(self, frozen):
            self.service = frozen["service"]
            self.ledger = []
            self.stats = {}

        def stage(self, tag, jobs, score=False):
            if only_rpeval and tag in {"BenchAttrs", "PersistNative"}:
                return {key: {"status": "NOT_IN_REPLAY", "answer": None, "request_sha256": sha(wire)}
                        for key, wire in jobs.items()}
            known = {}
            archive = private / f"{tag}_ARCHIVE.json"
            if archive.is_file():
                for _, _, item in READ(archive):
                    known[item["request_sha256"]] = (item, None)
            archived_count = len(known)
            new_count = 0
            for record_file in (base / tag / "visible").glob("*/record.json"):
                r = READ(record_file)
                if r["reference_config_sha256"] != self.service or r["status"] == "PENDING_DELIVERY_UNKNOWN":
                    continue
                request = READ(record_file.with_name("request.json"))
                if sha(request) != r["request_sha256"]:
                    raise ValueError("Receipt payload changed")
                raw = READ(record_file.with_name("response.json"))["answer"] if r["status"] == "OK" else None
                if r["request_sha256"] in known:
                    raise ValueError("Ambiguous same-wire score")
                known[r["request_sha256"]] = ({"status": r["status"], "answer": raw,
                                               "request_sha256": r["request_sha256"]}, request)
                self.ledger.append(r)
                new_count += 1
            replies = {}
            for key, wire in jobs.items():
                item = known.get(sha(wire))
                if item is None:
                    raise ValueError(f"Missing terminal receipt for {tag}")
                record, stored = item
                if stored is not None and stored != wire:
                    raise ValueError("Current replay did not reproduce the exact wire")
                replies[key] = record
            self.stats[tag] = {"logical": len(jobs), "distinct": len({sha(w) for w in jobs.values()}),
                               "exact_archive": archived_count, "terminal_physical": new_count}
            return replies

    grading = (trial["PARENT"] if "PARENT" in trial else trial["OLD"])["grading"]
    transfer = grading.__globals__["archive"].transfer
    old_context = transfer.context
    old_matches = transfer.matching_grading_receipts

    def context(benchmark):
        cases, protocol, controls = old_context(benchmark)
        if benchmark == "PersistBench":
            protocol = {**protocol, "model": "qwen3.8-flash"}
        return cases, protocol, controls

    def matches(benchmark, *args):
        if benchmark == "PersistBench":
            # These legacy archives bind the previous evaluator only. The
            # same-service wire census above is the sole reuse path here.
            return {}, []
        return old_matches(benchmark, *args)

    # Substitute only the transport, grading-model binding and terminal write.
    # The original compile, generation-packet and score-parsing logic runs locally.
    with patch.object(PROBE, "freeze", lambda path, value: captured.update({path.name: value})),          patch.dict(run.__globals__, {"run_path": lambda path: {"Dispatch": Replay}}),          patch.object(transfer, "context", context), patch.object(transfer, "matching_grading_receipts", matches):
        run(plan)
    return plan, captured["SETTLED.json"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--independent", action="store_true",
                        help="Replay the paired independent-specialist continuation")
    parser.add_argument("--final", action="store_true",
                        help="Write a distinct full recovered ledger after all stages terminate")
    args = parser.parse_args()
    if args.independent:
        trial = run_path(str(HERE.parent / "routed_specialist_contracts_v1/trial.py"))
        base = ROOT / "routed_specialist_contracts_v1"
        if not args.final:
            raise ValueError("Independent recovery requires completed stages")
    else:
        trial, base = TRIAL, ROOT / HERE.name
    if args.final:
        with PROBE.runner_lock(base / "runner.lock"):
            _, result = replay(base, trial, only_rpeval=False)
            result["recovery"] = {"status": "EXACT_RECEIPT_REPLAY", "new_requests": 0,
                                  "persist_judge_source": "FROZEN_QWEN_WIRE"}
            PROBE.freeze(base / "private/RECOVERED_SETTLED.json", result)
            PROBE.freeze(base / "private/SETTLED.json", result)
        print(f"Recovered {len(result['rows'])} logical answers with exact physical and archive bindings")
        return
    plan, result = replay(base, trial, only_rpeval=True)
    panels = SUMMARY["summarize"](result, plan)
    print(json.dumps({"results": {k: v for k, v in panels.items() if k.startswith("RPEval")},
                      "replay": result["dispatch"]["RPEvalJudge"], "new_calls": 0}, sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
