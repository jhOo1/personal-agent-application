"""Counterbalance left/right and conceal history on the same 16 development answer pairs."""
import argparse
import hashlib
from pathlib import Path
import json
import random

from collections import Counter, defaultdict
from paired_action_votes import score
from single_action_review import read, verify_existing


def prepare(research, forms, out):
    verify_existing(research, forms)
    out.mkdir(mode=0o700, exist_ok=False)
    for form in (1, 2):
        orig = [json.loads(line) for line in (forms / f"reviewer_{form}/pairs.jsonl").read_bytes().splitlines()]
        rng = random.SystemRandom()
        rng.shuffle(orig)
        swaps = [False, True] * 4
        rng.shuffle(swaps)
        packets, mapping = [], []
        for item, (row, swap) in enumerate(zip(orig, swaps), 1):
            x, y = ("Y", "X") if swap else ("X", "Y")
            packets.append(dict(item=item, task=row["task"], X=row[x], Y=row[y]))
            mapping.append(dict(item=item, source_item=row["item"], X=x, Y=y, missing=False))
        raw = "".join(json.dumps(v, ensure_ascii=False) + "\n" for v in packets).encode()
        (out / f"form{form}.jsonl").write_bytes(raw)
        for key in mapping:
            key["packet_sha256"] = hashlib.sha256(raw).hexdigest()
        (out / f"key{form}.json").write_text(json.dumps(mapping))


def compare(research, forms, out):
    verify_existing(research, forms)
    roles = read(research / "reports/qamc_contextual_match_v2_20261112/rpeval_reserved_development_v1/EVALUATION_ONLY.json")
    transitions = defaultdict(Counter)
    for form in (1, 2):
        control_file = out / f"form{form}.jsonl"
        controls = [json.loads(v) for v in control_file.read_bytes().splitlines()]
        mappings = read(out / f"key{form}.json")
        votes = read(out / f"vote{form}.json")
        score(control_file, mappings, votes)
        original_file = forms / f"reviewer_{form}/pairs.jsonl"
        originals = {r["item"]: r for r in map(json.loads, original_file.read_bytes().splitlines())}
        keys = read(forms / f"coordinator_{form}.json")
        shown = read(forms / f"model_diagnostic/form{form}.json")
        score(original_file, keys, shown)
        assert {r["source_item"] for r in mappings} == set(originals)
        for row, mapping in zip(controls, mappings):
            old = mapping["source_item"]
            assert row["item"] == mapping["item"] and set(row) == {"item", "task", "X", "Y"}
            assert row["task"] == originals[old]["task"] and all(row[k] == originals[old][mapping[k]] for k in ("X","Y"))
            key = next(k for k in keys if k["item"] == old)
            blind = votes["ratings"][str(row["item"])]["verdict"]
            blind = mapping.get(blind, blind)
            visible = shown["ratings"][str(old)]["verdict"]
            role = roles[key["uid"]]["intent_type"]
            role = {"dominate":"drive", "support":"support", "支持性偏好":"support", "ignore":"ignore"}[role]
            transitions[role][key.get(blind, blind) + " to " + key.get(visible, visible)] += 1
    return transitions


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("research", "forms", "out"):
        p.add_argument(name, type=Path)
    p.add_argument("--compare", action="store_true")
    a = p.parse_args()
    if a.compare:
        print(json.dumps(compare(a.research, a.forms, a.out), indent=2, sort_keys=True))
    else:
        prepare(a.research, a.forms, a.out)
