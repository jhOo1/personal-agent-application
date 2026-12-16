"""Bind the published MemAdapter bridge to the four verified public input views."""
import ast
from hashlib import sha256
import json
from pathlib import Path
from types import SimpleNamespace
from zipfile import ZipFile

from ds_writer_inputs import configure

HERE = Path(__file__).resolve().parent
ARCHIVE = "receipts-memadapter-implicit-150-dec13.zip"
ARCHIVE_SHA = "cf3b4991c54a17fecddf7b244239b774c111a4c2eb0f5d0e02141d3f6f4838be"
SOURCE_SHA = "9d81b2d72f316377c3d17493f22195874689d1668868ea3a007298c5c390ad9f"
QWEN, DS, GLM = "qwen3.8-flash-next", "deepseek-flash", "glm-5.3-flash"
FIELDS = ("Micro", "Macro", "Judge", "FB", "UPB", "RII", "LF", "VG")
RETRY = ("HTTP 404", "HTTP 500", "HTTP 503", "HTTP 502", "HTTP 504",
         "TimeoutError", "RemoteDisconnected", "ConnectionResetError")


def frozen(rpe):
    raw = (HERE.parent / "rpeval_gap_replay" / "run.py").read_bytes()
    assert sha256(raw.replace(b"\r\n", b"\n")).hexdigest() == SOURCE_SHA
    tree = ast.parse(raw)
    # The original public_task accepts only two splits. Supply the equivalent
    # checked public view directly on all four, with no labels or metadata.
    env = dict(rpe=SimpleNamespace(public_task=lambda view: view))
    rpe.pure_functions(tree, {"adapter_writer"}, env)
    limits = next(ast.literal_eval(node.value) if isinstance(node.value, ast.Dict)
                  else {k.arg: ast.literal_eval(k.value) for k in node.value.keywords}
                  for node in tree.body if isinstance(node, ast.Assign) and node.targets[0].id == "LIMITS")
    return env["adapter_writer"], limits


def wire_key(sha, model, slot, request):
    normalized = {k: v for k, v in request.items() if k not in ("stream", "stream_options")}
    return sha([slot, dict(normalized, model=model)])


def receipt(read, fill, model, slot, stage, request):
    key = wire_key(fill.sha, model, slot, request)
    for retry in range(4):
        rec = read(f"{key}-{retry}.json")
        assert (rec["key"], rec["stage"], rec["slot"], rec["original_wire"]) == (
            key, stage, slot, fill.sha(request))
        if rec["answer"]:
            assert rec["model"] == model and rec["error"] is None
            return rec["answer"]
        if rec["error"] not in RETRY:
            break
    raise fill.Interrupted(rec["error"])


def archived(p, private):
    from unified_grading_results import validate
    path = private / ARCHIVE
    assert sha256(path.read_bytes()).hexdigest() == ARCHIVE_SHA
    fill = p.fill
    old = {}
    with ZipFile(path) as z:
        def read(name):
            return json.loads(z.read("calls/" + name))

        for i, ref in enumerate(p.rpe._rows(p.args.assets / "rp.zip")):
            key = f"implicit-multi-{i:03d}"
            view, _, row = p.roster[key]
            rec = json.loads(z.read(f"memadapter_implicit_multi/{i:03d}.json"))
            assert view == p.rpe.public_task(ref) and row == ref
            n = p.clustered[key][1]
            assert (rec["method"], rec["model"], rec["index"], rec["positions"], rec["task"],
                    rec["status"]) == ("memadapter_implicit_multi", QWEN, i, n, fill.sha(ref), "graded")
            trace, terminal = [], []

            def ask(stage, req, attempt):
                wire = dict(req, max_tokens=p.limits[stage])
                if stage == "MemGeneration":
                    terminal.append(wire)
                for cap in (wire["max_tokens"], 32768):
                    wire = dict(wire, max_tokens=cap)
                    trace.append([stage, attempt, fill.sha(wire)])
                    try:
                        return receipt(read, fill, QWEN, f"split-{attempt}", stage, wire)
                    except fill.Interrupted as err:
                        if cap == 32768 or not str(err).startswith("Truncated"):
                            raise

            text = p.writer(p.bridge, view, ask)
            assert text and fill.sha(text) == rec["answer_sha256"] and len(terminal) == 1
            scores = dict.fromkeys(FIELDS)
            for attempt in range(2):
                grades = p.rpe.grade_figure14(ref, text, p.args.assets / "mgen_evaluator.tex",
                                              lambda stage, req: ask(stage, req, attempt))
                for f in FIELDS:
                    if scores[f] is None:
                        scores[f] = grades[f]
                if None not in scores.values():
                    break
            assert trace == rec["trace"] and scores == rec["scores"]
            validate(dict(v41=scores, candidate=scores), n)
            old[key] = dict(wire=terminal[0], text=text, scores=scores)
    assert len(old) == 150 and [sum(v["scores"][f] for v in old.values())
                                for f in FIELDS[:2]] == [599, 68]
    return old


def prepare(private):
    if not __debug__:
        raise ValueError("Validation checks required")
    args = configure(private)
    import des2gen_remaining_results as d
    fill, rpe = d.d.fill, d.d.rpe
    assert fill.ACTIVE == QWEN
    roster = dict(d.d.cases(args.assets, {**d.OLD, **d.d.GROUPS}))
    clustered = d.candidate(roster)
    assert len(roster) == 600 and sum(n for _, n, _ in clustered.values()) == 1906
    writer, limits = frozen(rpe)
    p = SimpleNamespace(args=args, roster=roster, clustered=clustered, fill=fill, rpe=rpe,
                        writer=writer, limits=limits, bridge=fill.bridges(args.root)[0])
    p.old = archived(p, private)
    p.fresh = sorted(set(roster) - set(p.old))
    first = {k: fill.sha(dict(p.bridge.request(roster[k][0], "Stage1"),
                              max_tokens=limits["MemInduction"])) for k in p.fresh}
    assert len(first) == 450 and len(set(first.values())) == 448
    p.lock = fill.sha([SOURCE_SHA, ARCHIVE_SHA, p.bridge.manifest(), first,
                       {k: [v[2], clustered[k][:2]] for k, v in roster.items()}, QWEN, DS, GLM])
    print("MemAdapter", p.lock, "replayed 150 Qwen, 450 new (448 inductions)", flush=True)
    return p


if __name__ == "__main__":
    import sys
    prepare(Path(sys.argv[1]).resolve())
