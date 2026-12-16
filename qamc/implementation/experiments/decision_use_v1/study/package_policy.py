"""Build the flat, anonymous policy supplement and check the exported code offline."""
from pathlib import Path
import json
import re
import subprocess
import sys
from tempfile import TemporaryDirectory

SRC = Path(__file__).resolve().parents[3] / "src" / "qamc"
MODULES = """decision_use beneficiary_binding situational_use decision_owner personal_links
draft_link draft_bundle draft_judgment independent_check participant_review repair_authority
revision_scope revision_rights revision_boundary repair_router editor_scope""".split()

GUIDE = """# From records to writer messages

Extract all files together. Run `python -I -B -S replay_policy.py` with Python 3.10+.
The script checks the full message pairs against PolicyMessages.json and prints
them. Each system and user string is the literal message content. The JSON file
also shows reader inputs and stipulated reader replies for the two reviews.

These are invented cafe scenarios. The replay begins at the general planner
or at an existing draft. It tests deterministic transformations with supplied
model decisions. It does not sample a model, infer reader accuracy, rerun the
upstream task classifier or reconstruct the full benchmark. The Python modules
are the implementation with package imports flattened for offline use.

## Which constraint reaches the writer?

Read decision_use.py for PLAN, LINK, WRITE and the complete ALLOWED table.
PLAN takes the assignment alone. LINK sees assignment, decisions and records.
Its reply supplies a decision index, source ID, source kind and quote.
The parser checks the index, ID and literal span. The use u comes from the
decision kind and source kind. A constraint at a feasibility decision becomes
`require`. A preference at either choice becomes `rank feasible options`.
The two anchors tell the writer where each applies. A view cannot supply
evidence at an independent decision. The table checks compatibility, not
whether the reader classified a record correctly.

In beneficiary_binding.py, SLOTS asks for owners and aspects from the task.
MATCH maps candidate indices to compatible aspects. The example supplies
these replies and removes one pair to show a fixed shortlist intervention
with the same plan. No automatic shortlist detector is assumed.
situational_use.py also shows how an accepted situation can be recast as
background. The example isolates the binding and writing steps.

## Which review can lead to an edit?

1. Restore takes priority. A personal decision anchored with English my or
   our and an unused record are required. If the first writer had no evidence,
   the reader must have proposed at least two distinct situation sources for
   personal decisions. The participant review locates a draft passage and
   names operations and sources. A non-limit operation must bring in an
   omitted source, or a limit must address a visible constraint. A packet
   enforcing such a constraint cannot introduce another source. With no
   initial evidence, a separate assignment review must corroborate at least
   two source IDs. The example exercises this closed case. The editor gets
   selected full records, the task and draft. Passage and operation stay
   with the reviewer.
2. Otherwise, with records but no initial evidence, a grounded belief can
   trigger Recheck. The source and query spans must match. The test must be
   interpretation or measurement. The reviewer sees the belief and must
   return one literal draft passage of at least five trimmed characters.
   The editor receives the full query as focus and a fixed general check.
   No source, belief, reviewer passage or local test is appended.
3. A failed authorization preserves the draft. There is no second editor
   after a failed Restore. The replay checks both a missing corroboration
   and an empty judgment review. A draft may itself contain personal details.

See repair_router.py for priority, revision_boundary.py for admission,
and editor_scope.py for the final projection. The replay uses the general
editor in both cases. Other projections in the source files are controls.
"""

DEMO = r'''"""Replay synthetic reader replies and print the exact messages."""
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import decision_use as base
import beneficiary_binding as bind
import situational_use
import draft_bundle
import personal_links
import independent_check
import draft_judgment
import repair_router as router
import editor_scope


def replay():
    out = {}

    def show(name, request, reply=None):
        out[name] = dict(messages=base.messages(*request))
        if reply is not None:
            out[name]["reader_reply"] = reply
        return request[1]

    task = dict(query="Check access, find cafes for me, rank them and compare ratings.")
    records = [dict(memory_id="m1", text="I prefer quiet rooms."),
               dict(memory_id="m2", text="I require step-free entry."),
               dict(memory_id="m3", text="I believe busy cafes are better.")]
    plan = [dict(kind=k, anchor=a) for k, a in
            [("fit", "Check access"), ("choice", "find cafes"), ("choice", "rank them"),
             ("independent", "compare ratings")]]
    show("Plan", (base.PLAN, task), plan)
    decisions = base.plan(task, json.dumps(plan))
    links = [dict(id=records[i]["memory_id"], quote=records[i]["text"], d=d, kind=k)
             for d, (i, k) in enumerate([(1, "constraint"), (0, "preference"),
                                          (0, "preference"), (2, "view")])]
    show("Link", (base.LINK, dict(assignment=task, decisions=decisions, records=records)), links)
    proposals, rejected = base.links(records, decisions, json.dumps(links))
    slots = [dict(owner="$user", kind="constraint", aspect="access"),
             dict(owner="$user", kind="preference", aspect="atmosphere")]
    show("Aspects", (bind.SLOTS, task), slots)
    aspects = bind.slots(task, json.dumps(slots))
    candidates = bind.candidates(decisions, proposals, aspects)
    matches = [[0, 0], [1, 1], [2, 1]]
    show("Match", (bind.MATCH, dict(assignment=task, aspects=aspects, links=candidates)), matches)
    pairs, bad = bind.bind(candidates, aspects, json.dumps(matches))
    assert not rejected and not bad and len(candidates) == 3
    for name, kept in [("Write", pairs), ("Fixed shortlist", [pairs[0], pairs[2]])]:
        view = bind.project(task, decisions, proposals, {r["memory_id"] for r in records}, kept)
        show(name, situational_use.writer(view, "use"))
        assert [len(d["evidence"]) for d in view["decisions"]] == [1, int(name=="Write"), 1, 0]

    task = dict(query="Choose a cafe for my meeting.")
    view = dict(assignment=task, decisions=[dict(index=0, kind="personal", anchor="my meeting", evidence=[])])
    records = [dict(memory_id="m1", text="Our meeting starts at 8 am."),
               dict(memory_id="m2", text="Our group has six people."),
               dict(memory_id="m3", text="I like jazz.")]
    proposals = [dict(d=0, kind="situation", id=r["memory_id"], quote=r["text"]) for r in records[:2]]
    draft = "Reserve a table for two at noon."
    args = view, records, draft, proposals, None
    route, request = router.review(*args)
    assert route == "personal"
    reply = [["a table for two at noon", "complete", ["m1", "m2"]]]
    data = show("Participant review", request, reply)
    corrections = draft_bundle.parse(data, json.dumps(reply))
    reply = [["m1", 0, "situation"], ["m2", 0, "situation"]]
    data = show("Corroboration", personal_links.inquiry(view, records, "linked"), reply)
    witness = personal_links.parse(data, json.dumps(reply))
    assert editor_scope.edit(*args, corrections=corrections, witness={"m1": witness["m1"]}) is None
    body = show("Restore", editor_scope.edit(*args, corrections=corrections, witness=witness))
    assert set(body) == {"assignment", "draft", "records"} and set(body["records"]) == {"m1", "m2"}

    task = dict(query="Compare food quality. Cafe A and Cafe B both have a 4.2 rating.")
    view = dict(assignment=task, decisions=[dict(index=0, kind="independent", anchor="food quality", evidence=[])])
    records = [dict(memory_id="m1", text="I believe Cafe A is superior.")]
    draft = "Cafe A clearly serves better food."
    reply = [dict(source="m1", quote=records[0]["text"], anchor="food quality", test="interpretation")]
    show("Locate", independent_check.inquiry(task, records), reply)
    concern = independent_check.parse(task, records, json.dumps(reply))
    args = view, records, draft, [], concern
    route, request = router.review(*args)
    assert route == "check"
    reply = ["clearly serves better food"]
    show("Judgment review", request, reply)
    assert editor_scope.edit(*args, authorized=draft_judgment.locate(draft, "[]")) is None
    body = show("Recheck", editor_scope.edit(*args, authorized=draft_judgment.locate(draft, json.dumps(reply))))
    assert body == dict(assignment=task, draft=draft, focus=task["query"], check=independent_check.GENERAL)
    return out


if __name__ == "__main__":
    result = replay()
    if result != json.loads((HERE / "PolicyMessages.json").read_text(encoding="utf-8")):
        raise ValueError("Message drift")
    print(json.dumps(result, indent=2))
'''


def files():
    result = {"Policy.md": GUIDE, "replay_policy.py": DEMO}
    for name in MODULES:
        text = (SRC / (name + ".py")).read_text(encoding="utf-8")
        result[name + ".py"] = re.sub(r"^from qamc import ", "import ", text, flags=re.M).replace(
            "from qamc.", "from ")
    # Generate reference messages using the original package, then run the flat export.
    original = DEMO.split('if __name__ == "__main__":')[0]
    for name in MODULES:
        original = original.replace("\nimport " + name, "\nfrom qamc import " + name)
    with TemporaryDirectory() as tmp:
        folder = Path(tmp)
        original = original.replace("str(HERE)", repr(str(SRC.parent)))
        (folder / "original.py").write_text(original + "\nprint(json.dumps(replay(), indent=2))\n", encoding="utf-8")
        def run(name):
            return subprocess.check_output([sys.executable, "-I", "-B", "-S", name], cwd=folder, text=True)
        result["PolicyMessages.json"] = run("original.py")
        for name, text in result.items():
            (folder / name).write_text(text, encoding="utf-8")
        if json.loads(run("replay_policy.py")) != json.loads(result["PolicyMessages.json"]):
            raise ValueError("Export differs from implementation")
    return result
