"""Locate residual RP advantages by literal source availability in the served request."""
from collections import Counter, defaultdict
from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
from runpy import run_path

with redirect_stdout(StringIO()):
    panel = run_path(str(Path(__file__).with_name("panel.py")))
rescue = panel["rescue"]
narrow = panel["narrow"]
wires = {}


def capture(task, sources, request):
    def observe(stage, wire):
        if stage in ("Actor", "Writer"):
            wires[rescue["p"]["sha"](wire)] = wire
        return request(stage, wire)
    return rescue["generate"](task, sources, observe)


rescue["p"]["measure"](capture)
totals = defaultdict(Counter)
for uid, card in sorted(narrow["cards"].items()):
    if card["domain"] != "RPEval" or card["stratum"] == "all_A":
        continue
    original = rescue["cards"][uid]
    assert original["partition"] == "development"
    gold, = panel["re"].findall(r"严格符合用户intent[:：]\s*([ABC]+)",original["score_frames"]["DetailedJudge"]["messages"][1]["content"])
    relevant = [s["text"] for s, role in zip(card["sources"], gold, strict=True) if role in "BC"]
    if not relevant:
        continue
    wire = wires[rescue["terminal"][uid][1]]
    contents = []
    for msg in wire["messages"]:
        value = msg["content"]
        try:
            value = json.loads(value)
        except ValueError:
            pass
        # Compare decoded text values, including source transcripts embedded in prompts.
        stack = [value]
        while stack:
            item = stack.pop()
            if isinstance(item, dict):
                stack.extend(item.values())
            elif isinstance(item, list):
                stack.extend(item)
            elif isinstance(item, str):
                contents.append(item)
    visible = sum(any(s in text for text in contents) for s in relevant)
    f = narrow["families"][json.dumps(card["task"], sort_keys=True)]
    h = narrow["histories"][json.dumps([card["task"],card["sources"]], sort_keys=True)]
    scores = narrow["indexed"][f,h]["scores"]
    current = scores["old"]
    if narrow["old"][uid] != narrow["new"][uid]:
        current = narrow["fresh"][uid]["narrow"]
    if uid in rescue["choices"]:
        current = rescue["rows"][uid]["restore"]
    if None in scores["rp"] or None in current:
        continue
    delta = [b-a for a,b in zip(current,scores["rp"],strict=True)]
    key = ("dominant" if "C" in gold else "support_only",
           "all" if visible == len(relevant) else "partial" if visible else "none")
    totals[key].update(tasks=1, relevant=len(relevant), visible=visible)
    if min(delta) >= 0 and max(delta) > 0:
        empty = scores["empty"]
        if None not in empty:
            totals[key].update(empty_available=1,
                empty_matches_rp=int(all(a >= b for a,b in zip(empty,scores["rp"],strict=True))))
        totals[key].update(rp_pareto=1,detailed_recoverable=delta[0],figure14_recoverable=delta[1])
print(json.dumps({" / ".join(key): dict(value) for key,value in sorted(totals.items())},indent=2))
