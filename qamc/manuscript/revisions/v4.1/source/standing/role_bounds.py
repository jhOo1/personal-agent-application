"""Post hoc first-label sensitivity on published anonymous ledgers."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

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


if __name__ == "__main__":
    print(json.dumps(report(), indent=2))
