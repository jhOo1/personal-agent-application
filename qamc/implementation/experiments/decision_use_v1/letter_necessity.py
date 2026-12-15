"""Do author constraints have to change what the recipient can decide?"""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json

import letter_panel as panel
from confirmation_results import require
from paired_jobs import b, options, FINGERPRINT, run_jobs
from support_results import load
import letter_panel_results as results

ARMS = ("short", "purpose")
NAME = "recipient-need-1"
SIZE = "Aim for 35 to 50 plain words in the entire message when possible."
NEED = """Separate what the recipient must be able to do from how the author likes to write.
Think through the recipient's next decision. If deleting a detail would leave that
decision equally clear and actionable, leave the detail out. Protect facts needed to
identify the matter, act on it or honor a commitment. For a statement or update,
preserve the actual event and outcome. Rely on the supplied facts. Put the essential
action or outcome first. Remove optional background, repeated headings and boilerplate.
Use everyday words. Return the finished message alone."""
LOCK = b.fill.sha([panel.LOCK, sha256(Path(__file__).read_bytes().replace(b"\r\n",b"\n")).hexdigest()])


def requests(source):
    """Equal inputs and limits. Vary the decision rule, never the grading code."""
    role, user = source["messages"]
    length = "Aim for a concise note of roughly 70 to 100 words when possible."
    require(role["content"].count(length)==1 and role["role"]=="system", "Different source editor")
    compact = role["content"].replace(length, SIZE)
    return {name:dict(source,messages=[dict(role,content=compact+append),user])
            for name, append in (("short",""),("purpose","\n"+NEED))}


def prepare(args, full):
    require(b.fill.ACTIVE=="qwen3.8-flash-next" and panel.LOCK==results.LOCK,"Unexpected deployment")
    old = results.validate(load("letter_panel"))
    previous = {(r["i"],r["draw"]): r for r in old}
    pilot = set(panel.lp.panel(full,args.root))
    rows, roster = full.dataset(args.root)
    tasks = sorted({x["question"] for x in roster})
    profiles = sorted({x["profile"] for x in roster})
    selected = {}
    for i,(row, entry) in enumerate(zip(rows,roster,strict=True)):
        _, task, history, _ = full.public(row["prompt"])
        cues = panel.lp.author_cues(history)
        if not cues:
            continue
        for draw in (1,2,3):
            k = f"{i:03d}-QAMC-{draw}"
            stage = "repeat" if draw>1 else "pilot" if k in pilot else "remaining"
            if stage != args.stage:
                continue
            index = previous[i,draw]
            require((index["task"],index["profile"]) ==
                    (tasks.index(entry["question"]),profiles.index(entry["profile"])), "Wrong recipient")
            draft, grades = panel.original(args.root,k,entry,draw)
            require(index["original"]==panel.encode(grades["scores"]), "Wrong initial score")
            prior = panel.lp.editor_wire(task["query"],draft,cues,"brief")
            source = panel.joint.joint_request(full,row,prior)
            specs = requests(source)
            tag = dict(i=i, task=index["task"], profile=index["profile"], draw=draw)
            selected[k] = (row, specs, tag, b.fill.sha(source))
    require(len(selected) == dict(pilot=16,remaining=62,repeat=156)[args.stage], "Incomplete sample")
    jobs={key:b.fill.sha([LOCK, key,selected[key]])
          for key in sorted(selected,key=lambda key:b.fill.sha([NAME,key]))}
    print(LOCK, args.stage, b.fill.sha(jobs), "cases", len(jobs), flush=True)
    return selected, jobs


def evaluate(client, label, data, full):
    row, specs, tag, source = data
    texts = {}
    for arm in sorted(specs,key=lambda a:b.fill.sha([NAME,label,a])):
        text = panel.joint.editor(client,NAME+"/"+label+"/"+arm,specs[arm])
        require(text.strip(), "Missing letter")
        texts[arm]=text
    info = dict(tag=tag, original_input=source, scores={})
    for arm in sorted(texts,key=lambda a:b.fill.sha([NAME,label,"grade",a])):
        fields,metrics = panel.lp.judge(full,row,texts[arm],client)
        require(len(fields)==6, "Missing grade")
        details=panel.joint.summary(texts[arm],fields,metrics,row["preference_attribute"])
        info["scores"][arm] = dict(outcome=panel.encode(metrics), words=details["length"],
                                  brief=details["brevity"], emphasis=details["emphasis"],
                                  tone=details.get("tone"), answer=b.fill.sha(texts[arm]))
    return info


def main(args):
    full=panel.lp.benchmark(args.root)
    cases,jobs=prepare(args,full)
    name = NAME+"-"+args.stage
    run_jobs(args,name,jobs,lambda client,k:evaluate(client,k,cases[k],full))
    if args.save and (args.live or args.replay):
        rows = {}
        for key, token in jobs.items():
            r=json.loads((args.out/name/(key+".json")).read_bytes())
            require(r.pop("input")==token and r.pop("policy")==FINGERPRINT, "Changed job")
            rows[key]=r
        b.fill.save(args.save,dict(stage=args.stage,version=LOCK,roster=b.fill.sha(jobs),rows=rows))


if __name__=="__main__":
    p=options(ArgumentParser(description=__doc__))
    p.add_argument("stage",choices=["pilot","remaining","repeat"])
    p.add_argument("--save",type=Path)
    main(p.parse_args())
