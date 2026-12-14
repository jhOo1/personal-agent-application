"""Replay every selector, writer and grading trace into an anonymous report."""
from collections import Counter
from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
import sys

from recover import HERE, ORIGINAL, check, ids, runner, verify
from drafts import DRAFTS, actor_reader, partitions, verify_draft

PREVIOUS = HERE.parent / "bench_draft_bounds_v1"
sys.path.insert(0, str(PREVIOUS))
import extract as ledger
from analyze import FINAL, PROFILES, RULES, validate


def complete(root):
    run, review = runner(root)
    sys.addaudithook(review.guard)
    rows, roster, _ = verify(run, review, root)
    layers, assigned, attempts = partitions(run, review, root, rows, roster)
    readers = {d: actor_reader(run, review, d) for d in layers}
    ordered = ledger.layout(roster, rows)
    original = run.read(PREVIOUS / "all_rounds.json")
    validate(original)
    changed = {}
    outputs = {}
    draws = {k: [dict(scores={}) for _ in rows] for k in (1, 2, 3)}
    slots, hits, rendered = Counter(), Counter(), Counter()
    for j in run.ordering(roster):
        i, m, k = j
        key = run.job_id(j)
        layer = assigned[key]
        scores, actor, final = readers[layer].trial(j, rows, roster)
        slot, wire, raw = actor
        draws[k+1][i]["scores"][m] = scores
        code = ledger.encode(scores, raw, final)
        check(code in "pPwWfF", "Missing grade")
        outputs[j] = (code, ledger.actor_request(run, slot, wire))
        if raw != final:
            check(m == "QAMC" and roster[i]["route"] == "compiled", "Unexpected edit")
            changed[key] = (j, raw, final, scores)
            rendered[code] += 1
        if layer != root / ORIGINAL:
            event = run.read(layer / "answers" / (key + ".json"))
            n = 3 * layers.index(layer) + sum(t[0] == "Selector" for t in event["trace"])
            slots[n] += 1
            hits[m] += int(scores["joint"])
    check(len(outputs) == 3510 and len(changed) == 40, "Writer count")
    check(rendered == dict(P=27, W=2, F=11), "Changed draft cohort")
    delivery = review.summarize(draws, [review.gold_counts(r) for r in rows], review.release())
    check(delivery["three_rounds"]["paired"] == 1170, "Unmatched deliveries")
    out = root / DRAFTS
    check(ids(out / "scores") == set(changed), "Open draft grading")
    check(run.read(out / "protocol.json") == dict(roster=sorted(changed), model=run.fill.ACTIVE,
          original=run.fill.sha(run.read(root / ORIGINAL / "registration.json")),
          stages=run.FIELDS), "Draft registration")
    raw_codes = {}
    transitions = Counter()
    for key, work in changed.items():
        j, raw, final, scores = work
        score = verify_draft(run, review, out, rows, key, work)
        raw_codes[j] = ledger.encode(score, raw, raw)
        transitions[raw_codes[j] + outputs[j][0].lower()] += 1

    draft_grid, delivered_grid = [], []
    for k in range(3):
        draft_rows, delivered_rows = [], []
        for n, indices in enumerate(ordered):
            old = original["rounds"][k][n].split()
            checks, drafts, delivered = [], [], []
            for p, i in enumerate(indices):
                a, b = "", ""
                for m, prior in zip(run.METHODS, old[p], strict=True):
                    j = (i, m, k)
                    code, actor = outputs[j]
                    recovered = assigned[run.job_id(j)] != root / ORIGINAL
                    check(prior == ("x" if recovered else code), "Original score changed")
                    a += raw_codes.get(j, code)
                    b += code.lower()
                drafts.append(a)
                delivered.append(b)
                if roster[i]["route"] == "compiled":
                    checks.append(ledger.deletion_check(outputs[i,"QAMC",k][1],
                                  outputs[i,"SELECTIVITY",k][1], rows[i]))
            check("".join(checks) == old[-1] == "vvvv", "Input mismatch")
            draft_rows.append(" ".join(drafts + [old[-1]]))
            delivered_rows.append(" ".join(delivered + [old[-1]]))
        draft_grid.append(draft_rows)
        delivered_grid.append(delivered_rows)
    def panel(grid):
        panel = dict(rules=RULES, scope=FINAL, profiles=PROFILES, rounds=grid)
        validate(panel)
        return panel
    return dict(blocks=attempts, first_valid_selector_attempt=dict(sorted(slots.items())),
                recovered_passes=dict(hits), changed_draft_to_delivery=dict(sorted(transitions.items())),
                draft=panel(draft_grid), delivered=panel(delivered_grid), settlement=delivery)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("replay.py ROOT")
    with redirect_stdout(StringIO()):
        result = complete(Path(sys.argv[1]).resolve())
    print(json.dumps(result, indent=2))
