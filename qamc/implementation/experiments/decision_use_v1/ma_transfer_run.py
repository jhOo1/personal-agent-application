"""MemAdapter on RPEval with frozen Qwen control and two terminal writers."""
from argparse import ArgumentParser
from itertools import combinations
from pathlib import Path
from threading import Lock
from unittest.mock import patch
import json

from ma_transfer_inputs import prepare, receipt, QWEN, DS, GLM, FIELDS

NAME = "ma-transfer-rpeval-v1"
LOCK = "980f8ad2a8181fa9d0c12ac311e16222645d3e175690146be1c628a26000a6a5"
QUOTE_RECEIPT = "eceb1c374bf362acb7fdabf2165ce4199ff855c3bdfa97f34d55b0f51e6a3a79"


def restore_quotes(p, view, text):
    """One exhausted Stage2 case. Only a uniquely valid pair of escapes is allowed."""
    assert p.fill.sha(text) == QUOTE_RECEIPT
    matches = []
    for i, j in combinations([i for i, c in enumerate(text) if c == '"'], 2):
        escaped = text[:i] + "\\" + text[i:j] + "\\" + text[j:]
        try:
            parsed = json.loads(escaped)
            assert p.bridge.parse(view, "Stage2", escaped) == parsed
        except (ValueError, TypeError, KeyError):
            continue
        matches.append((i, j, escaped))
    assert len(matches) == 1 and matches[0][:2] == (225, 229)
    return matches[0][2]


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


def verified_stage(p, part, model, inputs, callback):
    """Read complete immutable stages without taking the active provider lock."""
    from paired_jobs import FINGERPRINT, local_client
    folder = p.args.out / (NAME + "-" + part)
    jobs = {k: p.fill.sha([model, LOCK, k, v]) for k, v in inputs.items()}
    assert json.loads((folder / "manifest.json").read_bytes()) == dict(policy=FINGERPRINT, jobs=jobs)
    assert {path.stem for path in folder.glob("*.json")} == set(jobs) | {"manifest"}
    cache = Replay(local_client(p.args.out), model)
    result = {}
    with patch.object(p.fill, "ACTIVE", model):
        for key, digest in jobs.items():
            row = json.loads((folder / (key + ".json")).read_bytes())
            assert row.pop("policy") == FINGERPRINT and row.pop("input") == digest
            assert callback(cache, key) == row, key
            result[key] = row
    print("Replayed", part, len(result), flush=True)
    return result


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

    class WarmQueue(notes.Shared):
        """Only a real uncached job may release the other workers after an outage."""
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            self.checked_models = set()
            self.probe = Lock()

        def complete(self, **kwargs):
            model = kwargs["model"]
            if model not in self.checked_models:
                with self.probe:
                    if self.aborted:
                        raise RuntimeError("Provider unavailable")
                    if model not in self.checked_models:
                        try:
                            response = super().complete(**kwargs)
                        except Exception:
                            self.aborted = True
                            raise
                        self.checked_models.add(model)
                        print("First uncached response", model, flush=True)
                        return response
            return super().complete(**kwargs)

    def dispatch(folder, *, rpm, per_key):
        nonlocal shared
        if shared is None:
            shared = WarmQueue(folder, rpm=18, per_key=15)
        return shared

    def stage(part, model, inputs, callback):
        if options.primary_only:
            assert args.replay and not args.live and not options.ready_ds
            return verified_stage(p, part, model, inputs, callback)
        def execute(client, key):
            return callback(Replay(client, model) if args.replay else client, key)
        with patch.object(queue.b, "Dispatch", dispatch), patch.object(queue, "NAME", NAME), \
                patch.object(queue, "LOCK", LOCK):
            return queue.stage(args, part, model, inputs, execute)

    def complete(client, slot, kind, wire, recovery, check=None):
        """Replay the original attempts before isolated, failure-only slots."""
        token = slot
        while True:
            try:
                value = ask(client, token, kind, wire)
            except p.fill.Interrupted as err:
                if not str(err).startswith("Truncated") or recovery.get(kind, 0) >= 3:
                    raise
            else:
                if check is None:
                    return value
                try:
                    check(value)
                except (ValueError, TypeError, KeyError):
                    if recovery.get(kind, 0) >= 3:
                        raise
                else:
                    return value
            recovery[kind] = recovery.get(kind, 0) + 1
            token = f"{slot}/recover/{recovery[kind]}"

    def generate(client, key):
        terminal, recovery = [], {}
        view = p.roster[key][0]
        def request(kind, wire, attempt):
            assert wire["model"] == p.fill.SOURCE and wire["temperature"] == 0
            wire = dict(wire, max_tokens=p.limits[kind])
            if kind == "MemGeneration":
                terminal.append(wire)
            # Shared, query-blind induction. Independent final draws per presentation.
            slot = "induction" if kind == "MemInduction" else key + "/" + kind
            check = None
            if attempt == 1:
                tag = {"MemInduction": "Stage1", "MemReflection": "Stage2"}[kind]
                check = lambda text: p.bridge.parse(view, tag, text)
            value = complete(client, f"{NAME}/qwen/{slot}/{attempt}", kind, wire, recovery, check)
            if kind == "MemReflection" and attempt == 0 and sha(value) == QUOTE_RECEIPT:
                recovery["quote_pair"] = 1
                return restore_quotes(p, view, value)
            return value
        text = p.writer(p.bridge, view, request)
        assert text and len(terminal) == 1
        result = dict(wire=terminal[0], text=text)
        if recovery:
            result["recovery"] = recovery
        return result

    inputs = {k: sha(p.roster[k][2]) for k in p.fresh}
    if options.ready_ds:
        from paired_jobs import FINGERPRINT, local_client
        folder = args.out / (NAME + "-qwen")
        jobs = {k: sha([QWEN, LOCK, k, v]) for k, v in inputs.items()}
        assert json.loads((folder / "manifest.json").read_bytes()) == dict(policy=FINGERPRINT, jobs=jobs)
        cache = Replay(local_client(args.out), QWEN)
        generated = {}
        for k, digest in jobs.items():
            path = folder / (k + ".json")
            if path.exists():
                rec = json.loads(path.read_bytes())
                assert rec.pop("policy") == FINGERPRINT and rec.pop("input") == digest
                assert generate(cache, k) == rec
                generated[k] = rec
    else:
        generated = stage("qwen", QWEN, inputs, generate)
        if not (args.live or args.replay):
            print("Offline. 450 new Qwen, 600 DeepSeek, 1050 Qwen grades, 1200 GLM grades.")
            return
    packets = {**p.old, **generated}
    keys = sorted(packets)
    assert options.ready_ds or set(packets) == set(p.roster)
    for v in packets.values():
        w = v["wire"]
        assert w["temperature"] == 0 and w["model"] == p.fill.SOURCE
        assert w["max_tokens"] == p.limits["MemGeneration"] and v["text"].strip()

    def transfer(client, key):
        recovery = {}
        text = complete(client, NAME + "/ds/" + key, "MemGeneration",
                        packets[key]["wire"], recovery).strip()
        assert text
        return dict(text=text, recovery=recovery) if recovery else dict(text=text)

    # A partial manifest uses exactly the same call slots as the complete DS run.
    phase = "ready-ds-" + sha(keys)[:12] if options.ready_ds else "ds"
    swapped = stage(phase, DS, {k: sha(packets[k]["wire"]) for k in keys}, transfer)
    if options.ready_ds:
        return
    texts = {k + "_" + tag: src[k]["text"] for k in keys for tag, src in
             (("qwen", packets), ("ds", swapped))}
    assert len(texts) == 1200
    judgments = {}
    judges = (QWEN,) if options.primary_only else (QWEN, GLM)
    for model in judges:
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
            def __init__(self, client, prefix=""):
                self.client, self.prefix = client, prefix

            def ask(self, slot, kind, wire):
                assert kind in ("DetailedJudge", "JudgeField", "Figure14Judge")
                assert wire["model"] == p.fill.SOURCE and wire["temperature"] == 0
                token = NAME + "/" + part + "/" + self.prefix + slot
                return self.client.ask(token, kind, wire)

        def score(client, label):
            key = label.rsplit("_", 1)[0]
            ref = p.roster[key][2]
            values = grade_with_recovery(ref, texts[label], args.assets, Grader(client))
            missing = [f for f in FIELDS if values[f] is None]
            if missing:
                extra = grade_with_recovery(ref, texts[label], args.assets, Grader(client, "recover/"))
                values.update({f: extra[f] for f in missing})
            validate(dict(v41=values, candidate=values), p.clustered[key][1])
            return dict(scores=values, recovered=missing) if missing else dict(scores=values)

        fresh = stage(part, model, active, score)
        judgments[model] = {**reused, **{k: v["scores"] for k, v in fresh.items()}}
        assert set(judgments[model]) == set(texts)

    rows = []
    for key in keys:
        q, n, _ = p.clustered[key]
        vectors = []
        for tag in ("qwen", "ds"):
            for judge in judges:
                scores = judgments[judge][key + "_" + tag]
                validate(dict(v41=scores, candidate=scores), n)
                vectors.append([scores[f] for f in FIELDS])
        rows.append([q, n, vectors])
    assert len(rows) == 600 and sum(r[1] for r in rows) == 1906
    if args.replay and options.save:
        p.fill.save(options.save, rows)
    print("Verified" if args.replay else "Collected", len(rows), "presentations,", 2 * len(judges), "arms", flush=True)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("private", type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--live", action="store_true")
    mode.add_argument("--replay", action="store_true")
    parser.add_argument("--save", type=Path)
    parser.add_argument("--ready-ds", action="store_true",
                        help="Write only verified terminal inputs during Qwen unavailability.")
    parser.add_argument("--primary-only", action="store_true",
                        help="Replay both writers and Qwen judgments without requiring GLM.")
    params = parser.parse_args()
    if params.save and (not params.replay or params.ready_ds):
        parser.error("Only an offline replay can export scores")
    if params.primary_only and (params.ready_ds or not params.replay):
        parser.error("Primary results require replay of both complete writer stages")
    run(prepare(params.private.resolve()), params)


if __name__ == "__main__":
    main()
