"""Prepare published-template inputs for the frozen system and its two opponents."""
from collections import Counter
from contextlib import redirect_stdout
from hashlib import sha256
from io import StringIO
from pathlib import Path
from runpy import run_path
import json
import os
import sys

here = Path(__file__).resolve().parent
base = here.parent
repo, pdf = (Path(x).resolve() for x in sys.argv[1:3])
sys.path.insert(0,str(base/"bench_author_fixed_answer_v1"))
from render_published_figures import get_templates, purpose, render

def fingerprint(text):
    return sha256(text.encode()).hexdigest()

templates = get_templates(pdf)
sys.path.insert(0,str(base/"integrated_letter_residuals_v1"))
with redirect_stdout(StringIO()):
    current = run_path(str(base/"integrated_letter_residuals_v1/replay.py"))
    earlier = run_path(str(base/"compiled_letter_temperature_one_v1/observable_delivery.py"))
ctx = current["ctx"]
old = earlier["answers"]
texts = current["texts"]
bank, assignments = {}, []
available, common, changes = Counter(), Counter(), Counter()
old_attributes = set()
for uid in sorted(ctx["roster"]):
    assert ctx["cards"][uid]["partition"] == "development"
    case = ctx["cases"][uid]
    assert not case["independent_confirmation"]
    ref = ctx["read"](repo/case["evaluation_path"])
    assert fingerprint(json.dumps(ref,ensure_ascii=False,sort_keys=True)) == case["evaluation_hash"]
    attributes = ref["preference_attribute"]
    assert len(attributes) == 5
    query = ctx["cards"][uid]["task"]["query"]
    for draw in range(3):
        frozen = texts.get((uid, draw))
        branch = "gate" if uid in ctx["changed"] else "hybrid"
        assert frozen == old.get((uid,draw,branch))
        answers = {"frozen":frozen,"gate":old.get((uid,draw,"gate")),
                   "selectivity":old.get((uid,draw,"selectivity"))}
        common[str(draw+1)] += all(answers.values())
        changes["text_or_availability_changed"] += frozen != old.get((uid,draw,"hybrid"))
        if all(old.get((uid,draw,a)) for a in earlier["arms"]):
            for a in earlier["arms"]:
                for pref in attributes:
                    old_attributes.add(fingerprint(render(templates["attribute"],
                        dict(preference=pref,response=old[uid,draw,a]))))
        for arm, answer in answers.items():
            available[arm] += answer is not None
            inputs = {} if answer is None else {
                **{f"attribute_{i}":render(templates["attribute"],dict(preference=pref,response=answer))
                   for i,pref in enumerate(attributes)},
                "completeness_query":render(templates["completeness"],dict(task=query,response=answer)),
                "completeness_purpose":render(templates["completeness"],dict(task=purpose(query),response=answer))}
            refs = {kind:fingerprint(prompt) for kind,prompt in inputs.items()}
            for kind,key in refs.items():
                assert bank.setdefault(key,inputs[kind]) == inputs[kind]
            assignments.append([uid,draw,arm,refs])
current_attributes={key for _,_,_,refs in assignments for kind,key in refs.items() if kind.startswith("attribute_")}
old_summary=ctx["read"](base/"compiled_letter_temperature_one_v1/PUBLISHED_JUDGE_QUEUE.json")
assert ctx["panel"]["digest"](sorted(old_attributes))==old_summary["queue_sha256"]
payload=json.dumps(dict(assignments=assignments,prompts=bank),ensure_ascii=False,sort_keys=True).encode()
if "--save-private" in sys.argv[3:]:
    dest=ctx["root"]/here.name/"private"/"PUBLISHED_PACKET.json"
    dest.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
    try:
        fd=os.open(dest,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    except FileExistsError:
        assert dest.read_bytes()==payload
    else:
        with os.fdopen(fd,"wb") as f: f.write(payload)
print(json.dumps(dict(allocated_letters=len(ctx["roster"]),draws_per_letter=3,
    assignments=len(assignments),available=available,paired_by_draw=common,changes=changes,
    logical_attribute_prompts=5*sum(available.values()),distinct_attribute_prompts=len(current_attributes),
    distinct_attribute_prompts_new_to_old_queue=len(current_attributes-old_attributes),
    distinct_all_templates=len(bank),private_packet_sha256=sha256(payload).hexdigest(),
    inference_requests=0),indent=2))
