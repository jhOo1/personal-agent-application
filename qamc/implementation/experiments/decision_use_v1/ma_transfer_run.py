"""MemAdapter on RPEval with frozen Qwen control and two terminal writers."""
from argparse import ArgumentParser
from pathlib import Path
from unittest.mock import patch
import json

from ma_transfer_inputs import prepare, receipt, QWEN, DS, GLM, FIELDS

NAME = "ma-transfer-rpeval-v1"
LOCK = "980f8ad2a8181fa9d0c12ac311e16222645d3e175690146be1c628a26000a6a5"


class Replay:
    """Verify model, slot, original request and first usable answer on replay."""
    def __init__(self, client, model):
        assert client.api is None
        self.client, self.model = client, model

    def ask(self, slot, kind, wire):
        from paired_jobs import b
        def read(name):
            return json.loads((self.client.cache / name).read_bytes())
        return receipt(read, b.fill, self.model, slot, kind, wire)


def run(p, options):
    import note_run as notes
    from paired_jobs import ask
    from light_grading import grade_with_recovery
    from unified_grading_results import validate

    args = p.args
    args.live, args.replay = options.live, options.replay
    queue = notes.r.queue
    sha = p.fill.sha
    assert queue.b.fill is p.fill and p.lock == LOCK and not (args.live and args.replay)
    shared = None

    def dispatch(folder, *, rpm, per_key):
        nonlocal shared
        if shared is None:
            shared = notes.Shared(folder, rpm=18, per_key=15)
        return shared

    def stage(part, model, inputs, callback):
        def execute(client, key):
            return callback(Replay(client, model) if args.replay else client, key)
        with patch.object(queue.b, "Dispatch", dispatch), patch.object(queue, "NAME", NAME), \
                patch.object(queue, "LOCK", LOCK):
            return queue.stage(args, part, model, inputs, execute)

    def generate(client, key):
        terminal = []
        def request(kind, wire, attempt):
            assert wire["model"] == p.fill.SOURCE and wire["temperature"] == 0
            wire = dict(wire, max_tokens=p.limits[kind])
            if kind == "MemGeneration":
                terminal.append(wire)
            # Shared, query-blind induction. Independent final draws per presentation.
            slot = "induction" if kind == "MemInduction" else key + "/" + kind
            return ask(client, f"{NAME}/qwen/{slot}/{attempt}", kind, wire)
        text = p.writer(p.bridge, p.roster[key][0], request)
        assert text and len(terminal) == 1
        return dict(wire=terminal[0], text=text)

    inputs = {k: sha(p.roster[k][2]) for k in p.fresh}
    generated = stage("qwen", QWEN, inputs, generate)
    if not (args.live or args.replay):
        print("Offline. 450 new Qwen, 600 DeepSeek, 1050 Qwen grades, 1200 GLM grades.")
        return
    packets = {**p.old, **generated}
    keys = sorted(p.roster)
    assert set(packets) == set(keys)
    for v in packets.values():
        w = v["wire"]
        assert w["temperature"] == 0 and w["model"] == p.fill.SOURCE
        assert w["max_tokens"] == p.limits["MemGeneration"] and v["text"].strip()

    def transfer(client, key):
        text = ask(client, NAME + "/ds/" + key, "MemGeneration", packets[key]["wire"]).strip()
        assert text
        return dict(text=text)

    swapped = stage("ds", DS, {k: sha(packets[k]["wire"]) for k in keys}, transfer)
    texts = {k + "_" + tag: src[k]["text"] for k in keys for tag, src in
             (("qwen", packets), ("ds", swapped))}
    assert len(texts) == 1200
    judgments = {}
    for model in (QWEN, GLM):
        part = "judge-" + model
        active, reused = {}, {}
        old = {sha([p.roster[k][2], v["text"]]): v["scores"]
               for k, v in p.old.items()} if model == QWEN else {}
        for label, text in texts.items():
            key = label.rsplit("_", 1)[0]
            digest = sha([p.roster[key][2], text])
            if digest in old:
                reused[label] = old[digest]
            else:
                active[label] = digest

        class Grader:
            def __init__(self, client):
                self.client = client

            def ask(self, slot, kind, wire):
                assert kind in ("DetailedJudge", "JudgeField", "Figure14Judge")
                assert wire["model"] == p.fill.SOURCE and wire["temperature"] == 0
                return self.client.ask(NAME + "/" + part + "/" + slot, kind, wire)

        def score(client, label):
            key = label.rsplit("_", 1)[0]
            values = grade_with_recovery(p.roster[key][2], texts[label], args.assets, Grader(client))
            validate(dict(v41=values, candidate=values), p.clustered[key][1])
            return dict(scores=values)

        fresh = stage(part, model, active, score)
        judgments[model] = {**reused, **{k: v["scores"] for k, v in fresh.items()}}
        assert set(judgments[model]) == set(texts)

    rows = []
    for key in keys:
        q, n, _ = p.clustered[key]
        vectors = []
        for tag in ("qwen", "ds"):
            for judge in (QWEN, GLM):
                scores = judgments[judge][key + "_" + tag]
                validate(dict(v41=scores, candidate=scores), n)
                vectors.append([scores[f] for f in FIELDS])
        rows.append([q, n, vectors])
    assert len(rows) == 600 and sum(r[1] for r in rows) == 1906
    if args.replay and options.save:
        p.fill.save(options.save, rows)
    print("Verified" if args.replay else "Collected", len(rows), "presentations, four arms", flush=True)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("private", type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--live", action="store_true")
    mode.add_argument("--replay", action="store_true")
    parser.add_argument("--save", type=Path)
    params = parser.parse_args()
    if params.save and not params.replay:
        parser.error("Only an offline replay can export scores")
    run(prepare(params.private.resolve()), params)


if __name__ == "__main__":
    main()
