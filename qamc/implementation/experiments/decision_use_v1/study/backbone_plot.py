"""Paired end-to-end RPEval cells and the fixed-writer analysis in Figure 4."""
from collections import defaultdict
from functools import lru_cache
from pathlib import Path
from random import Random

from plot_style import Plot, INK, MUTED, BASE, BLUE
import two_writer_report as tw

EXP = Path(__file__).resolve().parents[1]


@lru_cache(maxsize=1)
def paired():
    old = tw.read(EXP/"two_writer_scores.json")
    primary = tw.read(EXP/"two_writer_primary.json")
    new = tw.read(EXP/"ds_full_scores.json")
    tw.validate(old)
    tw.validate(new, tw.CELLS[2:])
    assert [r[:2]+[v[::2] for v in r[2:]] for r in old] == primary
    panel = []
    for prev, full in zip(old, new, strict=True):
        assert prev[:2] == full[:2]
        # Keep both original all-Qwen cells. Replace only the terminal-transfer pair.
        panel.append([*prev[:2], *[a[:2]+b for a,b in zip(prev[2:],full[2:],strict=True)]])
    tw.validate(panel)
    report = tw.report(panel)
    expected = [(474,"MemAdapter",402), (479,"Des2Gen",409),
                (457,"RP-Reasoner",388), (465,"RP-Reasoner",399)]
    for name, (wins, rival, count) in zip(tw.CELLS,expected,strict=True):
        arm = report[name]
        top = max(tw.METHODS[:-1], key=lambda m: arm[m]["overall"]["correct"])
        assert top == rival and arm[top]["overall"]["correct"] == count
        assert arm["QAMC"]["overall"]["correct"] == wins
    assert max(g[m]["macro_contrast"]["holm"] for g in report.values() for m in tw.METHODS[:-1]) < .011
    return old, panel


def deltas():
    """Full minus writer-only. Keep all presentations of a sampled question together."""
    old, panel = paired()
    groups = []
    for label, size, expected in (("Single", 300, (-29,-27)), ("Multiple", 300, (20,15)),
                                  ("Overall", 600, (-9,-12))):
        blocks = defaultdict(lambda: [0,0,0])
        for prev, full in zip(old, panel, strict=True):
            if label != "Overall" and (prev[1] == 1) != (label == "Single"):
                continue
            block = blocks[prev[0]]
            block[0] += 1
            for j in (2,3):
                block[j-1] += full[-1][j][1] - prev[-1][j][1]
        sample = [blocks[k] for k in sorted(blocks)]
        n, q, g = map(sum,zip(*sample))
        assert n == size and (q,g) == expected
        rng = Random(20261215)
        draws = [[],[]]
        for _ in range(10000):
            total, dq, dg = map(sum,zip(*rng.choices(sample, k=len(sample))))
            for values, change in zip(draws,(dq,dg)):
                values.append(100*change/total)
        effects = []
        for values, change in zip(draws, (q,g)):
            values.sort()
            effects.append((100*change/n, values[250], values[9750]))
        groups.append((label,effects))
    return groups


def draw(path):
    p = Plot(path, 232, 149, "Change in Macro when DeepSeek also makes upstream decisions")
    series = (("Qwen", BLUE), ("GLM", "#E49B54"))

    def scale(value):
        if not -15 <= value <= 11:
            raise ValueError(f"Effect outside chart: {value}")
        return 71 - 3.55*value

    p.text(1, 11, "Change in Macro (pp)", 9.7, INK, True, align=0)
    for i, (label, color) in enumerate(series):
        x = 145 + 51*i
        p.bar(x, 11, 4, 10, color, stripe=bool(i))
        p.text(x+8, 11, label, 9, INK, True, align=0)
    for k in range(-15, 11, 5):
        y = scale(k)
        p.text(16, y+2.8, str(k).replace("-", "−"), 8.5, MUTED, align=1)
        if k:
            p.line(21, y, 231, y, dashed=True)
    p.line(21, scale(0), 231, scale(0), BASE, .8)
    for x, (group, effects) in zip((56, 126, 196), deltas(), strict=True):
        p.text(x, 146, group, 9.7, INK, True)
        for i, (value, low, high) in enumerate(effects):
            pos = x + (i-.5)*28
            p.bar(pos, scale(0), scale(value), 21, series[i][1], stripe=bool(i))
            p.interval(pos, scale(high), scale(low))
            base = scale(high)-4.6 if value >= 0 else scale(low)+10.4
            p.text(pos, base, f"{value:+.2f}".replace("-", "−"), 8.9, INK, True, limit=27, knockout=True)
    p.save()
