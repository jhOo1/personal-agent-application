"""RPEval. Recompute all generative decisions with DeepSeek. Preserve the two judges."""
from argparse import ArgumentParser
from collections import Counter
from pathlib import Path
from unittest.mock import patch
import json
import threading

from ds_writer_inputs import configure
from ds_writer_run import JUDGES, WRITER, NAME as TRANSFER
from rp_gate_run import Checked, NAME as RP
from ma_transfer_run import NAME as MA

NAME = "ds-full-rpeval-1"
SLOTS, PER_SLOT, RPM = 5, 12, 20
FIELDS = ("Micro", "Macro", "Judge", "FB", "UPB", "RII", "LF", "VG")
TRANSIENT = {"HTTP 500", "HTTP 502", "HTTP 503", "HTTP 504", "TimeoutError",
             "ConnectionResetError", "RemoteDisconnected", "Empty answer", "Invalid chat response",
             "IncompleteRead", "ValueError", "JSONDecodeError"}


def roster(private):
    args = configure(private.resolve())
    import des2gen_remaining_results as d
    from routing_check import advice_cases
    panel = {k: (t, h, r) for k, t, h, r in advice_cases(args.assets / "rp.zip")}
    views = dict(d.d.cases(args.assets, {**d.OLD, **d.d.GROUPS}))
    clusters = d.candidate(views)
    assert len(panel) == 600 and set(panel) == set(views) == set(clusters)
    assert all(panel[k][2] == views[k][2] for k in panel)
    assert sum(n for _, n, _ in clusters.values()) == 1906
    assert len({q for q, _, _ in clusters.values()}) == 185
    return args, panel, views, clusters


class Tagged:
    """Wrap the existing private journal. No Qwen decisions are read by synthesis."""
    def __init__(self, client, historical, model, key, method):
        self.client = Checked(client, model)
        self.history = historical
        self.key = key
        self.method = method
        self.model = model
        self.trace = []
        self.rank = None

    def ask(self, slot, stage, wire):
        from paired_jobs import b
        f = b.fill
        assert f.ACTIVE == self.model and wire["model"] == f.SOURCE
        grader = stage in ("DetailedJudge", "JudgeField", "Figure14Judge")
        assert grader == (self.model in JUDGES)
        previous = []
        if grader:
            assert wire["temperature"] == 0
            own = NAME+"/grade/"+slot
            previous = [TRANSFER+"/"+prefix+self.model+"/"+slot for prefix in ("judge-", "original-")]
            previous.append(RP+"/grade/"+slot)
            if self.method == "MemAdapter":
                previous.insert(0, MA+"/judge-"+self.model+"/"+slot)
        else:
            own = NAME+"/"+self.method+"/"+slot
            if stage in ("Actor", "Writer", "Write-exclusion") and self.method in ("QAMC", "Des2Gen"):
                previous = [TRANSFER+"/write/"+self.key+"_"+self.method]
            if stage == "Actor" and self.method in ("RP-Reasoner", "MemGate"):
                previous = [RP+"/write/"+self.key+"_"+self.method]
                # The original transfer reused this exact presentation when its packet matched.
                previous.append(TRANSFER+"/write/"+self.key+"_QAMC")
            if stage == "MemGeneration":
                previous = [MA+"/ds/"+self.key]
            if stage.startswith("RPR_"):
                # One pair of RP estimates per distinct input shared between RP and MemGate.
                own = NAME+"/votes/"+slot
                if slot.endswith("/0"):
                    from proposals.qamc_rpreasoner_paper.fusion import rankings
                    import runtime_core as core
                    label = stage.removeprefix("RPR_")
                    # Accept a QAMC vote only for the same presentation and the exact
                    # RP request. Validate it against RP's original parser.
                    k = self.key
                    t, h = self.public_input
                    for attempt in range(6):
                        old_slot = f"{NAME}/QAMC/v41/{k}/{label}/{attempt}"
                        try:
                            saved = self.history.ask(old_slot, label, wire)
                            rankings(core.public(t,h), core.parse_object(saved))
                        except (FileNotFoundError, f.Interrupted, KeyError, ValueError, TypeError):
                            continue
                        previous.append(old_slot)
                        break
        for prior in previous:
            try:
                text = self.history.ask(prior, stage, wire)
            except (FileNotFoundError, f.Interrupted):
                continue
            break
        else:
            try:
                text = self.client.ask(own, stage, wire)
            except f.Interrupted as error:
                # Do not issue another draw for a completed, capped or invalid decision.
                # The journal already exhausted this slot with no provider answer.
                if str(error) not in TRANSIENT:
                    raise
                own += "/transport-recovery"
                text = self.client.ask(own, stage, wire)
            prior = None
        if stage == "IPE":
            self.rank = text
        self.trace.append([stage, prior or own, f.sha(wire), f.sha(text), bool(prior)])
        return text


def qamc(c, key, task, records):
    import advice
    import profile_pairs
    import runtime_core as core
    import unified
    from paired_jobs import b
    from soft_recovery import retry_writer
    from qamc.preference_priority import should_read

    branch = unified.branch(task, records)
    if branch == "compile":
        req = unified.request(c, key, task, records, unified.Incumbent())
        text = retry_writer(c, key+"/general", "Write-exclusion", req)
        return dict(text=text, route="general")
    assert branch in ("keep", "reconsider")
    text, meta = advice.control(c, key, task, records)
    order = None
    if len(records) == 1 and c.rank:
        order = core.rankings(core.public(task, records), core.parse_object(c.rank))[records[0]["memory_id"]]
    result = dict(route="original", action=meta["action"], order=order, draft=b.fill.sha(text))
    if should_read(meta["action"], order, len(records)):
        assert branch == "reconsider"
        req = profile_pairs.direct_requests(task, records)["direct_decisive"]
        text = retry_writer(c, key+"/light", "Write-exclusion", req)
        result["route"] = "light"
    return dict(result, text=text)


def external(method, args, panel, views):
    """Use the same pinned implementations as the crossed writer experiment."""
    from paired_jobs import b, ask, validated
    import des2gen_remaining as d
    if method == "Des2Gen":
        def run(c, key):
            view, group, _ = views[key]
            def request(kind, wire, attempt=0):
                cap = {"Selector": 8192, "Actor": 16384}[kind]
                return ask(c, f"{key}/{kind}/{attempt}", kind, dict(wire, max_tokens=cap))
            return d.generate(view, group, request)
        return run
    if method == "MemAdapter":
        import ma_transfer_inputs as ma
        writer, limits = ma.frozen(d.rpe)
        bridge = b.fill.bridges(args.root)[0]
        def run(c, key):
            view = views[key][0]
            def request(kind, wire, attempt):
                assert wire["temperature"] == 0
                wire = dict(wire, max_tokens=limits[kind])
                slot = "induction" if kind == "MemInduction" else key+"/"+kind
                for retry in range(4):
                    suffix = "/recover/"+str(retry) if retry else ""
                    try:
                        value = ask(c, f"{slot}/{attempt}"+suffix, kind, wire)
                        if attempt == 1:
                            bridge.parse(view, {"MemInduction": "Stage1", "MemReflection": "Stage2"}[kind], value)
                    except b.fill.Interrupted as e:
                        if retry == 3 or not str(e).startswith("Truncated"):
                            raise
                    except (ValueError, TypeError, KeyError):
                        if retry == 3:
                            raise
                    else:
                        return value
            return writer(bridge, view, request)
        return run
    import rp_gate_inputs as rp
    import runtime_core as core
    from proposals.qamc_rpreasoner_paper.fusion import rankings
    assert method in rp.METHODS
    keep = rp.masks(args, panel) if method == "MemGate" else dict.fromkeys(panel, ())
    subset = rp.actor()
    def run(c, key):
        task, history, _ = panel[key]
        c.public_input = task, history
        public = core.public(task, history)
        def verify(text):
            rankings(public, core.parse_object(text))
            return text
        votes = {v: validated(c, b.fill.sha(req), "RPR_"+v, req, verify)
                 for v, req in rp.requests(task, history).items()}
        wire = rp.packets(task, history, votes, keep[key], subset)[method]
        return ask(c, key+"/write", "Actor", wire)
    return run


def main(opts):
    assert __debug__
    args, panel, views, clusters = roster(opts.private)
    import note_run as notes
    from paired_jobs import b, local_client
    from light_grading import grade_with_recovery
    from unified_grading_results import validate
    args.live, args.replay = opts.live, opts.replay
    args.expected_slots = SLOTS
    sha, queue = b.fill.sha, notes.r.queue
    shared = None

    def dispatch(folder, *, rpm, per_key):
        nonlocal shared
        if shared is None:
            client_type = notes.Shared
            if opts.stream_ds:
                from ds_full_transport import streaming
                client_type = streaming(client_type, WRITER)
            if opts.ramp:
                class Ramp(client_type):
                    def __init__(self, *a, **kw):
                        super().__init__(*a, **kw)
                        self.gate = threading.Semaphore(1)
                        self.good = 0

                    def complete(self, *a, **kw):
                        with self.gate:
                            if self.aborted:
                                raise RuntimeError("Shared queue paused")
                            try:
                                resp = super().complete(*a, **kw)
                            except Exception:
                                if not self.good:
                                    self.aborted = True
                                raise
                            with self.lock:
                                self.good += 1
                                if self.good < SLOTS * PER_SLOT:
                                    self.gate.release()
                            return resp
                client_type = Ramp
            class FullQueue(client_type):
                def load_stage(self, name, workers):
                    # Keep enough workers to recover after a temporary rate cut.
                    # _wait_turn still enforces live RPM, active calls and cooldowns.
                    super().load_stage(name, workers)
                    return SLOTS * PER_SLOT

            shared = FullQueue(folder, rpm=RPM, per_key=PER_SLOT, fifth_api_key=None)
            assert len(shared.request_counts) == SLOTS and shared.ceiling <= PER_SLOT
            print("Worker pool", SLOTS * PER_SLOT, "per key", PER_SLOT, "RPM per key", RPM, flush=True)
            shared.timeout = 420
        return shared

    def stage(part, model, inputs, fn):
        history = Checked(local_client(args.out), model)
        def execute(client, key):
            tagged = Tagged(client, history, model, key, method)
            out = fn(tagged, key)
            return dict(out, model=model, trace=tagged.trace)
        def offline(options, name, jobs, verify):
            import msvcrt
            from paired_jobs import FINGERPRINT
            folder = options.out / name
            expected = dict(policy=FINGERPRINT, jobs=jobs)
            if opts.prefill:
                with (options.out / "run.lock").open("a+b") as handle:
                    handle.seek(0)
                    msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
                    folder.mkdir(exist_ok=True)
                    manifest = folder / "manifest.json"
                    if not manifest.exists():
                        b.fill.save(manifest, expected)
                    assert json.loads(manifest.read_bytes()) == expected
                    client = local_client(options.out)
                    complete = 0
                    for key, digest in jobs.items():
                        path = folder / (key+".json")
                        if not path.exists():
                            try:
                                row = verify(client, key)
                            except (FileNotFoundError, b.fill.Interrupted):
                                continue
                            b.fill.save(path, dict(policy=FINGERPRINT, input=digest, **row))
                        else:
                            row = json.loads(path.read_bytes())
                            assert row["policy"] == FINGERPRINT and row["input"] == digest
                        complete += 1
                    print("Offline coverage", name, complete, "/", len(jobs), flush=True)
                    return
            assert json.loads((folder / "manifest.json").read_bytes()) == expected
            assert {p.stem for p in folder.glob("*.json")} == set(jobs) | {"manifest"}
            client = local_client(options.out)
            for key, digest in jobs.items():
                record = json.loads((folder / (key+".json")).read_bytes())
                assert record == dict(policy=FINGERPRINT, input=digest, **verify(client, key)), key
        with patch.object(queue.b, "Dispatch", dispatch), patch.object(queue, "NAME", NAME), \
                patch.object(queue, "LOCK", lock), \
                patch.object(queue, "run_jobs", offline if args.replay or opts.prefill else queue.run_jobs):
            return queue.stage(args, part, model, inputs, execute)

    for method in opts.methods:
        jobs = {k: sha([t,h]) for k,(t,h,_) in panel.items()}
        lock = sha([NAME, method, WRITER, JUDGES, jobs])
        print("Study", method, "backbone", WRITER, lock, flush=True)
        baseline = None if method == "QAMC" else external(method, args, panel, views)
        def generate(c, k):
            task, records, _ = panel[k]
            result = (qamc(c, k, task, records) if baseline is None
                      else dict(text=baseline(c, k), route=method))
            assert result["text"].strip() and c.trace
            return result
        if not (args.live or args.replay or opts.prefill):
            print("Offline: cases", len(jobs), "positions", sum(v[1] for v in clusters.values()))
            continue
        texts = stage(method+"-write", WRITER, jobs, generate)
        if opts.prefill:
            continue
        print("Routes", Counter(r["route"] for r in texts.values()),
              "identical DS calls reused", sum(t[-1] for r in texts.values() for t in r["trace"]), flush=True)
        judgments = []
        for model in JUDGES:
            def score(c, k):
                grades = grade_with_recovery(panel[k][2], texts[k]["text"], args.assets, c)
                # Same missing-field policy as ma_transfer_run. A parse failure
                # cannot replace a usable grade or trigger another generation.
                missing = [field for field in FIELDS if grades.get(field) is None]
                if missing:
                    class Recover:
                        def ask(self, slot, kind, wire):
                            return c.ask("recover/"+slot, kind, wire)
                    extra = grade_with_recovery(panel[k][2], texts[k]["text"], args.assets, Recover())
                    grades.update({field: extra[field] for field in missing})
                validate({"v41": grades, "candidate": grades}, clusters[k][1])
                return dict(scores=grades)
            inputs = {k: sha([panel[k][2], t["text"]]) for k,t in texts.items()}
            results = stage(method+"-grade-"+model, model, inputs, score)
            judgments.append(results)
            print(method, model, sum(r["scores"]["Macro"] for r in results.values()), "/", len(results), flush=True)
        if opts.save:
            rows = [[*clusters[k][:2], *[[j[k]["scores"][f] for f in FIELDS] for j in judgments]]
                    for k in sorted(panel)]
            obj = dict(backbone=WRITER, method=method, judges=JUDGES, fields=FIELDS, roster=lock, rows=rows)
            (opts.save / ("ds_full_"+method+".json")).write_text(json.dumps(obj, separators=(",",":"))+"\n",
                                                                encoding="utf8")


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("private", type=Path)
    mode = p.add_mutually_exclusive_group()
    mode.add_argument("--live", action="store_true")
    mode.add_argument("--replay", action="store_true")
    mode.add_argument("--prefill", action="store_true", help="Materialize only fully cached generations offline")
    p.add_argument("--save", type=Path)
    p.add_argument("--stream-ds", action="store_true", help="Stream new DeepSeek calls to avoid idle timeouts")
    p.add_argument("--ramp", action="store_true", help="Admit one live call and grow on successful answers")
    p.add_argument("--methods", choices=["QAMC","RP-Reasoner","Des2Gen","MemAdapter","MemGate"],
                   nargs="+", default=["QAMC"])
    o = p.parse_args()
    if o.save and not o.replay:
        p.error("Only an offline replay can export scores")
    main(o)
