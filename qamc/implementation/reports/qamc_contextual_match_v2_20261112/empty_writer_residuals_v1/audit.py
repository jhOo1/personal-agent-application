"""Collect matched development answers and available first exact-wire judge reasons privately."""
import io
import json
import re
import sys
from contextlib import redirect_stdout
from pathlib import Path
from runpy import run_path

here = Path(__file__).resolve().parent
import compare as c
import completion as comp

def dominates(a,b):
    return all(x>=y for x,y in zip(a,b)) and a!=b

rows = c.READ(here.parent/"b2_diet_query_specialist_replay_v1/QWEN_WRITER_CORRECTION.json")["rows"]
# Fixed exposed development residuals from the previously published nine-task audit.
suffixes = ("explicit/083","explicit/112","explicit/149","implicit/115","implicit/117","pa_transfer_20261109/170973f712068b817d5a")
target = {r["task_history"]:r for r in rows}
base = c.READ(c.ROOT/"b2_direct_packet_v1/private/FROZEN.json")
cards = {u:v for u,v in base["cards"].items() if v["domain"]=="RPEval"}
histories,families,selected={},{},{}
for u,card in sorted(cards.items()):
    fam=families.setdefault(json.dumps(card["task"],sort_keys=True),len(families)+1)
    key=histories.setdefault(json.dumps([card["task"],card["sources"]],sort_keys=True),len(histories)+1)
    if u.endswith(suffixes):
        r=target[key]
        assert (fam,card["stratum"],card["positions"])==(r["task"],r["stratum"],r["positions"])
        selected[u]=key
assert len(selected)==6
with redirect_stdout(io.StringIO()):
    pin, (_, _, answers, _, _, _) = comp.old.main(completion=comp.capture)
locked=c.READ(comp.PIN)
assert comp.registration(locked)==c.READ(comp.REG) and all(pin[k]==locked[k] for k in ("writers","cohort","service"))
rp=c.AUTHOR["original_rows"](selected)
items={}
jobs={}
for u,key in selected.items():
    card=cards[u]
    text={"rp":rp[u]["answer"],"empty":answers[u,comp.ARM]}
    labels,=re.findall(r"严格符合用户intent[:：]\s*([ABC]+)",card["score_frames"]["DetailedJudge"]["messages"][1]["content"])
    assert dominates(target[key]["scores"]["rp"],target[key]["scores"]["empty"])
    items[u]=dict(key=key,query=card["task"]["query"],sources=list(zip(labels,[s["text"] for s in card["sources"]],strict=True)),answers=text,reasons={})
    for arm,s in text.items():
        for t in c.TRACKS:
            jobs[u,arm,t]=dict(c.AUTHOR["render"](card["score_frames"][t],s),model="qwen3.8-flash")
hits,_=c.search_receipts(jobs,base["service"],set(cards))
for (u,arm,t),wire in jobs.items():
    matches=hits[c.sha(wire)]
    if matches:
        status,raw=c.receipt(c.REPO/matches[0]["path"],wire,base["service"],set(cards))
        if status=="OK":
            parsed=json.loads(raw.strip().removeprefix("```json").removesuffix("```").strip())
            field="match" if t=="DetailedJudge" else "MICRO"
            numerator,denominator=map(int,parsed[field].split("/"))
            row=target[selected[u]]
            assert (numerator,denominator)==(row["scores"][arm][c.TRACKS.index(t)],row["positions"])
            items[u]["reasons"][arm+"_"+t]=raw
out=c.ROOT/here.name/"private"
out.mkdir(mode=0o700,parents=True,exist_ok=True)
(out/"witnesses.json").write_text(json.dumps(list(items.values()),ensure_ascii=False))
print(json.dumps({str(r["key"]):len(r["reasons"]) for r in items.values()}))
