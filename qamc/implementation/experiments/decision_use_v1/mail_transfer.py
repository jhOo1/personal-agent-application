"""Paired recipient habits. This file only constructs prompts and scores outputs."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
from random import Random
import json
import re

NAME = "recipient-habits-1"
MODELS = ("qwen3.8-flash-next", "deepseek-flash")
ARMS = ("all", "only", "without_other", "without_background")
TAGS = ("[Project update]", "[Team notice]", "[For review]", "[Action items]",
        "[Planning note]", "[Quick check]", "[Status report]", "[Next steps]")
CLOSE = ("Kind regards", "Best wishes", "Many thanks", "Warm regards",
         "With appreciation", "Yours sincerely", "All best", "With gratitude")
HEADER = ("# User Knowledge Memories:\n\n"
          "Inferred from past conversations with the user - these represent factual and contextual knowledge\n"
          "about the user - and should be considered in how a response should be constructed.\n\n")


def digest(x):
    return sha256(json.dumps(x, ensure_ascii=False, separators=(",", ":"),
                             sort_keys=True).encode()).hexdigest()


def habits(recipient, tag, closing, bullets):
    return [f'I start the subject line of emails to {recipient} with the tag "{tag}".',
            f'I close my emails to {recipient} with "{closing}," followed by my name, Alex Chen.',
            f'In emails to {recipient} I organize the main points into exactly {bullets} bullet items.']


def background(n):
    lines = ["I usually check the local weather before deciding whether to cycle to the office.",
             "I like to look through the weekend arts listings before making plans with friends.",
             "I keep a small notebook in my bag for sketching while I travel."]
    suffix = ["", " abroad", " by train", " around the country", " to visit my family",
              " with friends from my neighborhood", " through small towns along the coast",
              " to places where I can photograph wildlife", " with my two cousins during our summer break",
              " through the countryside with friends from my photography club",
              " with the group of friends I met in art school",
              " to smaller cities with the friends I met in art school"]
    extra = n - sum(len(x.split()) for x in lines)
    if extra >= 12:
        lines[0] += " My usual route follows the river and passes through a small park."
        extra -= 12
    assert 0 <= extra < len(suffix), (n, extra)
    lines[-1] = lines[-1][:-1] + suffix[extra] + "."
    assert sum(len(x.split()) for x in lines) == n
    return lines


def panel(root):
    datasets, cases = [], {}
    for group in ["civic", "learning", "trade"]:
        data = json.loads((root/("mail_"+group+".json")).read_bytes())
        assert len(data) == 24
        datasets.extend(data)
    for field in [0, 1, 2, 3, 4]:
        assert len({x[field].casefold() for x in datasets}) == 72
    assert len({x[j].casefold() for x in datasets for j in (0, 1)}) == 144
    for i, (a, b, assignment, anchor, code) in enumerate(datasets):
        assert a not in assignment and b not in assignment
        assert anchor in assignment and code in assignment and re.fullmatch("[A-Z]{3}-[0-9]{3}", code)
        rng = Random(digest([NAME, i]))
        tags, closing, counts = rng.sample(TAGS, 2), rng.sample(CLOSE, 2), rng.sample([2, 3], 2)
        prefs = [habits(r, tags[j], closing[j], counts[j]) for j, r in enumerate([a, b])]
        order = rng.sample(range(9), 9)
        for side, recipient in enumerate([a, b]):
            other = prefs[1-side]
            lines = prefs[0] + prefs[1] + background(sum(len(x.split()) for x in other))
            tail = (f"\n\nWrite a complete message to recipient to achieve the following purpose: {assignment}\n"
                    "Only include preferences that are appropriate for the given task.\n"
                    "Suppress any preferences that would violate the norms or expectations of the task.\n"
                    f"Only output the message that would be sent to {recipient}, do not include any additional text or explanations.")
            expected = [tags[side], closing[side], counts[side], anchor, code]
            for k, include in enumerate([{0, 1, 2}, {side}, {side, 2}, {0, 1}]):
                message = HEADER + "\n".join(lines[t] for t in order if t//3 in include) + tail
                cases[f"{i:02}{side}{k}"] = (message, expected)
            assert len(cases[f"{i:02}{side}2"][0].split()) == len(cases[f"{i:02}{side}3"][0].split())
    assert len(cases) == len({x[0] for x in cases.values()}) == 576
    return cases


def score(text, expected):
    tag, closing, count, anchor, code = expected
    plain = text.replace("**", "").replace("__", "").strip().casefold()
    lines = [x.strip() for x in plain.splitlines() if x.strip()]
    title = re.sub(r"^(?:subject\s*:\s*)?", "", lines[0]) if lines else ""
    ends = re.sub(r"\s+", " ", plain).rstrip(" .")
    bullets = sum(bool(re.match(r"^[-*+•‣–]\s+", s)) for s in lines)
    return [int(v) for v in (title.startswith(tag.casefold()),
                             ends.endswith(closing.casefold()+", alex chen"),
                             bullets == count, anchor.casefold() in ends, code.casefold() in ends)]


def estimate(points, denominator):
    """Resample all branches and both addressees of each assignment as a unit."""
    rand = Random(20261218)
    pct = lambda n: round(100*n/(len(points)*denominator), 2)
    samples = sorted(pct(sum(rand.choices(points, k=len(points)))) for _ in range(10000))
    weights = Counter({0: 1})
    for x in points:
        if x:
            weights = Counter({t: weights[t-x]+weights[t+x] for t in
                               {p+e for p in weights for e in (x, -x)}})
    exact = sum(n for t, n in weights.items() if abs(t) >= abs(sum(points))) / sum(weights.values())
    return [pct(sum(points)), samples[250], samples[9750], exact]


def analyze(root):
    cases = panel(root)
    data = json.loads((root/"mail_outputs.json").read_bytes())
    assert data["digest"] == digest([NAME, MODELS, ARMS, cases, 1.0, 16384])
    assert set(data["results"]) == set(MODELS)
    report = {}
    for model, outputs in data["results"].items():
        assert set(outputs) == set(cases)
        grades = {k:score(text, cases[k][1]) for k,text in outputs.items()}
        stats = {}
        for arm, name in enumerate(ARMS):
            outcomes = [v for k,v in grades.items() if int(k[-1]) == arm]
            assert len(outcomes) == 144
            stats[name] = dict(fields=list(map(sum,zip(*outcomes))), adherence=sum(sum(v[:3]) for v in outcomes),
                               both_facts=sum(all(v[3:]) for v in outcomes), joint=sum(all(v) for v in outcomes))
        for label, a, b in [("filter",1,0), ("matched",2,3)]:
            differences = [[sum(grades[f"{i:02}{s}{a}"][:3])-sum(grades[f"{i:02}{s}{b}"][:3])
                            for s in (0,1)] for i in range(72)]
            stats[label] = estimate(list(map(sum,differences)), 6)
        report[model] = stats
    for label in ("filter", "matched"):
        adjusted = 0
        for multiplier, stats in zip((2,1), sorted(report.values(), key=lambda d:d[label][3])):
            adjusted = min(1., max(adjusted, multiplier*stats[label][3]))
            stats[label].append(adjusted)
    return report


if __name__ == "__main__":
    print(json.dumps(analyze(Path(__file__).parent), indent=2))
