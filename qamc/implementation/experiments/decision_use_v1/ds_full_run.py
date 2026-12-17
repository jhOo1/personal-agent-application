"""RPEval. Recompute all generative decisions with DeepSeek. Preserve the two judges."""
from argparse import ArgumentParser
from collections import Counter
from pathlib import Path
from unittest.mock import patch
import json

from ds_writer_inputs import configure
from ds_writer_run import JUDGES, WRITER, NAME as TRANSFER
from rp_gate_run import Checked, NAME as RP
from ma_transfer_run import NAME as MA

NAME = "ds-full-rpeval-1"
FIELDS = ("Micro", "Macro", "Judge", "FB", "UPB", "RII", "LF", "VG")
TRANSIENT = {"HTTP 500", "HTTP 502", "HTTP 503", "HTTP 504", "TimeoutError",
             "ConnectionResetError", "RemoteDisconnected", "Empty answer", "Invalid chat response"}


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
    sha, queue = b.fill.sha, notes.r.queue
    shared = None

    def dispatch(folder, *, rpm, per_key):
        nonlocal shared
        if shared is None:
            client_type = notes.Shared
            if opts.stream_ds:
                from ds_full_transport import streaming
                client_type = streaming(client_type, WRITER)
            shared = client_type(folder, rpm=18, per_key=15)
            shared.timeout = 420
        return shared

    def stage(part, model, inputs, fn):
        history = Checked(local_client(args.out), model)
        def execute(client, key):
            tagged = Tagged(client, history, model, key, method)
            out = fn(tagged, key)
            return dict(out, model=model, trace=tagged.trace)
        def offline(options, name, jobs, verify):
            from paired_jobs import FINGERPRINT
            folder = options.out / name
            expected = dict(policy=FINGERPRINT, jobs=jobs)
            assert json.loads((folder / "manifest.json").read_bytes()) == expected
            assert {p.stem for p in folder.glob("*.json")} == set(jobs) | {"manifest"}
            client = local_client(options.out)
            for key, digest in jobs.items():
                record = json.loads((folder / (key+".json")).read_bytes())
                assert record == dict(policy=FINGERPRINT, input=digest, **verify(client, key)), key
        with patch.object(queue.b, "Dispatch", dispatch), patch.object(queue, "NAME", NAME), \
                patch.object(queue, "LOCK", lock), \
                patch.object(queue, "run_jobs", offline if args.replay else queue.run_jobs):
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
        if not (args.live or args.replay):
            print("Offline: cases", len(jobs), "positions", sum(v[1] for v in clusters.values()))
            continue
        texts = stage(method+"-write", WRITER, jobs, generate)
        print("Routes", Counter(r["route"] for r in texts.values()),
              "identical DS calls reused", sum(t[-1] for r in texts.values() for t in r["trace"]), flush=True)
        judgments = []
        for model in JUDGES:
            def score(c, k):
                grades = grade_with_recovery(panel[k][2], texts[k]["text"], args.assets, c)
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
    p.add_argument("--save", type=Path)
    p.add_argument("--stream-ds", action="store_true", help="Stream new DeepSeek calls to avoid idle timeouts")
    p.add_argument("--methods", choices=["QAMC","RP-Reasoner","Des2Gen","MemAdapter","MemGate"],
                   nargs="+", default=["QAMC"])
    o = p.parse_args()
    if o.save and not o.replay:
        p.error("Only an offline replay can export scores")
    main(o)
