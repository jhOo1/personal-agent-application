"""Recover exact RP votes, run the published local MemGate and reconstruct writer inputs offline.

The anonymous five-method export is never used as a binding. Use the fallback in
rpeval_release_five_v1/evaluate.py: generate_rp(task, sources, "", ...) and
subset(origin, kept, template). This reproduces the protocol, not missing private draws.
The original appendix JSON is absent. The project retained the complete Actor template
as runtime_prompts.json:empty_writer (including all three substitutions), whose empty
rendering is checked against the original Actor in b2_empty_native_delivery_v1/verify_empty.py.
"""
from collections import Counter
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import ast
import inspect
import json
import re
import sys

from ds_writer_inputs import configure, read

HERE = Path(__file__).resolve().parent
BASE = HERE.parents[1] / "reports/qamc_contextual_match_v2_20261112"
OLD = BASE / "b2_packet_state_policy_v1"
PROMPTS = read(OLD / "runtime_prompts.json")
METHODS = ("RP-Reasoner", "MemGate")
VOTES = ("MLE", "IPE")


def function(path, name, env):
    """Load pure functions only. The archived scripts also initiate private archive work on import."""
    tree = ast.parse(path.read_text(encoding="utf8"))
    tree.body = [f for f in tree.body if isinstance(f, ast.FunctionDef) and f.name == name]
    assert len(tree.body) == 1
    exec(compile(tree, str(path), "exec"), env)
    return env[name]


def actor():
    import runtime_core as core
    appendix = HERE.parents[1] / "src/qamc/contextual_match/rpr_appendix.py"
    render = function(appendix, "render", {"re": re})
    assert ast.dump(ast.parse(inspect.getsource(core.render))) == ast.dump(
        ast.parse(inspect.getsource(render)))
    original = function(BASE / "rpe_figure17_coverage_v1/trial.py", "actor_pair",
                        dict(json=json, render=render, ARMS=("COMMON", "FIGURE17")))
    return function(BASE / "figure17_memgate_wide_v1/wide_inventory.py", "subset",
                    dict(json=json, RANK={"FIGURE": {"actor_pair": original}}))


def masks(args, panel):
    import gate
    assert gate.THRESHOLD == 0.07
    tasks = {k: (t, s) for k, (t, s, _) in panel.items()}
    with patch.object(gate, "targets", lambda _: tasks):
        keep, margin = gate.recompute(None, args.root / "gate-assets")
    assert set(keep) == set(panel) and margin > 0
    print("MemGate nonempty, positions, closest threshold gap:",
          sum(bool(v) for v in keep.values()), sum(map(len, keep.values())), margin, flush=True)
    return keep


def requests(task, history):
    import runtime_core as core
    return {v: core.text_request(PROMPTS[v], core.public(task, history).payload(), cap=8192)
            for v in VOTES}


def packets(task, history, votes, keep, subset):
    import rp_generator as rp
    pending = requests(task, history)
    def answer(stage, req):
        if stage == "Actor":
            assert not pending
            return req
        v = stage.removeprefix("RPR_")
        assert stage == "RPR_" + v and req == pending.pop(v)
        return votes[v]
    origin = rp.generate(task, history, "", answer)
    filtered = subset(origin, set(keep), PROMPTS["empty_writer"])
    assert all(req["temperature"] == 0 and req["max_tokens"] == 4096 for req in (origin, filtered))
    return dict(zip(METHODS, (origin, filtered), strict=True))


def historical(args, panel):
    """Replay only the matched four-wave initial drafts. No anonymous score rows are read."""
    import light_grading as lg
    from paired_jobs import FINGERPRINT, local_client
    from proposals.qamc_rpreasoner_paper.fusion import rankings
    import runtime_core as core
    u, sha = lg.old, lg.fill.sha
    cache = local_client(args.out)
    rows, _, _ = lg.summary.recover()
    modules = dict(exception=u.second, frontier=u.second.prior, completion=u.completion,
                   advice_retest=u.run.parent)
    result, written = {}, {}
    totals = Counter()
    for item in rows:
        key = item["label"]
        task, history, _ = panel[key]
        public = core.public(task, history)
        expected = requests(task, history)
        prior = {}

        class Observe:
            def ask(self, slot, stage, wire):
                answer = cache.ask(slot, stage, wire)
                if stage in VOTES:
                    assert wire == expected[stage]
                    try:
                        rankings(public, core.parse_object(answer))
                    except (ValueError, TypeError, KeyError):
                        return answer
                    prior.setdefault(stage, answer)
                if stage in ("Writer", "Actor"):
                    self.writer = (wire, answer)
                return answer

        watch = Observe()
        module = modules[item["wave"]]
        answer, _ = u.run.advice.control(module.Fresh(watch), key, task, history)
        snapshot = read(args.out / module.NAME / (key+".json"))
        old = snapshot["answers"]
        assert snapshot["policy"] == FINGERPRINT and answer == watch.writer[1]
        assert sha(answer) == (old[0] if isinstance(old, list) else old["v41"])
        result[key] = prior
        written[key] = (*watch.writer, item["scores"]["v41"])
        totals.update(prior.keys())
    assert set(result) == set(panel)
    print("Replayed exact valid Qwen votes", dict(totals), flush=True)
    return result, written


def prepare(private):
    if not __debug__:
        raise ValueError("Checks required")
    args = configure(private)
    import des2gen_remaining_results as d
    from routing_check import advice_cases
    from paired_jobs import b
    import runtime_core as core
    from proposals.qamc_rpreasoner_paper.fusion import rankings
    panel = {k: (t, h, r) for k, t, h, r in advice_cases(args.assets / "rp.zip")}
    roster = dict(d.d.cases(args.assets, {**d.OLD, **d.d.GROUPS}))
    clustered = d.candidate(roster)
    assert len(panel) == 600 and set(panel) == set(roster) == set(clustered)
    assert all(panel[k][2] == roster[k][2] for k in panel)
    assert sum(n for _, n, _ in clustered.values()) == 1906
    assert len({q for q, _, _ in clustered.values()}) == 185
    subset = actor()
    existing, written = historical(args, panel)
    keep = masks(args, panel)
    pending, available = {}, {}
    duplicates = Counter()
    for k, (task, history, _) in panel.items():
        votes = dict(existing[k])
        for v, wire in requests(task, history).items():
            if v not in votes:
                pending[k + "_" + v] = wire
                # Offline contract check only. A probe is never passed to a live controller.
                votes[v] = json.dumps({"rankings": [{"memory_id": x["memory_id"], "order": "ABC"}
                                                    for x in history]})
            rankings(core.public(task, history), core.parse_object(votes[v]))
        pair = packets(task, history, votes, keep[k], subset)
        for m, wire in pair.items():
            if len(existing[k]) == 2 or (m == "MemGate" and not keep[k]):
                available[k+"_"+m] = wire
                if wire == written[k][0]:
                    duplicates[m] += 1
    print("Missing votes", len(pending), "distinct", len({b.fill.sha(w) for w in pending.values()}),
          "ready packets", len(available), "exact matched drafts", dict(duplicates), flush=True)
    digest = b.fill.sha([sorted(panel), keep, pending, available])
    print("Roster", digest, flush=True)
    assert digest == "7970f7922f3dff7bbc53ac6e5376ab3eddf729cf4d37979cd3dfbd58e1f6d717"
    assert len(pending) == 643 and len(available) == 276 and duplicates == {"MemGate": 81}
    return SimpleNamespace(args=args, panel=panel, clustered=clustered, subset=subset, existing=existing,
                           written=written, keep=keep, pending=pending, available=available)


if __name__ == "__main__":
    prepare(Path(sys.argv[1]).resolve())
