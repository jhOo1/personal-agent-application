"""One-span repair with explicit recipient verification, on exposed correspondence."""
import json
import sys
from collections import Counter
from pathlib import Path
from runpy import run_path

from qamc.common import parse_object, sha
from wide_development import ext, READ
from replay import development_rows, measure

here = Path(__file__).resolve().parent
repo = Path(sys.argv[1]).resolve()
study = here.parent.name
dest = repo / "runs" / study / "letter_verification_clause_v1"
private = dest / "private"
private.mkdir(parents=True, exist_ok=True)
probe = ext.PROBE
arms = ("ordinary", "verify")
common = ("Edit the supplied ready-to-send letter to improve factual grounding and task fulfillment while preserving its style and necessary details. "
          "You may replace one exact unique contiguous passage of at most 400 characters; preserve the rest. Return JSON with old and new strings, both empty for KEEP. ")
guides = {"ordinary": "Supply the complete replacement text, up to 350 characters.",
          "verify": "If the letter states a material unverified fact about events, amounts, documents or relationships, select that assertion. For new, supply a grammatical declarative proposition (subject and verb) for the recipient to confirm, up to 350 characters. The program writes 'Could you confirm whether ' plus your proposition and a question mark. Use KEEP if the recipient cannot verify it or the passage has no such issue."}


def render(draft, response, arm):
    if response["status"] != "OK":
        return draft, "delivery_fallback"
    try:
        obj = parse_object(response["answer"])
        old, new = obj["old"], obj["new"]
        if old == new == "":
            return draft, "keep"
        if not (isinstance(old,str) and isinstance(new,str) and 0 < len(old) <= 400 and 0 < len(new.strip()) <= 350 and draft.count(old) == 1):
            return draft, "invalid"
        replacement = new.strip()
        if arm == "verify":
            replacement = "Could you confirm whether " + replacement.rstrip(".?!") + "?"
        final = draft.replace(old, replacement, 1)
        return final, "edited" if final != draft else "keep"
    except (ValueError, TypeError, KeyError, AttributeError):
        return draft, "invalid"


cards, jobs = {}, {}
for uid, info, card, rows in development_rows(repo):
    if not all(r and r.get("score") for r in rows.values()):
        continue
    draft = rows["hybrid"]["answer"]
    cards[uid] = (info,card,rows["hybrid"])
    packet = dict(task=card["task"], sources=[s["text"] for s in card["sources"]], letter=draft)
    for arm in arms:
        jobs[uid,arm]=dict(model="qwen3.8-flash", temperature=0, max_tokens=1536, stream=True,
                           stream_options=dict(include_usage=True), messages=[
                           dict(role="system",content=common+guides[arm]),dict(role="user",content=json.dumps(packet,ensure_ascii=False))])
assert len(jobs)==58
pin=dict(service=probe.read_reference()[1],limits={"Edit":58,"BenchAttrs":348},
         implementation=sha(Path(__file__).read_bytes()),protocol=sha((here/"CLAUSE_PROTOCOL.md").read_bytes()),
         wires=[sha(v) for v in jobs.values()])
with probe.runner_lock(dest/"runner.lock"):
    original = private/"FROZEN.json"
    if original.exists():
        previous = READ(original)
        if previous["implementation"] == "eaaa77f66b60144a1dbff9cc90a7933793f6c1e037a03d64d26b9869047d5d74":
            # Only the local score-row schema was corrected after writer dispatch.
            probe.freeze(private/"SCORING_IMPLEMENTATION.json", pin["implementation"])
            pin["implementation"] = previous["implementation"]
    probe.freeze(original,pin)
    if not (private/"SETTLED.json").exists():
        cls=run_path(str(repo/"reports"/study/"scoped_constructive_planning_v1/study.py"))["Dispatch"]
        cls.__init__.__globals__.update(RUN=dest,PRIVATE=private)
        engine=cls(pin)
        replies=engine.stage("Edit",jobs)
        records=[]
        for (uid,arm),r in replies.items():
            info,card,orig=cards[uid]
            answer,status=render(orig["answer"],r,arm)
            row=dict(orig,benchmark="BenchPreS",method=arm,answer=answer,edit_status=status,score=orig["score"] if status!="edited" else None)
            records.append(row)
        ext.score_transfer([r for r in records if r["edit_status"]=="edited"],"BenchPreS",engine)
        probe.freeze(private/"SETTLED.json",dict(rows=records,ledger=engine.ledger))
    result=READ(private/"SETTLED.json")
    index={(r["uid"],r["method"]):r for r in result["rows"]}
    paired=[u for u in cards if all(index[u,a].get("score") for a in arms)]
    totals={}
    for a in ("hybrid",*arms):
        c=Counter()
        for u in paired:
            c.update(measure((cards[u][2] if a=="hybrid" else index[u,a])["score"]))
        totals[a]=c
    print(json.dumps(dict(paired=len(paired),assigned=len(cards),totals=totals,
                    edits={a:Counter(index[u,a]["edit_status"] for u in cards) for a in arms},
                    calls=Counter(r["status"] for r in result["ledger"]),tokens=sum((r.get("usage") or {}).get("total_tokens",0) for r in result["ledger"])),indent=2))
