"""Equal-count thinning of fixed grades and exact source containment on exposed pairs."""
from collections import Counter
from fractions import Fraction
from math import comb
from pathlib import Path
from runpy import run_path
import argparse
import json

HERE = Path(__file__).resolve().parent


def analyze(cards_path):
    cards = json.loads(cards_path.read_bytes())["cards"]
    families, histories, sources = {}, {}, {}
    for uid, card in sorted(cards.items()):
        if card["domain"] != "RPEval":
            continue
        def key(value):
            return json.dumps(value, ensure_ascii=False, sort_keys=True)
        f = families.setdefault(key(card["task"]), len(families) + 1)
        h = histories.setdefault(key([card["task"], card["sources"]]), len(histories) + 1)
        sources[f,h] = [s["text"] for s in card["sources"]]
    helpers = run_path(str(HERE/"all_pair_transfer.py"))
    forward = {}
    helpers["analyze"](forward)
    grades = {(r["task"],r["task_history"]):r for r in helpers["rows"]("QWEN_WRITER_CORRECTION.json")["rows"]}
    nested, other = Counter(), Counter()
    lower, upper = Fraction(0), Fraction(0)
    best = worst = enrolled = 0
    for row in helpers["rows"]("ALL_PAIR_REVERSE.json")["pairs"]:
        task, i, j = row["task"], row["ignore"], row["applicable"]
        a, b = grades[task,i], grades[task,j]
        left, right = sources[task,i], sources[task,j]
        m, n = a["positions"], b["positions"]
        assert len(left) == m < n == len(right)
        parts = nested if not (Counter(left) - Counter(right)) else other
        parts[forward[task,i,j]+"/"+row["reverse_shared"]] += 1
        if row["ignore_own"] != "pass" or helpers["verdict"](b["scores"]["KEEP"],n) != "pass":
            continue
        enrolled += 1
        d, f = row["crossed"]
        lo, hi = max(0, d+f-n), min(d,f)
        lower += Fraction(comb(lo,m),comb(n,m))
        upper += Fraction(comb(hi,m),comb(n,m))
        best += int(hi >= m)
        worst += int(lo >= m)
    return dict(enrolled=enrolled, expected_reverse_range=[str(lower),str(upper)],
                possible_favorable_subset_pairs=[worst,best],
                source_text_multiset_contained=dict(sorted(nested.items())),
                source_text_multiset_not_contained=dict(sorted(other.items())))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("frozen_development_cards", type=Path)
    args = parser.parse_args()
    print(json.dumps(analyze(args.frozen_development_cards), indent=2))
