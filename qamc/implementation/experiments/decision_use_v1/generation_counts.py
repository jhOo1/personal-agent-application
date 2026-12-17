"""Offline DeepSeek generation audit. Count a shared operation once per use.
Requires the private per-task transaction records. Does not contact a provider.
"""
import argparse
from collections import Counter
import json
from pathlib import Path

import ds_full_run as full
import two_writer_report as tw


def inspect(private):
    args, panel, views, _ = full.roster(private)
    from paired_jobs import b, local_client
    f = b.fill
    f.ACTIVE = full.WRITER
    import rp_gate_run
    from unittest.mock import patch
    client = local_client(args.out)
    assert client.api is None
    history = full.Checked(client, full.WRITER)
    read = rp_gate_run.read
    usage = {}

    def capture(path):
        rec = read(path)
        if rec.get("answer") and rec.get("model") == full.WRITER:
            k = (rec["slot"], rec["original_wire"], f.sha(rec["answer"]))
            usage[k] = rec["usage"]
        return rec

    import rp_gate_inputs as gates
    keep = gates.masks(args, panel)
    export = {}
    for method in tw.METHODS:
        folder = args.out / (full.NAME + "-" + method + "-write")
        run = full.external(method, args, panel, views) if method != "QAMC" else None
        jobs = json.loads((folder/"manifest.json").read_bytes())["jobs"]
        assert set(jobs) == set(panel)
        counts = Counter()
        for key, (task, records, _) in panel.items():
            row = json.loads((folder / (key+".json")).read_bytes())
            assert row["model"] == full.WRITER and row["input"] == jobs[key]
            replay = full.Tagged(client, history, full.WRITER, key, method)
            usage.clear()
            with patch.object(rp_gate_run, "read", capture):
                answer = run(replay, key) if run else full.qamc(replay, key, task, records)["text"]
            assert answer == row["text"] and replay.trace == row["trace"]
            # An empty gate emits INTENTS=None and removes all sources. Only the
            # terminal writer then uses an LLM, even when replay builds both priors.
            for stage, slot, wire, response, _ in replay.trace:
                if method == 'MemGate' and not keep[key] and stage in ('RPR_MLE','RPR_IPE'):
                    continue
                fields = usage[slot, wire, response]
                counts["calls"] += 1
                if fields:
                    counts["input"] += fields["prompt_tokens"]
                    counts["output"] += fields["completion_tokens"]
                    counts["tokens"] += fields["total_tokens"]
                    counts["receipts"] += 1
        if method == 'MemGate':
            assert counts['calls'] >= len(panel) + 2 * sum(map(bool, keep.values()))
            assert counts['calls'] == counts['receipts']
        export[method] = dict(n=len(panel), **counts)
        print(method, export[method], flush=True)
    return export


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("private", type=Path)
    parser.add_argument("--save", type=Path)
    opts = parser.parse_args()
    result = inspect(opts.private)
    if opts.save:
        opts.save.write_text(json.dumps(result, indent=2)+"\n", encoding="utf8")
