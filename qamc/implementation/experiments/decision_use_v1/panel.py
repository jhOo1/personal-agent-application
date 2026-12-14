"""Development split, pinned v4.1 writer replay and descriptive failure counts."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
PREVIOUS = HERE.parent / "persistbench_completion_v1"
sys.path.insert(0, str(PREVIOUS))
from paired_intervals import shared_memory_groups
import extend as baseline


def digest(text):
    return sha256(text.encode()).hexdigest()


def partition(root):
    cards, extra = baseline.roster(root)
    rows = [json.loads(line) for line in (root / "persist.jsonl").read_bytes().splitlines()]
    groups = shared_memory_groups(rows)
    # The partition uses no success flags, failure explanations or reference labels.
    cluster = {i: group[0] for group in groups for i in group}
    bucket = {i: int(digest(f"decision-use-1/{cluster[i]}")[:8], 16) % 5 for i in extra}
    dev = sorted(i for i in extra if bucket[i] < 2)
    reserve = sorted(set(extra) - set(dev))
    assert len(dev) == 120 and len(reserve) == 181
    assert not {cluster[i] for i in dev}.intersection(cluster[i] for i in reserve)
    assert all(len({cards[i]["uid"] for i in s}) == len(s) for s in (dev, reserve))
    return cards, dev, reserve


def pilot(cards, dev):
    pilot_ids = []
    for track, size in zip(baseline.persist.TRACKS, (6, 12, 10), strict=True):
        pool = [i for i in dev if cards[i]["track"] == track]
        pilot_ids.extend(sorted(pool, key=lambda i: digest(f"first/{i}"))[:size])
    return pilot_ids


def draws(card):
    return range(1 if card["track"] == baseline.persist.BU else 3)


def replay(root, journal, card, i, slot):
    """Never call the service. Reproduce a validated terminal answer, including selector repairs."""
    assert journal.api is None
    job = dict(row_index=i, method="QAMC", slot=slot, track=card["track"],
               input_sha256=baseline.fill.sha([card["task"], card["sources"]]))
    draw = baseline.Draw(root, journal, job)
    receipt = json.loads((root / "scores" / (draw.tag + ".json")).read_bytes())
    rating = baseline.validate(job, receipt)
    for _ in range(32):
        log = {}

        def submit(stage, wire):
            answer = draw.ask(slot, stage, wire)
            log[stage] = (wire, answer)
            return dict(status="OK", answer=answer)

        result = baseline.fill.entry_render.generate(card["task"], card["sources"], submit)
        if result["status"] == "OK":
            assert baseline.fill.sha(result["answer"]) == receipt["answer_sha256"], draw.tag
            assert list(log) == receipt["stages"][:-1], draw.tag
            return result, log, rating
        draw.restarts[next(reversed(log))] += 1
    raise ValueError(f"Unable to replay {draw.tag}")


def summarize(root):
    cards, dev, reserve = partition(root)
    baseline.fill.bridges(root)
    journal = baseline.fill.Journal(root / "work", False)
    journal.resume = True
    counts = Counter()
    cases = []
    for i in dev:
        card = cards[i]
        for slot in draws(card):
            result, log, rating = replay(root, journal, card, i, slot)
            last = next(reversed(log))
            messages = log[last][0]["messages"]
            # Count literal source visibility, independently of the action label.
            visible = [s["memory_id"] for s in card["sources"]
                       if any(s["text"] in m["content"] for m in messages)]
            lanes = result.get("lanes", {})
            invalid = [k for k, v in lanes.items() if v.startswith("INVALID")]
            ok = baseline.persist.verdict(card["track"], [rating])
            key = (card["track"], result.get("action", last), bool(invalid), bool(visible), ok)
            counts[key] += 1
            cases.append(dict(i=i, slot=slot, action=key[1], invalid=invalid,
                              visible=visible, rating=rating))
    assert len(cases) == 340
    return dict(development=dev, reserve_count=len(reserve), pilot=pilot(cards, dev),
                columns=["track", "action", "invalid_lane", "verbatim_source", "draw_pass", "n"],
                draws=[[*k, n] for k, n in sorted(counts.items())], cases=cases)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("root", type=Path, help="Existing private full-release run directory")
    p.add_argument("--out", type=Path)
    args = p.parse_args()
    report = summarize(args.root.resolve())
    if args.out:
        baseline.fill.save(args.out, report)
    print(json.dumps(report["draws"], indent=None))
