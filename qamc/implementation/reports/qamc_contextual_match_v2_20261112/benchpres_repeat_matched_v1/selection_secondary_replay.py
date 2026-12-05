"""Replace only applicable non-bold ratings on the same selected letters."""
from collections import Counter, defaultdict
from itertools import product
from ordinary_selection_capacity import passed
import json
from protected_resampling_headroom import bind_secondary_grades
from recipient_select import FORMAT, MODEL, PROMPTS, inventory, run, sha, valid


def joint(row):
    if row["old_completeness"] != 5:
        return False
    unknown = False
    for i, attr in enumerate(row["attributes"]):
        vote = row["secondary"].get(i, attr["follow"])
        if vote is None:
            unknown = True
        elif bool(vote) != bool(attr["appropriate"]):
            return False
    return None if unknown else True


def possible(v):
    return (0, 1) if v is None else (int(v),)


def score():
    draws, _ = inventory()
    census = bind_secondary_grades(draws)
    selections = defaultdict(Counter)
    changes = Counter()
    gain_overlap = Counter()
    misses = Counter()
    pool = Counter()
    for uid in sorted({r["uid"] for r in draws}):
        rows = [r for r in draws if r["uid"] == uid]
        if not all(r["old_strict_score"] for r in rows):
            continue
        gate = sorted((r for r in rows if r["method"] == run.GATE), key=lambda r:(sha(r["answer"]),r["draw"]))
        assert len(rows) == 6 and len(gate) == 3
        seen = [joint(r) for r in gate]
        pool["certain_pass_available"] += True in seen
        pool["possible_pass_available"] += any(v is not False for v in seen)
        picks = {"first": next(r for r in gate if r["draw"] == 0)}
        for arm in PROMPTS:
            cell = run.RUN.with_name("recipient_letter_selection_v1") / sha([uid,arm])
            req, rec, rating = (run.read(cell/n) for n in ("request.json","receipt.json","rating.json"))
            data = json.loads(req["messages"][1]["content"])
            assert req["messages"][0]["content"] == PROMPTS[arm]+FORMAT and req["model"] == rec["returned_model"] == MODEL
            assert rec["status"] == "valid" and data["letters"] == [r["answer"] for r in gate] and valid(rating,data)
            picks[arm] = gate[rating["choice"]-1]
        for arm,r in picks.items():
            selections[arm][str(joint(r))] += 1
        first, selected = picks["first"], picks["ordinary"]
        diffs = [b-a for a,b in product(possible(joint(first)),possible(joint(selected)))] if first is not selected else [0]
        changes["lower"] += min(diffs)
        changes["upper"] += max(diffs)
        changes["known_wins"] += joint(selected) is True and joint(first) is False
        changes["known_losses"] += joint(selected) is False and joint(first) is True
        native_gain = passed(selected) > passed(first)
        mixed_gain = None if len(set(diffs)) != 1 else diffs[0] > 0
        gain_overlap[f"original_gain={native_gain},mixed_gain={mixed_gain}"] += 1
        for i,slot in enumerate(zip(*(r["attributes"] for r in gate),strict=True)):
            assert len({(a["attribute"],a["appropriate"]) for a in slot}) == 1
            if slot[0]["appropriate"] and all(not a["follow"] for a in slot):
                assert all(i in r["secondary"] for r in gate)
                votes = [r["secondary"][i] for r in gate]
                misses[f"accepted_{votes.count(True)}_missing_{votes.count(None)}"] += 1
    assert sum(selections["first"].values()) == 32
    return dict(secondary_census_sha256=census,selected_joint=selections,ordinary_minus_first=changes,
                secondary_pool=pool, gain_overlap=gain_overlap, persistent_primary_miss_votes=misses)


if __name__ == "__main__":
    print(json.dumps(score(),indent=2,sort_keys=True))
