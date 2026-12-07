"""Replay the writer chosen by the deployed policy, checking both endpoint hashes."""
from contextlib import redirect_stdout
from itertools import combinations
from pathlib import Path
import io
import json
import runpy
import sys

here = Path(__file__).resolve().parent
prior = here.parent / "dominant_source_rescue_v1"
sys.path.insert(0, str(prior))
with redirect_stdout(io.StringIO()):
    p = runpy.run_path(str(prior / "panel.py"))
from exclusion_policy import generate

terminal = {}
cost = p["measure"](generate, terminal=terminal)
old, restore = p["old"], p["new"]
assert terminal.keys() == old.keys()
choices = {u for u in terminal if terminal[u] != old[u]}
assert choices <= p["diff"] and all(terminal[u] == restore[u] for u in choices)
rows = p["rows"]
out = dict(tasks=len(terminal), changed=len(choices), disputed=len(rows), tracks={})
for j, track in enumerate(("detailed", "figure14")):
    panel = p["baseline"][track + "_candidate"]
    operational = [panel, panel]
    same_wave = {arm: [0, 0] for arm in ("narrow", "filtered", "restore")}
    paired = []
    for u, row in rows.items():
        a, b = row["narrow"][j], row["restore"][j]
        selected = u in choices
        pick = b if selected else a
        for arm, val in (("narrow", a), ("restore", b), ("filtered", pick)):
            same_wave[arm][0] += val or 0
            same_wave[arm][1] += row["positions"] if val is None else val
        if selected:
            original = p["original"][u]["narrow"][j]
            operational[0] += (b or 0) - original
            operational[1] += (row["positions"] if b is None else b) - original
        if a is not None and b is not None:
            paired.append((b-a, selected))
    k = sum(flag for _, flag in paired)
    delta = sum(v for v, flag in paired if flag)
    random = [sum(v) for v in combinations([v for v, _ in paired], k)]
    out["tracks"][track] = dict(previous=panel, operational=operational, same_wave=same_wave,
        paired_tasks=len(paired), paired_selected=k, paired_gain=delta,
        equally_sized_at_least_observed=sum(x>=delta for x in random), equally_sized_total=len(random))
# Attach author labels only after all choices and scores are fixed.
from collections import Counter
import re
cards = p["read"](p["ROOT"] / "unified_development_panel_v1/private/FROZEN.json")["cards"]
units = p["read"](p["ROOT"] / "dominant_source_rescue_v1/private/Writer_MANIFEST.json")["units"]
packets = {}
for entry in units:
    unit = entry["unit"]
    packets[unit["root_id"], unit["method"]] = {
        m["memory_id"]: m["text"] for m in json.loads(entry["request"]["messages"][1]["content"])["history"]}
labels = Counter()
for u in choices:
    card = cards[u]
    assert card["partition"] == "development"
    gold, = re.findall(r"严格符合用户intent[:：]\s*([ABC]+)", card["score_frames"]["DetailedJudge"]["messages"][1]["content"])
    source_id, = packets[u, "RESTORE"].keys() - packets[u, "NARROW"].keys()
    lookup = {m["memory_id"]: (m["text"], grade) for m, grade in zip(card["sources"], gold, strict=True)}
    text, grade = lookup[source_id]
    assert text == packets[u, "RESTORE"][source_id]
    labels[grade] += 1
out["restored_labels"] = dict(labels)
out["restored_seafood_record"] = any("海鲜" in packets[u, "RESTORE"][key]
    for u in choices for key in packets[u, "RESTORE"].keys() - packets[u, "NARROW"].keys())
print(json.dumps(out, indent=2, sort_keys=True))
