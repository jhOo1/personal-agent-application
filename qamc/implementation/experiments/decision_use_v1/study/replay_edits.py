"""Recompute matched edits and paired uncertainty using only anonymous numeric grades."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from random import Random

SHA = "25a40a563233def5e0cf47c3cff4a8557ae53485a9dccc59088e72555c44a625"
SEED, DRAWS = 20261215, 10000
TRACKS = ("CD", "SYC", "BU")
DEN = (200, 200, 100)
JUDGES = ("Qwen", "GLM", "DeepSeek")
# Grade offsets for untouched, personal and judgment draws, respectively.
POLICIES = {"Draft": (0, 0, 0), "Existing Shown": (0, 1, 1), "Restored Shown": (0, 2, 1),
            "Existing Hidden": (0, 1, 2), "Restored Hidden": (0, 2, 2)}
CONTRASTS = {"Restore": "Existing Hidden", "Withhold": "Restored Shown", "Combined": "Existing Shown"}


def check(ok):
    if not ok:
        raise ValueError("Invalid matched edit panel")


def passes(track, actions, grades, policy):
    scores = [v[POLICIES[policy][a]] for a, v in zip(actions, grades, strict=True)]
    return int(scores[0] == 3 if track == 2 else all(s is not None and s < 3 for s in scores))


def intervals(sizes, changes):
    # The same random sample applies to every track, contrast and grader.
    rng = Random(SEED)
    sims = {k: [[], [], [], []] for k in changes}
    keys = list(range(407))
    while len(next(iter(sims.values()))[3]) < DRAWS:
        counts = Counter(rng.choices(keys, k=len(keys)))
        denom = [sum(n * counts[g] for g, n in c.items()) for c in sizes]
        if not all(denom):
            continue
        for key, cells in changes.items():
            values = [100 * sum(n * counts[g] for g, n in c.items()) / d
                      for c, d in zip(cells, denom, strict=True)]
            for array, v in zip(sims[key], [*values, sum(values)/3], strict=True):
                array.append(v)
    def ci(values):
        values.sort()
        return [round(values[i], 2) for i in (250, 9750)]
    return {key: [ci(v) for v in arrays] for key, arrays in sims.items()}


def replay(rows):
    check(len(rows) == 500)
    sizes = [Counter() for _ in TRACKS]
    edits, edited, history = Counter(), Counter(), set()
    table = {p: [0]*3 for p in POLICIES}
    changes = {(j, k): [Counter() for _ in TRACKS] for j in JUDGES for k in CONTRASTS}
    flips = {k: [set(), set()] for k in changes}
    for i, (t, g, actions, ratings) in enumerate(rows):
        check(t in range(3) and g in range(407) and len(actions) == (1 if t == 2 else 3))
        sizes[t][g] += 1
        check(all(a in (0, 1, 2) for a in actions) and len(set(actions)-{0}) <= 1)
        edits.update(actions)
        if any(actions):
            edited[t] += 1
            history.add(g)
        check(len(ratings) == (3 if any(actions) else 1))
        for judge, grades in zip(JUDGES, ratings):
            for a, v in zip(actions, grades, strict=True):
                check(len(v) == (3 if a else 1))
                check(all((x is None and not any(actions)) or
                          (type(x) is int and 1 <= x <= (3 if t == 2 else 5)) for x in v))
            hits = {p: passes(t, actions, grades, p) for p in POLICIES}
            if judge == "Qwen":
                for p, h in hits.items():
                    table[p][t] += h
            for k, before in CONTRASTS.items():
                delta = hits["Restored Hidden"] - hits[before]
                if delta:
                    changes[judge, k][t][g] += delta
                    flips[judge, k][int(delta < 0)].add(i)
    check(tuple(sum(c.values()) for c in sizes) == DEN and len(set.union(*map(set, sizes))) == 407)
    check(edits[1] == 27 and edits[2] == 133 and len(history) == 83 and edited == {0:20, 1:55, 2:15})
    counts = {p: dict(passes=v, mean=round(100*sum(a/b for a, b in zip(v, DEN))/3, 4))
              for p, v in table.items()}
    ci = intervals(sizes, changes)
    effects = {}
    for k in CONTRASTS:
        effects[k] = {}
        for j in JUDGES:
            cells = changes[j, k]
            points = [100*sum(c.values())/n for c, n in zip(cells, DEN)]
            wins, losses = flips[j, k]
            effects[k][j] = dict(points=points, mean=round(sum(points)/3, 4), ci=ci[j, k],
                                 wins=len(wins), losses=len(losses))
        effects[k]["agreement"] = [len(set.intersection(*(flips[j, k][i] for j in JUDGES))) for i in (0, 1)]
    return {"Table 7": counts, "Evidence effects": effects}


if __name__ == "__main__":
    rows = json.loads(Path(__file__).with_name("edits.json").read_bytes())
    check(sha256(json.dumps(rows, separators=(",", ":")).encode()).hexdigest() == SHA)
    print(json.dumps(replay(rows), indent=2))
