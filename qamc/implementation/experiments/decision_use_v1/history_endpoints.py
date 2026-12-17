"""Matched full- and empty-history controls on the 600 RPEval presentations.

One draw per distinct writer wire, one grade per distinct (rubric, output).
The same prompt as the choice-density control. No role orders or reference
labels enter either writer. Export only after a complete offline replay.
"""
from argparse import ArgumentParser
from pathlib import Path
from unittest.mock import patch
import json

from choice_density import PROMPT
from ds_full_run import roster, FIELDS
from rp_gate_run import Checked, QWEN

NAME = "advice-endpoints-v1"
ARMS = ("none", "full")


def main():
    p = ArgumentParser()
    p.add_argument("private", type=Path)
    mode = p.add_mutually_exclusive_group()
    mode.add_argument("--live", action="store_true")
    mode.add_argument("--replay", action="store_true")
    cfg = p.parse_args()
    args, panel, _, refs = roster(cfg.private)
    args.live, args.replay, args.expected_slots = cfg.live, cfg.replay, 5
    import note_run
    from paired_jobs import ask, b, wire
    from light_grading import grade_with_recovery
    from unified_grading_results import validate
    sha, queue = b.fill.sha, note_run.r.queue
    assert b.fill.ACTIVE == QWEN
    keys = sorted(panel)
    pairs, requests = {}, {}
    for k in keys:
        task, history, _ = panel[k]
        for arm in ARMS:
            req = wire(PROMPT, dict(assignment=task, records=history if arm == "full" else []), 8192)
            slot = sha(req)
            pairs[k, arm] = slot
            requests[slot] = req
    assert len(requests) == 783
    lock = sha([NAME, QWEN, PROMPT, [[k, a, slot, sha(panel[k][2])] for (k,a),slot in pairs.items()]])
    print("Frozen wire and roster", lock, flush=True)

    class Dispatch(note_run.Dispatch):
        def __init__(self, folder, *, rpm, per_key):
            super().__init__(folder, rpm=20, per_key=12, fifth_api_key=None)
            assert len(self.request_counts) == 5 and self.ceiling <= 12

        def load_stage(self, name, workers):
            super().load_stage(name, 60)
            print("5 slots, 12 per key, 20 RPM, 60 workers", flush=True)
            return 60

    shared = None
    def dispatch(folder, *, rpm, per_key):
        nonlocal shared
        if shared is None:
            shared = Dispatch(folder, rpm=rpm, per_key=per_key)
        return shared

    def stage(part, inputs, callback):
        with patch.object(queue.b, "Dispatch", dispatch), patch.object(queue, "NAME", NAME), \
                patch.object(queue, "LOCK", lock):
            return queue.stage(args, part, QWEN, {i: i for i in inputs},
                               lambda c, i: callback(Checked(c, QWEN), i))

    def write(client, slot):
        text = ask(client, NAME+"/write/"+slot, "Writer", requests[slot])
        assert text.strip()
        return dict(text=text)

    texts = stage("write", requests, write)
    if not (cfg.live or cfg.replay):
        return
    assert set(texts) == set(requests)
    index, scoring = {}, {}
    for (k, arm), slot in pairs.items():
        ref, text = panel[k][2], texts[slot]["text"]
        token = sha([ref, text])
        index[k, arm] = token
        scoring[token] = ref, text, refs[k][1]

    def grade(client, token):
        ref, text, count = scoring[token]
        class Judge:
            def ask(self, slot, kind, req):
                return client.ask(NAME+"/grade/"+slot, kind, req)
        values = grade_with_recovery(ref, text, args.assets, Judge())
        validate({"v41": values, "candidate": values}, count)
        return dict(values=[values[f] for f in FIELDS])

    scores = stage("grade", scoring, grade)
    assert set(scores) == set(scoring)
    if cfg.replay:
        rows = [[*refs[k][:2], [scores[index[k,a]]["values"] for a in ARMS]] for k in keys]
        assert len(rows) == 600 and sum(r[1] for r in rows) == 1906
        print("Whole answers", [sum(r[2][a][1] for r in rows) for a in range(2)])
        out = dict(arms=ARMS, fields=FIELDS, prompt=PROMPT, rows=rows,
                   draws=len(texts), grades=len(scores))
        Path(__file__).with_suffix(".json").write_text(json.dumps(out, separators=(",", ":"))+"\n",
                                                     encoding="utf8")


if __name__ == "__main__":
    main()
