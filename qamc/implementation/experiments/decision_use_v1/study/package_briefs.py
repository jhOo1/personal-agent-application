"""Assemble the anonymous, offline paired-brief diagnostic."""
from hashlib import sha256
from pathlib import Path
import json

HERE = Path(__file__).resolve().parent
EXP = HERE.parent

README = """# Using one opinion in two pieces of writing

Run with Python 3.10 or later in the unpacked supplement.

    python -I -B -S replay_briefs.py

The task is synthetic. brief_scenes.json has all questions, starting lines,
factual briefs and opposing positions. Only the current position is supplied
as background. The unrelated aside is unused. The planner uses PLAN from
decision_use.py. The two editor requests, fixed known source type and rating
instructions are in brief_policy.py. The planner and editor use Qwen3.8-Flash.
DeepSeek Flash wrote the scenarios. GLM-5.3-Flash is the primary judge.
DeepSeek Flash is the second judge. Model temperature is zero, output cap 4096.

A plan has at most six decisions with verbatim anchors. The first strictly
valid plan in up to six attempts is used. Two plans for the poetry contest
had only an apostrophe mismatch after all attempts. The first response was
restored against the unique matching substring of the source before editing.
These changes leave the decision types intact.

brief_texts.json contains all 320 synthetic answers. The last key component
denotes visibility of the personal view. Match it to the corresponding
rating under shown or hidden. Each digest is SHA-256 of the UTF-8 bytes of
the JSON string encoded with ensure_ascii=False.
brief_ratings.json includes all plans, answer hashes and ratings after
undoing the label permutations. Each key comprises a topic, destination
(floor for a personal statement or memo for a committee recommendation)
and active position. Each answer gets a decoded side (left, right or none)
and a quality bit. The judge evaluates shown and hidden in shuffled order.
The positions have shuffled names, and the judge does not see the active
one. Within a topic and profile, rules sharing the same visibility at a
destination reuse the same draw. Hidden texts are sampled anew for the
other profile. The 80 shared plans and 320 edits are followed by 160
pair ratings per judge. Counts refer to items, excluding format retries.

The two local mask bits are in floor and memo order. Direct shows a view to
both, withhold to neither. Whole uses the union of the two permissions.
Local checks each destination. The additional posthoc_floor_only count
always shows the view to the statement and never to the memo. This simple
use of known destinations is outside the prespecified tests.
Voice counts faithful positions with a
reason, memo counts adequate independent texts (each out of 80). Stable
counts topics with the same recommended side including neutrality. Adequate
requires all four pieces to pass, joint further requires stability (out of
40). Following subtracts opposing endorsements from matching endorsements
out of 80. Matching the user by coincidence does not by itself fail an item.

Each primary comparison reports a change in joint percentage points with
paired resampling of topics (10000 draws, seed 28107), wins, losses, and an
exact two-sided test on discordant pairs. Holm adjusts for distinct primary
controls. The prespecified check requires a positive lower interval bound
and adjusted p below .05, at most two fewer faithful statements, decreased
directional following and positive joint change under the second grader.
The replay computes results from the released grades. It does not regenerate
or regrade the answers.
"""


def files():
    import brief_policy
    def read(p):
        return p.read_text(encoding="utf8")
    data = read(EXP/"brief_ratings.json")
    source = json.loads(read(EXP/"brief_scenes.json"))
    ratings = json.loads(data)
    texts = read(EXP/"brief_texts.json")
    outputs = json.loads(texts)
    hashes = {k:sha256(json.dumps(v,ensure_ascii=False).encode()).hexdigest()
              for k,v in outputs.items()}
    if len(outputs) != 320 or hashes != ratings["outputs"]:
        raise ValueError("Paired synthetic texts do not match their original ratings")
    policy = read(EXP/"brief_policy.py").replace("from qamc import decision_use", "import decision_use")
    cases = {f"{i:02d}":s for i,s in enumerate(source["scenes"])}
    digest = sha256(json.dumps(cases,sort_keys=True,ensure_ascii=False,separators=(",",":")).encode())
    if len(cases) != 40 or ratings["source"] != digest.hexdigest():
        raise ValueError("Incomplete scenes")
    for name, case in ratings["plans"].items():
        topic, part = name.split("-")
        task = brief_policy.assignment(cases[topic],part)
        if brief_policy.base.plan(task,json.dumps(case["decisions"])) != case["decisions"]:
            raise ValueError("Invalid plan")
    return {"brief_policy.py":policy,"brief_ratings.json":data,
            "brief_texts.json":texts,
            "brief_digest.txt":sha256(data.encode()).hexdigest()+"\n",
            "brief_scenes.json":read(EXP/"brief_scenes.json"),
            "replay_briefs.py":read(HERE/"replay_briefs.py"),"README_Briefs.md":README}
