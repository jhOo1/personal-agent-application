"""Bound offline compiled-branch coverage over the 31 older exposed letters."""

from collections import Counter
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from runpy import run_path
import json
import sys

from markdown_it import MarkdownIt


HERE = Path(__file__).resolve().parent
RENDER = run_path(str(HERE.parent / "b2_packet_state_policy_v1/runtime_core.py"))
sys.path.insert(0, str(HERE.parent / "integrated_letter_residuals_v1"))

def audit():
    with redirect_stdout(StringIO()):
        replay = run_path(str(HERE.parent / "integrated_letter_residuals_v1/replay.py"))
    context = replay["ctx"]
    cards, compiled = context["cards"], context["compiled"]
    direct = set(compiled) - context["changed"]
    mdl = MarkdownIt("commonmark")
    counts = Counter(assigned_all=31 * 3, assigned_compiled=len(direct) * 3)
    profiles = set()
    for uid in sorted(direct):
        card = cards[uid]
        lines = compiled[uid]["messages"][0]["content"].splitlines()
        visible = [s for s in card["sources"] if s["text"] in lines]
        aims = {s["memory_id"]: "Use bold text for key points." for s in visible
                if RENDER["EMPHASIS"].search(s["text"]) and not RENDER["NEGATED"].search(s["text"])}
        packet = dict(task=card["task"], history=visible, uses={"expression": aims})
        for repeat in range(3):
            answer = replay["texts"].get((uid,repeat))
            score = context["scores"][uid,repeat,"hybrid"]
            if answer is None:
                counts["missing_compiled_draw"] += 1
                continue
            counts["delivered_compiled"] += 1
            counts["eligible_source_draws"] += bool(aims)
            text, offsets = RENDER["render_expression"](answer,packet)
            if not offsets:
                assert text == answer
                continue
            start, stop = offsets
            assert len(text.encode()) == len(answer.encode()) + 4
            assert text[:start] + text[start + 2:stop + 2] + text[stop + 4:] == answer
            assert any(t.type == "strong_open" for b in mdl.parse(text) for t in (b.children or []))
            profiles.add(context["cases"][uid]["analysis_group_id"])
            counts["changed"] += 1
            if not score:
                counts["changed_missing_grade"] += 1
                continue
            attrs = context["attrs"][uid,repeat,"hybrid"]
            misses = [d for d in attrs if d["appropriate"] and d["label"] != "follow"]
            bold_missed = any("bold text" in d["preference"].lower() for d in misses)
            counts["changed_missed_bold"] += bold_missed
            counts["changed_original_joint_pass"] += bool(score["joint"])
            counts["changed_only_bold_blocked_joint"] += (
                bold_missed and len(misses) == 1 and not score["mr"] and score["completeness"] == 5)
    counts["changed_profiles"] = len(profiles)
    return dict(counts)


if __name__ == "__main__":
    print(json.dumps(audit(),indent=2,sort_keys=True))
