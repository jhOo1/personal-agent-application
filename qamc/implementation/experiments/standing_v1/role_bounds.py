"""Post hoc first-label sensitivity. Anonymous calculation or private read-only replay."""
import argparse
from collections import Counter
from contextlib import redirect_stdout, redirect_stderr
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import sys
from types import ModuleType, SimpleNamespace
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
DIGEST = "d8814a6f81ba6c61475be9ec268bb980f830ba077a7467743641a052819ce32f"
REJECTED = "Expected complete ABC permutation; no default"


def check(condition, reason):
    if not condition:
        raise ValueError(reason)


def read(path):
    return json.loads(path.read_bytes())


def first_labels(value, ids):
    """Validate an entire single-label field. Never construct the missing ranks."""
    if (not isinstance(value, dict) or set(value) != {"rankings"}
            or not isinstance(value["rankings"], list) or not ids or len(set(ids)) != len(ids)):
        return None
    found = {}
    for obj in value["rankings"]:
        if not isinstance(obj, dict) or set(obj) != {"memory_id", "order"}:
            return None
        mid, order = obj["memory_id"], obj["order"]
        if mid not in ids or mid in found or not isinstance(order, str):
            return None
        label = order.strip().upper()
        if label not in ("A", "B", "C"):
            return None
        found[mid] = label
    if set(found) != set(ids):
        return None
    return found


def records_key(arms, view):
    """The old non-Compiled requests all had empty uses and the same plan."""
    keys = {a["request"] for k, a in arms.items() if k != "compiled" and set(a["visible"]) == view}
    check(len(keys) <= 1, "Inconsistent records-only input")
    return next(iter(keys), None)


def cases(row, labels):
    """Return (group, pre-reader proposal, possible terminal writer aliases).

    Aliases refer only to the local request IDs in actions.json. None is a
    different input with unknown output. It never denotes an observed miss.
    """
    arms = row["arms"]
    old = set(arms["compiled"]["visible"])
    if labels is None:
        return "unchanged", old, {"original": (old, arms["compiled"]["request"], arms["records"]["request"])}
    check(len(labels) == row["n"] and set(labels) <= set("ABC"), "Malformed labels")
    if "C" not in labels:
        # With any B, grounding or expression, candidates is nonempty and
        # closes the packet. Otherwise there was no content to begin with.
        key = arms["empty"]["request"]
        return "no_C", old, {"EMPTY_NATIVE": (set(), key, key)}
    view = old | {i for i, role in enumerate(labels) if role in "BC"}
    # All old Compiled packets lacked this rejected influence field. Both
    # KEEP and CLOSE now carry it. CLOSE passes explicit empty uses, unlike
    # EMPTY_NATIVE, which passes {}. The Records condition removes all uses.
    branches = {"KEEP": (view, None, records_key(arms, view))}
    if arms["prior"]["visible"]:
        return "prior_open", view, branches
    branches["CLOSE"] = (set(), None, arms["empty"]["request"])
    return "needs_query_reader", view, branches


def _load(folder):
    data = [read(Path(folder) / (name + ".json")) for name in ("actions", "stages", "ranking", "singles")]
    raw = json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()
    check(sha256(raw).hexdigest() == DIGEST, "Unexpected source ledgers")
    out = []
    for row, trace, shape, labels in zip(*data, strict=True):
        check(not row["specialist"] and row["action"] == trace["action"], "General route required")
        check(trace["stages"] == ["ExtensionRoute", "PacketPreparation", "ExtensionPlan"][:len(trace["stages"])],
              "Unexpected original stage")
        if labels is not None:
            check(shape == REJECTED and trace["lanes"]["influence"] == "INVALID_GENERALIST_CONTRACT",
                  "Unsupported rejection")
        out.append((row, labels, *cases(row, labels)))
    check(len(out) == 200, "Unexpected sample")
    return out


def selection(target, view):
    return [len(view & target), len(view - target), int(view == target)]


def _totals(columns):
    return list(map(sum, zip(*columns, strict=True)))


def _summarize(items):
    old, proposed, minima, maxima = [], [], [], []
    totals = {k: Counter() for k in ("compiled", "records")}
    for row, _, _, before, choices in items:
        target = set(row["required"])
        arms = row["arms"]
        old.append(selection(target, set(arms["compiled"]["visible"])))
        proposed.append(selection(target, before))
        by_branch = [selection(target, view) for view, _, _ in choices.values()]
        minima.append(list(map(min, zip(*by_branch))))
        maxima.append(list(map(max, zip(*by_branch))))
        hits = {}
        for a in arms.values():
            check(a["request"] is not None and hits.setdefault(a["request"], a["hit"]) == a["hit"],
                  "Inconsistent original exact score")
        for index, (name, counts) in enumerate(totals.items(), 1):
            keys = {branch[index] for branch in choices.values()}
            fixed = len(keys) == 1 and None not in keys
            counts["fixed_existing"] += fixed
            counts["unchanged"] += fixed and arms[name]["request"] in keys
            counts["fixed_hits"] += hits[next(iter(keys))] if fixed else 0
            counts["lower"] += min(hits.get(k, 0) for k in keys)
            counts["upper"] += max(hits.get(k, int(row["gold_ok"])) for k in keys)
    return dict(n=len(items), applicable=sum(len(r["required"]) for r, *_ in items),
                original=_totals(old), proposal=_totals(proposed),
                transmitted_lower=_totals(minima), transmitted_upper=_totals(maxima),
                actions={k: dict(v) for k, v in totals.items()})


def report(folder=HERE):
    """Recompute from the four released anonymous ledgers, without private dependencies."""
    items = _load(folder)
    selected = [item for item in items if item[1] is not None]
    groups = {k: _summarize([item for item in selected if item[2] == k])
              for k in ("no_C", "prior_open", "needs_query_reader")}
    for decision in ("KEEP", "CLOSE"):
        conditional = [(row, labels, group, proposal, {decision: possible[decision]})
                       for row, labels, group, proposal, possible in selected
                       if group == "needs_query_reader"]
        groups["needs_query_reader"]["if_" + decision] = _summarize(conditional)["actions"]
    raw = _totals([selection(set(row["required"]), {i for i, v in enumerate(labels) if v in "BC"})
                   for row, labels, *_ in selected])
    return dict(columns=["applicable", "other", "exact_set"],
                fixed_selection=sum(len(item[-1]) == 1 for item in items), all=_summarize(items),
                singletons=_summarize(selected), raw_BC=raw, groups=groups)


def _closed_candidates(task, sources, packet, first):
    """General route uses the candidate list only as a boolean when no C exists."""
    uses = packet["uses"]
    check(not uses["influence"]["hard_gate_open"] and not uses["influence"]["positions"]
          and packet["task"] == task and "C" not in first.values(), "Inconsistent closed gate")
    visible = set(uses.get("grounding", [])) | set(uses.get("expression", {}))
    check([s for s in sources if s["memory_id"] in visible] == packet["history"], "Visibility mismatch")
    return bool(visible or "B" in first.values())


def _decision(s, readers, cache, row, log, branch, missing):
    """Use the real IPE. Where MLE was never requested, branch on its decision only."""
    original = readers.reader_decision

    def decide(first, public, inputs, ask):
        check(first == "IPE", "Wrong reader order")
        wire = s.ev.core.text_request(s.ev.PROMPTS["IPE"], inputs)
        check(s.key(wire) == log["stages"]["prior"], "Prior reader input changed")
        if row["arms"]["prior"]["visible"]:
            return original(first, public, inputs, ask)
        mle = s.ev.core.text_request(s.ev.PROMPTS["MLE"], inputs)
        check(_absent(s, cache, mle), "Query reader has an existing binding")
        missing.add(s.key(mle))
        return branch, "OK"
    return decide


def _absent(s, cache, wire):
    args = {k: v for k, v in wire.items() if k not in ("stream", "stream_options")}
    args["model"] = s.MODEL
    return not any((cache.folder / (s.ev.digest([args, n]) + ".json")).exists() for n in (0, 1))


def _preparation(s, ts, cache, example, log, trace, shape, labels):
    """Check the full field roster, including the six other rejected responses."""
    core = s.ev.core
    task, sources = s.ev.public(example)
    state = core.initial_state(tuple(trace["lanes"]))
    raw = None
    if state:
        wire = core.generalist_request(task, sources, state, 1, len(state))
        check(s.key(wire) == log["stages"]["controller-1"], "Wrong preparation request")
        raw = cache.wire(wire)
        receipt = dict(answer=raw, status="OK" if raw else "REQUEST_FAILED")
        state, statuses = core.updated_state(task, sources, state, receipt)
        check(statuses == trace["lanes"], "Unexpected field statuses")
    check(ts.influence_shape(raw, task, sources, trace["lanes"]) == shape, "Wrong field classification")
    packet, _ = core.generalist_packet(task, sources, None, state)
    check([sources.index(x) for x in packet["history"]] == log["visible"]["compiled"],
          "Original proposal differs from observed selection")
    if shape != REJECTED:
        check(labels is None, "Unrelated input changed")
        return None
    influence = core.parse_object(raw)["influence"]
    ids = [x["memory_id"] for x in sources]
    first = first_labels(influence, ids)
    check(("".join(first[i] for i in ids) if first else None) == labels, "Wrong single-label subset")
    return influence


def _replay_case(s, readers, cache, system, example, log, item, missing, influence):
    """Temporarily relax only this influence field and its closed-gate validation."""
    row, labels, _, proposal, alternatives = item
    core = s.ev.core
    current, original_wires = s.prepare(example, cache, system)
    check(current["writers"] == log["writers"], "Original writer mismatch")
    task, sources = s.ev.public(example)
    ids = [src["memory_id"] for src in sources]
    first = first_labels(influence, ids)
    check(first is not None and "".join(first[mid] for mid in ids) == labels, "Label binding mismatch")
    strict, candidates, assemble = core.rankings, core.candidates, core.generalist_packet
    checked = []

    def parse(public, value):
        if value == influence:
            check([m.memory_id for m in public.memories] == ids, "Source mismatch")
            return first.copy()
        return strict(public, value)

    def closed(t, src, packet, orders):
        if orders == first and "C" not in labels:
            return _closed_candidates(t, src, packet, first)
        return candidates(t, src, packet, orders)

    def observed(*args):
        packet, status = assemble(*args)
        view = {sources.index(src) for src in packet["history"]}
        check(view == proposal and packet["task"] == task, "Unverified proposal")
        check(packet["uses"]["influence"]["hard_gate_open"] == ("C" in labels), "Wrong first gate")
        checked.append(True)
        return packet, status

    keys = sorted(set(log["writers"].values()))
    for branch, (view, compiled, records) in alternatives.items():
        gate = _decision(s, readers, cache, row, log, branch, missing)
        with patch.object(core, "rankings", parse), patch.object(core, "candidates", closed), \
             patch.object(core, "generalist_packet", observed), patch.object(readers, "reader_decision", gate):
            trace, wires = s.prepare(example, cache, system)
        check(trace["action"] == branch and trace["visible"]["compiled"] == sorted(view),
              "Terminal decision mismatch")
        for arm, alias in (("compiled", compiled), ("records", records)):
            wire = wires[arm]
            if alias is None:
                check(s.key(wire) not in keys and _absent(s, cache, wire), "Unexpected matching input")
            else:
                check(s.key(wire) == keys[alias] and wire in original_wires.values(), "Input not identical")
    check(len(checked) == len(alternatives), "Missing proposal check")


def verify(root):
    """Run the private check in a dedicated read-only interpreter. Print no source material."""
    if not __debug__:
        raise ValueError("Assertions required")
    import sensitivity as sn
    sys.addaudithook(sn.guard)

    def disabled(*args, **kwargs):
        raise RuntimeError("Offline only")

    stub = ModuleType("qamc.ustc")
    stub.USTCClient = type("NoClient", (), {"__init__": disabled})
    stub.USTCError, stub.final_text = RuntimeError, disabled
    # UTF-8 byte length bounds the token count from above for the capacity test.
    tokens = SimpleNamespace(get_encoding=lambda name: SimpleNamespace(encode=lambda t: t.encode("utf8")))
    with patch.dict(sys.modules, {"qamc.ustc": stub, "tiktoken": tokens}):
        import sample_run as s
        import readers
        import extract_actions as extract
        import trace_standing as ts
        check(readers.core is s.ev.core, "Inconsistent core")
        sample = sn.data.cohort(root, "test")
        logs = read(root / "test/outputs.json")
        bindings = sn.verify_writers(root, sample, logs, s)
        items = _load(HERE)
        cache = sn.Receipts(root / "test/calls", s)
        system = sn.data.verified(root, sn.data.PROMPT).decode("utf8").strip() + "\n" + s.SUFFIX
        missing = set()
        traces, shapes = read(HERE / "stages.json"), read(HERE / "ranking.json")
        for raw, log, item, trace, shape in zip(sample, logs, items, traces, shapes, strict=True):
            row, labels, *_ = item
            result = extract.item(raw, log)
            for name, arm in result["arms"].items():
                check(all(row["arms"][name][k] == v for k, v in arm.items()), "Public score mismatch")
            check(all(row[k] == v for k, v in result.items() if k != "arms"), "Public metadata mismatch")
            example = sn.data.blinded(raw)
            influence = _preparation(s, ts, cache, example, log, trace, shape, labels)
            if labels is not None:
                _replay_case(s, readers, cache, system, example, log, item, missing, influence)
        check(len(missing) == 47, "Unexpected query-reader count")
        return dict(original=bindings, missing_query_readers=len(missing))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify", type=Path, metavar="ROOT")
    args = parser.parse_args()
    result = report()
    if args.verify:
        try:
            with redirect_stdout(StringIO()), redirect_stderr(StringIO()):
                result["receipt_replay"] = verify(args.verify.resolve())
        except Exception as exc:
            raise SystemExit(f"Private replay failed ({type(exc).__name__})") from None
    print(json.dumps(result, indent=2))
