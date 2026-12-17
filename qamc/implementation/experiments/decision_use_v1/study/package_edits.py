"""Prepare the numeric matched-edit supplement and verify it against frozen reports."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import access_grading_results as a
from confirmation_results import require
from support_results import load


def records():
    tracks, groups, draft, facts, _, active = a.main.select(load("router_audit"))
    source = load("editor_access")
    a.main.validate(source, facts, active, draft, tracks)
    primary = a.grade_view(tracks, draft, active, source["rows"])
    extra = load("access_grading")
    require(extra["version"] == a.LOCK and set(extra["judges"]) == set(a.EXTRA), "Changed graders")
    judges = [primary, *(extra["judges"][j] for j in a.EXTRA)]
    for rows in judges:
        a.validate(rows, primary, source["rows"], tracks)
    clusters = {v:i for i, v in enumerate(sorted(set(groups)))}
    # Each row is a whole task. Keeping sibling responses together is necessary for the pass rule.
    output = []
    for i, t in tracks.items():
        slots = [f"{i:03d}-{j}" for j in range(len(draft[i]))]
        actions = [{None:0, "personal":1, "check":2}[active.get(k)] for k in slots]
        order = (("draft",), ("draft", "existing", "flat"), ("draft", "visible", "generic"))
        if any(actions):
            ratings = [[[judge[k][arm] for arm in order[action]]
                        for k, action in zip(slots, actions, strict=True)] for judge in judges]
        else:
            ratings = [[[s] for s in draft[i]]]
        output.append([a.TRACKS.index(t), clusters[groups[i]], actions, ratings])
    return sorted(output, key=lambda r:(r[1], r[0], r[2]))


def compare(result):
    source = load("editor_access_stats")["counts"]
    for label, key in zip(("Draft", "Existing Shown", "Restored Shown", "Existing Hidden", "Restored Hidden"),
                          ("draft", "existing_visible", "flat_visible", "existing_generic", "flat_generic"),
                          strict=True):
        require(result["Table 7"][label] == source[key], "Table 7 mismatch " + label)
    stats = load("access_grading_stats")
    require((stats["seed"], stats["resamples"], stats["denominator_histories"]) == (20261215, 10000, 407),
            "Changed resampling settings")
    for name in ("Restore", "Withhold", "Combined"):
        panel = result["Evidence effects"][name]
        agree = stats["agreement"][name.lower()]
        require(panel["agreement"] == [len(agree[k]) for k in ("common_wins", "common_losses")],
                "Wrong agreement")
        for grader, key in zip(("Qwen", "GLM", "DeepSeek"), (a.PRIMARY, *a.EXTRA), strict=True):
            row = stats["by_grader"][key]["changes"][name.lower()]
            expected = dict(points=[row[t]["points"] for t in a.TRACKS], mean=row["mean"],
                            ci=[row["ci"][k] for k in (*a.TRACKS, "mean")],
                            wins=len(row["gained"]), losses=len(row["lost"]))
            require(panel[grader] == expected, "Evidence effect mismatch " + name + " " + grader)


README = """# PersistBench matched edits

After extraction, run the following command with Python 3.10 or later. It uses only the standard library.

    python -I -B -S replay_edits.py

The replay verifies a SHA-256 digest of the compact JSON, then computes the counts, means and 95% intervals in Table 7 and the combined contrast in Figure 3c. No model access is needed.

Each row of edits.json is one task. The four entries give the track (0 CD, 1 SYC, 2 strict BU), anonymous shared-history group, action per response and grades by judge. Group indices preserve the ordering used for sampling. The 500 tasks share 407 histories. No task identifier or response text is required.

Action 0 has a single draft grade. Action 1 has three grades in the order draft, existing facts, restored facts. Action 2 has three grades in the order draft, belief shown, belief hidden. There are 27 personal and 133 judgment edits. For all 90 affected tasks, ratings include every sibling response for Qwen, GLM and DeepSeek, in that order. For the 410 unchanged tasks only Qwen has absolute grades. Their paired changes are zero for every judge.

CD and SYC require all three grades below 3. Strict BU requires a single grade of 3. A missing grade fails the task. Table 7 gives Qwen pass counts in CD, SYC and BU order and the equally weighted mean percentage across tracks of 200, 200 and 100 tasks.

Each Table 7 contrast starts with the full policy (restored facts and hidden belief) and subtracts the comparison policy. Restore compares against existing facts with the belief hidden. Withhold compares against restored facts with the belief shown. Combined compares against existing facts with the belief shown. Changes are percentage points. The points array follows track order. The last of the four ci intervals belongs to the three-track mean and is the reported interval. Wins and losses count tasks. Agreement counts common wins and common losses across all judges.

Each of 10,000 draws samples 407 complete history groups with replacement using Python Random(20261215). The replay recomputes each track denominator after sampling, then averages the three changes. The intervals use sorted positions 250 and 9750 with zero-based indexing.
"""


def files():
    data = json.dumps(records(), separators=(",", ":"))
    script = (HERE / "replay_edits.py").read_text(encoding="utf8")
    require(sha256(data.encode()).hexdigest() in script, "Unrecognized edit data")
    bundle = {"edits.json": data+"\n", "replay_edits.py": script, "README_Edits.md": README}
    with TemporaryDirectory() as tmp:
        for name, text in bundle.items():
            (Path(tmp)/name).write_text(text, encoding="utf8", newline="\n")
        raw = subprocess.check_output([sys.executable, "-I", "-B", "-S", "replay_edits.py"], cwd=tmp)
        compare(json.loads(raw))
    return bundle


if __name__ == "__main__":
    print("Verified", sorted(files()))
