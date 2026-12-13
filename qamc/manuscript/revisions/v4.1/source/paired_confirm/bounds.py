"""Sensitivity of shared benefit to unknown grades on a fixed anonymous panel.

Use summarize(panel) or python -B bounds.py panel.json. Every pair of endpoints
is an attainable range over completions, not a confidence interval. Different
endpoints can require different completions. Registered scoring is unchanged.
"""

import argparse
from itertools import product
import json
from math import comb
from pathlib import Path

if __package__:
    from . import benefit
else:
    import benefit


ARMS = ('compiled', 'full', 'repeat')


def _completions(text):
    choices = [range(3) if v is None else (v,) for g in text for v in g]
    for a, b, c, d in product(*choices):
        yield ((a, b), (c, d))


def _question(row):
    """Return all attainable (Compiled, Full, Repeat) question indicators."""
    slots, scores = row['slots'], row['scores']
    e, = slots['empty']
    if e is None:
        return {(0, 0, 0)}
    # A text is evaluated once per completion, even if several arms use it.
    # The baseline cannot strictly improve on itself.
    masks = {}
    for i, arm in enumerate(ARMS):
        for t in slots[arm]:
            if t is not None and t != e:
                masks[t] = masks.get(t, 0) | (1 << i)

    results = set()
    for base in _completions(scores[e]):
        # Conditional on this single baseline, different texts can be
        # completed independently. Merge outcomes with identical pass flags.
        possible = {0}
        for t, mask in masks.items():
            outcomes = {mask if 'benefit' in benefit._events(base, s) else 0
                        for s in _completions(scores[t])}
            possible = {old | new for old in possible for new in outcomes}
        results.update(possible)
    return {tuple((x >> i) & 1 for i in range(len(ARMS))) for x in results}


def _mcnemar(wins, losses):
    n = wins + losses
    tail = sum(comb(n, i) for i in range(min(wins, losses) + 1))
    return min(1.0, 2 * tail / (2 ** n))


def _contrast(questions, i):
    # Keep reachable discordant counts jointly. Subtracting two independent
    # arm ranges would allow incompatible completions of a shared text.
    states = {(0, 0)}
    for options in questions:
        changes = {(v[i] > v[2], v[i] < v[2]) for v in options}
        states = {(w + dw, l + dl) for w, l in states for dw, dl in changes}
    delta = [w - l for w, l in states]
    p = [_mcnemar(w, l) for w, l in states]
    return dict(delta=[min(delta), max(delta)], p=[min(p), max(p)])


def summarize(panel):
    """Bound benefit counts, differences in counts and two-sided exact p values."""
    if not isinstance(panel, list) or len(panel) != benefit.N:
        raise ValueError('Expected 24 questions')
    questions = []
    missing = [0, 0]
    for q, row in enumerate(panel):
        try:
            benefit._validate(row)
        except (TypeError, KeyError, ValueError) as exc:
            raise ValueError(f'Question {q} (zero-based): {exc}') from exc
        for j in (0, 1):
            missing[j] += sum(v is None for text in row['scores'] for v in text[j])
        questions.append(_question(row))

    # Question-local text indices impose no constraints across questions.
    arms = {}
    for i, name in enumerate(ARMS):
        arms[name] = [sum(extreme(v[i] for v in options) for options in questions)
                      for extreme in (min, max)]
    return dict(questions=len(panel), missing_grades=missing,
                missing_empty=sum(row['slots']['empty'][0] is None for row in panel),
                variable_questions=sum(len(opts) > 1 for opts in questions), arms=arms,
                compiled_vs_repeat=_contrast(questions, 0),
                full_vs_repeat=_contrast(questions, 1))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('panel', type=Path)
    args = parser.parse_args()
    print(json.dumps(summarize(json.loads(args.panel.read_bytes())), indent=2))
