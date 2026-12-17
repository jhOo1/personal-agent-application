"""Run the frozen RP-Reasoner and MemGate reconstructions on the paired RPEval roster.

Use python -B -X utf8 rp_gate_run.py PRIVATE to check the offline inputs. --live resumes
the same private run. --stop-after votes checks the completed controllers before writing.
--replay --save exports only verified scores in sorted release order. Rows are [cluster,
positions, [Qwen/Qwen, Qwen/GLM, DeepSeek/Qwen, DeepSeek/GLM]] using FIELDS below.
"""
from argparse import ArgumentParser
from pathlib import Path
from unittest.mock import patch

from rp_gate_inputs import METHODS, VOTES, prepare, packets, read, requests
import ds_writer_run as transfer

NAME = "rp-gate-paired-rpeval-1"
QWEN, GLM = JUDGES = transfer.JUDGES
WRITERS = QWEN, transfer.WRITER
FIELDS = ("Micro", "Macro", "Judge", "FB", "UPB", "RII", "LF", "VG")
EXPORTS = dict(zip(METHODS, ("rp_gate_rp.json", "rp_gate_memgate.json"), strict=True))


class Checked:
    """Check the exact original wire and actual deployment on each successful replay."""
    def __init__(self, client, model, *, response_ids=()):
        self.client, self.model = client, model
        self.response_ids = {model, *response_ids}

    def ask(self, slot, stage, wire):
        from paired_jobs import b
        answer = self.client.ask(slot, stage, wire)
        sha = b.fill.sha
        normalized = {k: v for k, v in wire.items() if k not in ("stream", "stream_options")}
        normalized["model"] = self.model
        digest = sha([slot, normalized])
        for attempt in range(4):
            rec = read(self.client.cache / f"{digest}-{attempt}.json")
            assert rec["original_wire"] == sha(wire) and rec["slot"] == slot and rec["key"] == digest
            if rec["answer"]:
                assert rec["model"] in self.response_ids and rec["answer"] == answer
                return answer
        raise ValueError("Missing verified receipt")


def run(data, stop_after, audit_qwen=False):
    import note_run as notes
    import runtime_core as core
    from paired_jobs import b, ask, validated, local_client
    from proposals.qamc_rpreasoner_paper.fusion import rankings
    from light_grading import grade_with_recovery
    from unified_grading_results import validate
    args, panel, clustered = data.args, data.panel, data.clustered
    sha, queue = b.fill.sha, notes.r.queue
    names = {k+"_"+m: (k, m) for k in sorted(panel) for m in METHODS}
    lock = sha([NAME, WRITERS, JUDGES, data.existing, data.keep, data.pending, data.available,
                {k: [sha(panel[k]), sha(data.written[k])] for k in sorted(panel)}])
    assert len(names) == 1200 and b.fill.ACTIVE == QWEN
    assert lock == "ec23a100d679a76ea67b99a937949e7e680f03bd372ffb5c9ea2ada86e46245a"
    print("Locked RPEval roster", lock, flush=True)
    shared = None

    def dispatch(folder, *, rpm, per_key):
        nonlocal shared
        if shared is None:
            shared = notes.Shared(folder, rpm=18, per_key=15)
        return shared

    def stage(part, model, inputs, callback):
        if not inputs:
            return {}
        def execute(client, label):
            return callback(Checked(client, model), label)
        with patch.object(queue.b, "Dispatch", dispatch), patch.object(queue, "NAME", NAME), \
                patch.object(queue, "LOCK", lock):
            return queue.stage(args, part, model, inputs, execute)

    def vote(client, label):
        k, v = label.rsplit("_", 1)
        task, history, _ = panel[k]
        public = core.public(task, history)
        wire = data.pending[label]
        assert wire == requests(task, history)[v]
        def valid(text):
            rankings(public, core.parse_object(text))
            return text
        # One original RP estimator vote per identical request, shared by the two methods.
        text = validated(client, NAME+"/vote/"+sha(wire), "RPR_"+v, wire, valid)
        return dict(text=text)

    def build(results):
        ready = {}
        for k, (task, history, _) in panel.items():
            votes = dict(data.existing[k])
            for v in VOTES:
                if v not in votes:
                    votes[v] = results[k+"_"+v]["text"]
            wires = packets(task, history, votes, data.keep[k], data.subset)
            for m in METHODS:
                ready[k+"_"+m] = wires[m]
        assert set(ready) == set(names) and all(ready[k] == w for k,w in data.available.items())
        return ready

    def recover(wires, model):
        matched = {}
        with patch.object(b.fill, "ACTIVE", model):
            cache = Checked(local_client(args.out), model)
            for label, wire in wires.items():
                k, _ = names[label]
                if model == QWEN:
                    prior, answer, grades = data.written[k]
                    if prior == wire:
                        validate({"v41": grades, "candidate": grades}, clustered[k][1])
                        matched[label] = answer
                else:
                    # A DS transfer can be reused only on the same presentation and wire.
                    prefix = transfer.NAME+"/write/"+k+"_QAMC"
                    try:
                        text = ask(cache, prefix, "Writer", wire)
                    except FileNotFoundError:
                        continue
                    assert text.strip() and text == read(args.out/(transfer.NAME+"-write")/(k+"_QAMC.json"))["text"]
                    matched[label] = text
        return matched

    if not (args.live or args.replay):
        for model in WRITERS:
            print("Matched completed terminal draws", model, len(recover(data.available, model)), flush=True)
        return

    votes = stage("votes", QWEN, {k:sha(w) for k,w in data.pending.items()}, vote)
    wires = build(votes)
    print("Real paired terminal inputs", len(wires), sha(wires), flush=True)
    if stop_after == "votes":
        return
    outputs, old = {}, {}
    for model in WRITERS:
        old[model] = recover(wires, model)
        active = {k:sha(w) for k,w in wires.items() if k not in old[model]}
        def write(client, label):
            text = ask(client, NAME+"/write/"+label, "Actor", wires[label])
            assert text.strip()
            return dict(text=text)
        responses = stage("write-"+model, model, active, write)
        outputs[model] = {**old[model], **{k:r["text"] for k,r in responses.items()}}
        assert set(outputs[model]) == set(names)
        print("Writer", model, "reused", len(old[model]), "new", len(active), flush=True)
        if stop_after == model:
            return
    if stop_after == "writes":
        return

    judgments = {}
    audit_judges = (QWEN,) if audit_qwen else JUDGES
    for judge in audit_judges:
        for writer in WRITERS:
            texts = outputs[writer]
            part = "grade-"+writer+"-"+judge
            reused = {}
            active = {}
            for label,(k,m) in names.items():
                if writer == judge == QWEN and label in old[QWEN]:
                    reused[label] = data.written[k][2]
                else:
                    active[label] = sha([panel[k][2], texts[label]])
            # One read-only journal per stage, shared by all grade workers.
            history = Checked(local_client(args.out), judge)
            class Reader:
                def __init__(self, client):
                    self.client = client
                    self.cache = history
                def ask(self, slot, kind, wire):
                    assert kind in ("DetailedJudge", "JudgeField", "Figure14Judge")
                    assert wire["temperature"] == 0 and wire["model"] == b.fill.SOURCE
                    # Prefer any previously issued call for this run (including truncated records).
                    # Previously completed transfer grades can be shared only by exact wire.
                    own = NAME+"/grade/"+slot
                    try:
                        return self.cache.ask(own, kind, wire)
                    except FileNotFoundError:
                        pass
                    for prefix in ("judge-", "original-"):
                        try:
                            return self.cache.ask(transfer.NAME+"/"+prefix+judge+"/"+slot, kind, wire)
                        except FileNotFoundError:
                            pass
                    return self.client.ask(own, kind, wire)
            def score(client, label):
                k, _ = names[label]
                scores = grade_with_recovery(panel[k][2], texts[label], args.assets, Reader(client))
                validate({"v41": scores, "candidate": scores}, clustered[k][1])
                return dict(scores=scores)
            fresh = stage(part, judge, active, score)
            grades = {**reused, **{k:r["scores"] for k,r in fresh.items()}}
            assert set(grades) == set(names)
            judgments[writer, judge] = grades
    exports = {}
    for method in METHODS:
        export = [[clustered[k][0], clustered[k][1],
                   [[judgments[w,j][k+"_"+method][f] for f in FIELDS] for w in WRITERS for j in audit_judges]]
                  for k in sorted(panel)]
        assert len(export) == 600 and sum(x[1] for x in export) == 1906
        print(method, "whole-answer counts", [sum(x[2][i][1] for x in export) for i in range(len(export[0][2]))], flush=True)
        exports[method] = export
    return exports


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("private", type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--live", action="store_true")
    mode.add_argument("--replay", action="store_true")
    parser.add_argument("--stop-after", choices=("votes", *WRITERS, "writes"))
    parser.add_argument("--save", action="store_true")
    parser.add_argument("--audit-qwen", action="store_true",
                        help="Offline only. Verify completed Qwen grades for both writers while GLM is unavailable.")
    params = parser.parse_args()
    if (params.save or params.audit_qwen) and (not params.replay or params.stop_after):
        parser.error("Only complete, verified offline replays can be exported")
    data = prepare(params.private.resolve())
    data.args.live, data.args.replay = params.live, params.replay
    results = run(data, params.stop_after, params.audit_qwen)
    if params.save:
        from paired_jobs import b
        for method, rows in results.items():
            filename = EXPORTS[method].replace(".json", "_qwen.json") if params.audit_qwen else EXPORTS[method]
            b.fill.save(Path(__file__).resolve().with_name(filename), rows)


if __name__ == "__main__":
    main()
