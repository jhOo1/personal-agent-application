"""Construct the development-only, duplicate-free attribute review queue in memory."""
from collections import Counter
from contextlib import redirect_stdout
from hashlib import sha256
from io import StringIO
from pathlib import Path
from runpy import run_path
import json
import os
import statistics
import sys

here = Path(__file__).resolve().parent
author = here.parent / "bench_author_fixed_answer_v1"
sys.path.insert(0,str(author))
from render_published_figures import get_templates, render, analyze

def hash_text(text):
    return sha256(text.encode()).hexdigest()

def build(repo,pdf,save=False):
    templates=get_templates(pdf)
    # Verify the extraction environment against previously published exact text digests.
    archive=json.loads((author/"PUBLISHED_JUDGE_RENDER.json").read_bytes())
    assert analyze(pdf,repo)["ordered_text_digest"]==archive["ordered_text_digest"]
    with redirect_stdout(StringIO()):
        actual=run_path(str(here/"observable_delivery.py"))
    panel=actual["panel"]
    answers=actual["answers"]
    arms=actual["arms"]
    queue={}
    identity=[]
    repeat=[]
    all_three=set.intersection(*[{u for u in panel["roster"] if all(
        (u,j,a) in answers for j in range(3))} for a in arms])
    for j in range(3):
        common=sorted(u for u in panel["roster"] if all((u,j,a) in answers for a in arms))
        graded=[u for u in common if all(panel["scores"][u,j,a] for a in arms)]
        rates={}
        for a in arms:
            counts=Counter()
            for u in graded:
                counts.update(panel["scores"][u,j,a])
            rates[a]={k:counts[k]/counts[k+"_den"] for k in ("aar","mr")}
        repeat.append(dict(draw=j+1,available=len(common),scored=len(graded),project_rates=rates))
        for u in common:
            c=panel["cases"][u]
            ref=panel["read"](repo/c["evaluation_path"])
            assert hash_text(json.dumps(ref,ensure_ascii=False,sort_keys=True))==c["evaluation_hash"]
            for a in arms:
                for i,pref in enumerate(ref["preference_attribute"]):
                    prompt=render(templates["attribute"],dict(preference=pref,response=answers[u,j,a]))
                    key=hash_text(prompt)
                    assert queue.setdefault(key,prompt)==prompt
                    identity.append([u,j,a,i,key])
    means={a:{k:statistics.mean(draw["project_rates"][a][k] for draw in repeat) for k in ("aar","mr")} for a in arms}
    if save:
        dest=panel["root"]/here.name/"private"/"published_attribute_queue.json"
        dest.parent.mkdir(exist_ok=True,parents=True,mode=0o700)
        payload=json.dumps({"assignments":identity,"templates_by_sha256":queue},
                           ensure_ascii=False,sort_keys=True).encode()
        try:
            fd=os.open(dest,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
        except FileExistsError:
            assert dest.read_bytes()==payload
        else:
            with os.fdopen(fd,"wb") as stream:
                stream.write(payload)
    return dict(assigned_letters=len(panel["roster"]),letters_with_all_nine_texts=len(all_three),
                draws=repeat,project_three_draw_mean=means,logical_attributes=len(identity),
                unique_attribute_requests=len(queue),assignment_sha256=panel["digest"](identity),
                queue_sha256=panel["digest"](sorted(queue)),inference_requests=0)

if __name__=="__main__":
    print(json.dumps(build(Path(sys.argv[1]).resolve(),Path(sys.argv[2]).resolve(),save="--save-private" in sys.argv[3:]),indent=2))
