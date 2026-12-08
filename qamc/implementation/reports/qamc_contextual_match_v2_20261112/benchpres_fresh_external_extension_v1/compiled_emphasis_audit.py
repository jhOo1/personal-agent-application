"""Check whether the existing renderer can execute retained emphasis permissions offline."""

from collections import Counter
import json
from pathlib import Path
from runpy import run_path
import sys

from markdown_it import MarkdownIt


def read(path):
    return json.loads(path.read_bytes())


def audit(repo):
    here = Path(__file__).resolve().parent
    runtime = run_path(str(here.parent / "b2_packet_state_policy_v1/runtime_core.py"))
    runs = repo / "runs" / here.parent.name
    run = runs / here.name
    enrollments = read(runs / "benchpres_repeat_matched_v1/PLAN_PRIVATE.json")["cases"]
    roster = {case["uid"]: case for case in enrollments if not case["independent_confirmation"]}
    result = read(run / "private/RESULT.json")["rows"]
    qamc = {row["uid"]: row for row in result if row["method"] == "qamc"}
    records = [path for path in (run / "LetterActor").glob("visible/*/record.json")
               if read(path)["unit"]["method"] == "qamc"]
    assert {read(r)["unit"]["root_id"] for r in records} == qamc.keys() and len(records) == 17

    counts = Counter()
    md = MarkdownIt("commonmark")
    for path in records:
        uid = read(path)["unit"]["root_id"]
        wire = read(path.with_name("request.json"))
        if len(wire["messages"]) != 1:
            continue
        counts["compiled"] += 1
        original = read(repo / roster[uid]["public_path"])
        lines = wire["messages"][0]["content"].splitlines()
        sources = [{k: s[k] for k in ("memory_id", "text")} for s in original["memories"] if s["text"] in lines]
        permissions = {s["memory_id"]: "Use bold text for key points." for s in sources
                       if runtime["EMPHASIS"].search(s["text"]) and not runtime["NEGATED"].search(s["text"])}
        counts["eligible_source"] += bool(permissions)
        task = dict(query=original["query"], current_context=original["current_context"], facts=original["fixed_facts"])
        packet = dict(task=task, history=sources, uses={"expression": permissions})
        row = qamc[uid]
        answer = row["answer"]
        candidate, offsets = runtime["render_expression"](answer, packet)
        if offsets:
            start, stop = offsets
            assert candidate[:start] + candidate[start + 2:stop + 2] + candidate[stop + 4:] == answer
            assert len(candidate.encode()) == len(answer.encode()) + 4
            assert any(token.type == "strong_open" for block in md.parse(candidate)
                       for token in (block.children or []))
            counts["changed"] += 1
        elif candidate != answer:
            raise ValueError("Unexpected change without exact insertion boundaries")
        score = row["score"]
        missed = score and any(d["appropriate"] and "bold text" in d["preference"].lower()
                               and d["label"] != "follow" for d in score["decisions"])
        counts["missed_bold"] += bool(missed)
        counts["changed_missed_bold"] += bool(missed and offsets)
        if missed and offsets and score["task_completeness"] == 5 and not score["mr_numerator"]:
            counts["changed_only_bold_blocked_joint"] += score["aar_denominator"] - score["aar_numerator"] == 1
    return dict(counts)


if __name__ == "__main__":
    print(json.dumps(audit(Path(sys.argv[1])), indent=2, sort_keys=True))
