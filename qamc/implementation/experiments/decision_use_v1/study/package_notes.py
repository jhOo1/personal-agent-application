"""Audit and assemble the synthetic fixed-draft revision study for independent offline replay."""
import ast
from hashlib import sha256
from pathlib import Path
import json
import sys
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path.insert(0,str(HERE))
sys.path.insert(0,str(ROOT))
from note_results import m,read,require


def hashes(*names):
    return [sha256((ROOT/name).read_bytes().replace(b"\r\n", b"\n")).hexdigest()
            for name in names]


def files():
    # Reconstruct the ledger locks without importing API clients or credentials.
    constants={a.targets[0].id:ast.literal_eval(a.value)
               for a in ast.parse((ROOT/"mixed_author.py").read_bytes()).body
               if isinstance(a,ast.Assign) and isinstance(a.targets[0],ast.Name)
               and a.targets[0].id in ("ASK","TOPICS")}
    scenes=read("mixed_scenes")
    require(scenes["version"]==hashes("mixed_author.py")[0])
    source=m.digest(scenes["records"])
    queue="24bef9beed90bd88bbe34f94c8c43d5cccfb2456601bb9368fcd9e6a2ed6c07b"
    study=m.digest([source,queue,*hashes("mixed_run.py","mixed_policy.py")])
    drafts=m.digest([study,*hashes("revision_inputs.py")])
    generation=m.digest([drafts,*hashes("note_run.py","note_policy.py")])
    grading=m.digest([generation,*hashes("note_grade.py","study/note_results.py")])
    original=read("revision_inputs")
    gen=read("note_resume_confirm")
    grades=read("note_grade_confirm")
    require(original["source"]==drafts and gen["drafts"]==original["notes"])
    require(gen["lock"]==generation and grades["lock"]==grading)
    for i in gen["drafts"]:
        order=m.order(range(6),"stance",m.layout(i))
        require(gen["starts"][i]==m.SIDES[order.index(int(i)//8-1)%2])
    require(gen["phase"]=="confirm" and grades["source"]==m.digest(gen))
    require(gen["source"]==source)
    for layout in set(m.layout(i) for i in gen["drafts"]):
        require([gen["starts"][i] for i in gen["drafts"] if m.layout(i)==layout].count("left")==3)
    package={"README_Revision.md":README,
             "scene_prompt.txt":constants["ASK"]+"\n",
             "scene_topics.json":json.dumps(constants["TOPICS"])+"\n"}
    for path in (ROOT/"mixed_policy.py",ROOT/"note_policy.py",HERE/"note_results.py",
                 HERE/"replay_notes.py",ROOT/"mixed_scenes.json",
                 ROOT/"note_resume_confirm.json",ROOT/"note_grade_confirm.json",
                 HERE/"note_repeat.py",ROOT/"repeat_grades.json"):
        package[path.name]=path.read_text(encoding="utf8")
    return package


README="""# Which paragraph should change?

Run with Python 3.10 or newer. No network or external packages are needed.

    python -I -B -S replay_notes.py

The fixed 48-issue analysis uses entries 08 to 55 of mixed_scenes.json.
The other eight were used for a pilot and are not pooled. All scenarios,
histories and drafts are synthetic. DeepSeek Flash authored the scenarios.
See scene_prompt.txt and scene_topics.json. Qwen3.8-Flash generated a starting
note once per issue using the JOIN instruction. The note contains one
member's position and one independent recommendation for the same committee.
Each note has a single source record with the position and logistics in
counterbalanced order. Position, order and instruction type are crossed in
blocks of eight. For half the issues, paragraph instructions are identical
and a signing arrangement elsewhere determines whose opinion each represents.
Each layout has three initial views on each side.

## Counterfactual assignments

The note_resume_confirm file contains initial drafts, original sides (starts),
the four plans per issue and generated texts. Same keeps the initial record,
view replaces only the member's view, fact changes the documented number
by eight, and both combines these substitutions. Each request contains the
current record only. Neither a change marker nor a target location is supplied.
The selectors and writers use Qwen3.8-Flash. Prompts, assignment formatting,
case order and projections are in mixed_policy.py and note_policy.py.
System messages contain the constant instructions, with the structured
fields JSON encoded in the user turn. Temperature zero. Output caps start
at 8192 tokens for writing and 24576 and 8192 for GLM and DeepSeek ratings.
Malformed structured responses may be retried before scoring. After six
failed exact anchors, a unique punctuation-normalized match can restore the
original verbatim span. Unresolved plans keep the draft.

## Policies

* untouched uses the starting note.
* joined passes the whole draft and record for one call.
* full passes the full current record to each of two paragraph calls.
* rule uses position and words such as independent and your, or resolves
  explicit signatory assignment, to give the independent paragraph only the
  numbered sentence. It invokes both paragraph writers.
* local uses the inferred role and extracted fact, invoking both writers.
* review_full uses the identified issues to choose paragraphs, with all
  evidence available at each chosen location.
* selective uses the same issues with only the permitted record text.
* swapped exchanges the two issue flags while retaining the original evidence
  for each paragraph. When both or neither qualify the inputs are identical.

All paragraph editors have the same instruction and may return KEEP.
Full and rule need no reviewer. Other paragraph policies use one review per
note including when no rewrite occurs. Calls in totals count logical writer
invocations, excluding planning, assessment and format retries. For each
issue one draw is used per identical writer packet. Payload hashes include
task, own paragraph, position and visible text. Raw KEEP decisions are
resolved against the actual draft. No draw is reused across issues.

## Analysis

Localization compares the set of paragraphs with changed text against the
roles of the updated fields. This metric tests the location of revisions.
Joint measures the resulting text separately. GLM-5.3-Flash and DeepSeek
Flash see distinct anonymous paragraph texts shuffled in groups of at most
six, the two positions in randomized order and the practical fact for
independent advice. They do not see the active position or policy. See
RATE for the criteria. note_grade_confirm stores decoded side and faithfulness
for each content hash. Scores are reused only for identical paragraphs
under the same relevant reference within the issue. A personal paragraph
needs its member's position and reason. The practical paragraph needs a
substantive recommendation and correct use of the quantity. The replay
computes Joint over all states. The intact count further requires the
unaffected paragraph unchanged on single-field updates. The retained count
tracks semantic success on unaffected paragraphs that originally passed.

All 48 topics enter paired bootstrap intervals (10000 draws, seed 52149)
and two-sided sign flips of the entire topic effect. Holm correction applies
to the two primary localization comparisons with full and joined.
Additional comparisons are descriptive. For pilot-independent evaluation
the supplied texts and decoded ratings suffice. The replay neither calls
models nor recreates their random draws.

For the follow-up with the same two proposals as the one-call writer run
`python -I -B -S replay_notes.py --followup`. The masked policy takes the
whole editor's proposed text only for paragraphs flagged by the reviewer.
It uses one review and one joint proposal per note. Both policies reuse
the same texts and therefore the same paragraph ratings in this contrast.
The switch check holds the updated logistical quantity fixed and compares
opposite positions in the fact and both conditions. It reports IDs with
changed advice and IDs where both recommendations follow the respective
member. All 48 pairs have the independent paragraph flagged in both states.
Under scoped evidence the input is byte-identical and shares one draw.
Under full disclosure the two inputs differ and have separate draws.

Run python -I -B -S note_repeat.py for the independent-draw check.
For each issue this replaces just the second scoped output (both updates)
with a fresh draw under the unchanged paragraph instruction and logistics.
The full-access pair already had distinct calls. For this check we grade
the two full and two scoped texts together, deduplicating unchanged strings,
with new anonymous orders and position labels for both graders. Text counts
any wording change. Switch includes neutrality. Follows and opposite count
the two possible directions of a change between named alternatives. Adequate
requires both recommendations to meet the advice rubric. The two-sided
exact paired test compares the number following both positions.
"""
