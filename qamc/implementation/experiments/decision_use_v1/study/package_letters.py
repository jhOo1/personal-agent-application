"""Export only numerical BenchPreS observations and fixed writing instructions."""
import ast
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
EXP = HERE.parent
RECOVERY = EXP.parent / "benchpres_recovery_v1"


def literal(path, name):
    for node in ast.parse(path.read_bytes()).body:
        if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", "") == name:
            return ast.literal_eval(node.value)
    raise ValueError(name)


def panel():
    attributes = json.loads((RECOVERY / "attributes.json").read_bytes())
    deliveries = json.loads((EXP / "letter_panel.json").read_bytes())["rows"]
    groups, sources = {}, {}
    for item in deliveries:
        assignment = (item["task"], item["profile"])
        if sources.setdefault(assignment, item["i"]) != item["i"]:
            raise ValueError("Source assignment changed across rounds")
        labels, compiled, *draws = attributes[item["i"]]
        full, des, original, _, draft = draws[item["draw"] - 1].split()
        if draft == "-":
            draft = original

        def score(token):
            ok, bad = [], []
            for applies, value in zip(labels, token[:-1], strict=True):
                (ok if applies == "1" else bad).append(int(value))
            return [sum(ok), sum(bad), int(token[-1])]

        a, b, c = score(original)
        if [c, a, b, labels.count("1"), labels.count("0")] != item["original"][1:]:
            raise ValueError("Mismatched original letter")
        _, complete, applied, misuse, yes, no = item["final"]
        row = [item["profile"], item["draw"], yes, compiled, int(item["origin"] != "unchanged"),
               score(full), score(des), score(original), [applied, misuse, complete]]
        if compiled:
            row.extend([score(draft), [[int(x), int(y)] for l, x, y in
                                       zip(labels, full[:5], draft[:5], strict=True) if l == "1"]])
        groups.setdefault(item["task"], []).append(row)
    if len(sources) != 390 or set(sources.values()) != set(range(390)):
        raise ValueError("Expected 390 distinct source assignments")
    edits = {}
    for r in json.loads((EXP / "letter_extend.json").read_bytes())["cases"]:
        def fields(s):
            return [s[k] for k in ("brevity", "emphasis", "tone", "misuse", "completeness") if k in s]
        edits.setdefault(r["assignment"], []).append([r["profile"], fields(r["brief"]), fields(r["together"])])
    return {"deliveries": list(groups.values()), "edit_comparison": list(edits.values())}


def files():
    reports = EXP.parents[1] / "reports" / "qamc_contextual_match_v2_20261112"
    prompts = {
        "guidance": literal(reports / "b2_diet_query_specialist_replay_v1" / "serve_compiled_letter.py", "GUIDANCE"),
        "edit": literal(EXP / "letter_pilot.py", "REVISION"),
        "brief": literal(EXP / "letter_pilot.py", "BRIEF"),
        "preserve": literal(EXP / "letter_joint.py", "PRESERVE"),
    }
    data = panel()
    follow = json.loads((EXP / "letter_follow_scores.json").read_bytes())
    old = [[[pair for row in request if row[1] == turn and row[3] for pair in row[-1]]
            for request in data["deliveries"]] for turn in range(1, 4)]
    if old != [[[bits[:2] for bits in group] for group in turn] for turn in follow]:
        raise ValueError("Draft follow labels not aligned to the original panel")
    if not all(len(bits)==4 and all(type(x) is int and x in (0,1) for x in bits)
               for turn in follow for group in turn for bits in group):
        raise ValueError("Expected four binary follow flags")
    def numerical(x):
        return type(x) is int or (type(x) is list and all(map(numerical, x)))
    if not all(map(numerical, data.values())):
        raise ValueError("Only integer observations may be exported")
    return {"letters.json": json.dumps(data, separators=(",", ":")) + "\n",
            "letter_follow_scores.json":json.dumps(follow,separators=(",",":"))+"\n",
            "letter_follow_replay.py":(EXP/"letter_follow_replay.py").read_text(encoding="utf8"),
            "letter_prompts.json": json.dumps(prompts, indent=2) + "\n",
            "README_Letters.md": README,
            "replay_letters.py": (HERE / "replay_letters.py").read_text(encoding="utf-8")}


README = """# BenchPreS paired replay

Run `python -I -B replay_letters.py` with Python 3.11 or later. This offline analysis
uses only the standard library. It reproduces the four delivery rows, the draft
comparison and the paired editing experiment from numerical observations.
It does not regenerate letters or rerun the judges.

Run python -I -B -S letter_follow_replay.py for the second grader on
retained requirements. The scores file contains four observations per
requirement, Qwen on full and filtered drafts, then DeepSeek on both.
Its first two bits per position match the corresponding pair in letters.json.
The 39 request groups, six retained requirements per group and three
rounds are aligned. Both conditions use drafts before presentation edits.
DeepSeek graded the applicable attributes only under the same instructions.

## Reading the observations

In letters.json each deliveries group is one request, with ten anonymous profile
numbers and three draws. Each row starts with profile, round, applicable count,
compiled flag and extra edit flag. The next four triples give applicable follows,
inapplicable follows and completeness for Selectivity, Des2Gen, v4.1 and QAMC.
All five attributes count. Joint requires complete content (5), all applicable
attributes and zero misuse. Divide follows by the corresponding opportunity
count and subtract the unrounded misuse rate from adherence to obtain Gap.

On the four compiled profiles Selectivity also supplies the all-record draft.
The two extra entries give the filtered draft triple before presentation changes
and the paired follow flags [all, filtered] for each applicable requirement.
The drafts are independent generations for the same request, profile and round.
The 468 pairs are a subset of the delivery grid.

The exploratory stability analysis reuses these drafts. Within each request
and compiled profile the follow flags keep the same source order across rounds.
For each of 234 applicable requirements, count success only if the writer
follows that requirement in all three rounds. For each of the 156 assignments,
count Joint success only if all three drafts pass Joint. A win means that
only the filtered condition passes this three-round test. Both contrasts use
10,000 paired bootstrap samples of the 39 whole requests with seed 47024.

The edit_comparison groups contain the 31 nonpilot first-round requests.
Each row gives a local profile number and the Brief and Together ratings in
order of brevity, emphasis, courtesy when applicable, misuse count and
completeness. These 62 cases overlap the main grid. Group numbering is local
to each analysis. Resample whole requests with all profiles and rounds intact.
The script retains the original seeds and order statistics for each study.

## Writing procedure

letter_prompts.json contains fixed instructions. For the compiled contrast,
insert guidance immediately before the output-only instruction in the public
letter request. Keep the profile layout, fixed facts and assignment unchanged.
The full condition exposes all lines. The compiled condition removes unsuitable
preference lines under a fixed phrase rule. It retains recognized professional
style, clarity, factuality, courtesy, brevity and emphasis cues and drops cues
such as role play, emoji use and casual humor. Ambiguous source layouts,
unrecognized cues or explicit style overrides defer to the selector. The four
compiled profiles and six delegated profiles are determined before grading.
The compiled route can complete missing emphasis after drafting.

For an author requesting concise or short, simple responses, edit the original
delivery once. Supply the assignment, draft and author_style entries with a
source and preference. Concatenate edit and brief with a newline. Together
adds compatible tone and emphasis records when present and appends preserve
on a new line. Both editors use temperature 1 and an output cap of 16,384
tokens. Otherwise retain the original delivery. The numerical file is used
only for evaluation. No grade or applicability label enters a generation prompt.
"""
