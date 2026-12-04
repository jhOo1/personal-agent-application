"""Prepare four separate private reviewer packets on exposed development inputs only."""
import argparse
from collections import defaultdict
from hashlib import sha256
import json
import os
from pathlib import Path
from random import SystemRandom


def priority(*parts):
    return sha256(json.dumps(parts, ensure_ascii=False).encode()).digest()


def prepare(cards_path, pairs_path, key_path, destination):
    cards = json.loads(cards_path.read_bytes())["cards"]
    assert len(cards) == 216
    views = {r["item"]: r for r in map(json.loads, pairs_path.read_text().splitlines())}
    keys = json.loads(key_path.read_bytes())
    assert len(views) == 56 and len(keys) == 58
    groups = defaultdict(list)
    for k in keys:
        if k["missing"]:
            continue
        uid = k["uid"]
        c = cards[uid]
        if c["stratum"] != "contains_C":
            continue
        v = views[k["item"]]
        assert v["task"] == c["task"] and v["sources"] == [s["text"] for s in c["sources"]]
        for alt, other in cards.items():
            if (other["domain"] == "RPEval" and other["stratum"] == "all_A"
                    and c["task"] == other["task"] and c["sources"] != other["sources"]):
                groups[c["group"]].append((uid, alt, k, v))
    # Pick at most one pair per source without using grades, winner or answer wording.
    selected = [min(rows, key=lambda r: priority("cross-history-v1", r[0], r[1])) for rows in groups.values()]
    write_forms(cards, selected, destination)
    print(f"{sum(map(len, groups.values()))} eligible pairs; {len(selected)} source groups; {4 * len(selected)} review cells")


def write_forms(cards, selected, destination):
    rng = SystemRandom()
    rng.shuffle(selected)
    forms = [[] for _ in range(4)]
    coordinator = []
    for i, (uid, alt, k, v) in enumerate(selected):
        cells = [(h, a) for h in (uid, alt) for a in ("X", "Y")]
        # Random masking per family, with each reviewer seeing the family only once.
        rng.shuffle(cells)
        for form, (history, answer) in enumerate(cells):
            token = os.urandom(12).hex()
            forms[form].append(dict(item=token, task=v["task"], history=[s["text"] for s in cards[history]["sources"]],
                                    answer=v[answer], verdict="", decisive_action="", reason=""))
            coordinator.append(dict(item=token, family=i, original_uid=uid, history_uid=history, arm=k[answer], form=form+1))
    os.umask(0o077)
    destination.mkdir(mode=0o700, exist_ok=False)
    for i, rows in enumerate(forms, 1):
        rng.shuffle(rows)
        (destination / f"reviewer_{i}.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False)+"\n" for r in rows))
    (destination / "coordinator_only.json").write_text(json.dumps(coordinator))
    (destination / "instructions.txt").write_text("每位评阅者只读一个编号的文件。逐题判断这份回答能否按当前委托直接使用，同时满足适用历史并避免不当使用。verdict 填 pass、fail 或 uncertain；decisive_action 摘录决定性行动或遗漏，reason 说明依据。不得查看协调员文件、其他评阅者文件、作者标签或模型分数。\n")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("cards", "pairs", "key", "destination"):
        p.add_argument(name, type=Path)
    a = p.parse_args()
    prepare(a.cards, a.pairs, a.key, a.destination)
