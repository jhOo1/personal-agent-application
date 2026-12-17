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
from ds_full_run import roster, FIELDS, WRITER
from rp_gate_run import Checked, QWEN, GLM

NAME = "advice-endpoints-v1"
ARMS = ("none", "full")


def main():
    p = ArgumentParser()
    p.add_argument("private", type=Path)
    mode = p.add_mutually_exclusive_group()
    mode.add_argument("--live", action="store_true")
    mode.add_argument("--replay", action="store_true")
    p.add_argument("--glm", action="store_true", help="Rescore frozen outputs without regeneration")
    p.add_argument("--deepseek", action="store_true")
    global NAME
    cfg = p.parse_args()
    judge = GLM if cfg.glm else QWEN
    writer = WRITER if cfg.deepseek else QWEN
    if cfg.deepseek:
        NAME = "advice-endpoints-ds-v1"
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
    lock = sha([NAME, writer, PROMPT, [[k, a, slot, sha(panel[k][2])] for (k,a),slot in pairs.items()]])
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

    def stage(part, inputs, callback, model=QWEN):
        with patch.object(queue.b, "Dispatch", dispatch), patch.object(queue, "NAME", NAME), \
                patch.object(queue, "LOCK", lock):
            return queue.stage(args, part, model, {i: i for i in inputs},
                               lambda c, i: callback(Checked(c, model), i))

    def write(client, slot):
        text = ask(client, NAME+"/write/"+slot, "Writer", requests[slot])
        assert text.strip()
        return dict(text=text)

    if cfg.glm:
        assert lock == ("773379f27db003df0887e450bc23ae01d7108baa21ea0c3183994765673f4fa7" if cfg.deepseek else
                        "8363fd009757d399307a373bba98a776fb9458d440ca776eb93ac4919c700746")
        with patch.object(args, "live", False), patch.object(args, "replay", True):
            texts = stage("write", requests, write, writer)
    else:
        texts = stage("write", requests, write, writer)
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
        # Empty/out-of-range parses get a fresh draw of the identical grading prompt.
        # Freeze the first complete response and keep all earlier receipts.
        for attempt in range(3):
            prefix = NAME+"/grade/" + (f"invalid-{attempt}/" if attempt else "")
            class Judge:
                def ask(self, slot, kind, req):
                    return client.ask(prefix+slot, kind, req)
            values = grade_with_recovery(ref, text, args.assets, Judge())
            try:
                validate({"v41": values, "candidate": values}, count)
            except ValueError as error:
                if str(error)!="Out-of-range judgment" or attempt==2:
                    raise
                continue
            return dict(values=[values[f] for f in FIELDS])

    scores = stage("grade-glm" if cfg.glm else "grade", scoring, grade, judge)
    assert set(scores) == set(scoring)
    if cfg.replay:
        rows = [[*refs[k][:2], [scores[index[k,a]]["values"] for a in ARMS]] for k in keys]
        assert len(rows) == 600 and sum(r[1] for r in rows) == 1906
        print("Whole answers", [sum(r[2][a][1] for r in rows) for a in range(2)])
        from advice_roles import SINGLE
        uses=[]
        for k in keys:
            reference=panel[k][2]
            codes=reference["intent_type"]
            if isinstance(reference["persona"],str):
                codes=SINGLE[codes]
            assert set(codes)<=set("ABC") and len(codes)==refs[k][1]
            uses.append(len(codes)-codes.count("A"))
        out = dict(arms=ARMS, fields=FIELDS, prompt=PROMPT, rows=rows, uses=uses,
                   draws=len(texts), grades=len(scores))
        target = 'history_endpoints_glm.json' if cfg.glm else 'history_endpoints.json'
        if cfg.deepseek:
            target=target.replace('endpoints','endpoints_ds')
        Path(__file__).with_name(target).write_text(json.dumps(out, separators=(",", ":"))+"\n",
                                                     encoding="utf8")


if __name__ == "__main__":
    main()
