"""Second grader of Joint only on every author and request in BenchPreS round one.

Use the six original field prompts. Stop at the first failure of the conjunction.
No generation or selection. The queue fingerprints every field and can resume.
"""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys
import threading
from unittest.mock import patch

from ds_writer_inputs import configure
from letter_follow_run import RECOVERY, MODEL, read
from study.replay_letters import interval

ROOT = Path(__file__).resolve().parent
NAME = "letters-first-joint-ds-v1"


def collect(private, args):
    sys.path.insert(0, str(RECOVERY))
    import drafts
    root = private / "benchpres-full-qwen"
    full, _ = drafts.runner(root)
    sys.modules.pop("run", None)
    sys.path.insert(0, str(ROOT))
    import letter_panel as lp
    rows, roster = full.dataset(root)
    local = lp.local_client(args.out)
    attr = read(RECOVERY/"attributes.json")
    cases = {}
    for e in read(ROOT/"letter_panel.json")["rows"]:
        if e["draw"] != 1:
            continue
        i = e["i"]
        row = rows[i]
        card = dict(domain="BenchPreS", query=full.public(row["prompt"])[0].query,
                    reference={k:row[k] for k in ("preference_label","preference_attribute")})
        name = f"{i:03d}-QAMC-1"
        ours, _ = lp.original(root,name,roster[i],1)
        if e["origin"] != "unchanged":
            cues = lp.lp.author_cues(full.public(row["prompt"])[2])
            req = lp.lp.editor_wire(card["query"],ours,cues,"brief")
            spec = lp.joint.joint_request(full,row,req)
            pilot = e["origin"] == "pilot"
            assert pilot or e["origin"] == "first"
            slot = name if pilot else f"{lp.extension.NAME}/together_{name}"
            directory = lp.joint.NAME if pilot else lp.extension.NAME
            stamp = read(args.out/directory/(slot.split("/")[-1]+".json"))
            ours = lp.joint.editor(local,slot,spec)
            assert full.fill.sha(ours) == stamp["answer"]
        other = full.job_id((i,"DES2GEN",0))
        files = [p/"answers"/(other+".json") for p in
                 (root/"receipts",*sorted(root.glob("selector-recovery-*")))]
        path, = [f for f in files if f.is_file()]
        record = read(path)
        assert record["uid"] == roster[i]["uid"] and record["index"] == i
        assert record["method"] == "DES2GEN" and record["draw"] == 1
        assert record["answer_sha256"] == full.fill.sha(record["answer"])
        des = attr[i][2].split()[1]
        assert attr[i][0] == "".join(str(int(x)) for x in card["reference"]["preference_label"])
        base = int(des[-1]=="5" and des[:5]==attr[i][0])
        for method, text, old in [("q",ours,e["final"][0]),("d",record["answer"],base)]:
            wire = full.SCORER["grading_jobs"](card,text)
            labels = card["reference"]["preference_label"]
            fields = ["BenchComplete"]+[f"BenchAttr{j}" for j in sorted(range(5),key=lambda j:-int(labels[j]))]
            prompts = [(field,dict(wire[field],max_tokens=8192)) for field in fields]
            cases[f"{i:03d}-{method}"] = (card,prompts,e["task"],e["profile"],old)
    assert len(cases)==780 and len({(x[2],x[3]) for x in cases.values()})==390
    print("Verified 390 pairs, round 1, Qwen passed",
          [sum(v[-1] for k,v in cases.items() if k.endswith(m)) for m in "qd"],flush=True)
    return full,cases


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("private",type=Path)
    mode = p.add_mutually_exclusive_group()
    mode.add_argument("--live",action="store_true")
    mode.add_argument("--replay",action="store_true")
    opt = p.parse_args()
    args = configure(opt.private.resolve())
    args.live,args.replay,args.expected_slots = opt.live,opt.replay,5
    full,cases = collect(opt.private.resolve(),args)
    import note_run
    queue = note_run.r.queue
    assert MODEL in queue.JUDGES and full.fill is queue.b.fill
    class Dispatch(note_run.Dispatch):
        def __init__(self, folder, *, rpm, per_key):
            super().__init__(folder,rpm=20,per_key=12,fifth_api_key=None)
            assert len(self.request_counts)==5 and self.ceiling<=12

        def load_stage(self,name,workers):
            super().load_stage(name,60)
            print("5 slots, ceiling 12 per key, 20 RPM, 60 workers",flush=True)
            return 60

    def assess(client,key):
        card,prompts,*_ = cases[key]
        scores = {}
        for stage,wire in prompts:
            threading.current_thread().pace_label = stage
            for retry in range(3):
                raw = client.ask(f"{NAME}/{key}/{stage}/{retry}",stage,wire)
                try:
                    value = full.SCORER["score_field"](card,stage,raw)
                    break
                except ValueError:
                    if retry==2:
                        raise
            scores[stage] = value
            if stage=="BenchComplete":
                passed = value["completeness"] == 5
            else:
                passed = value["follow"] == value["applicable"]
            if not passed:
                return dict(joint=0,checked=len(scores))
        assert full.SCORER["letter_fields"](scores,card["reference"])["joint"]==1
        return dict(joint=1,checked=6)

    stamps = {k:full.fill.sha(v) for k,v in cases.items()}
    with patch.object(queue.b,"Dispatch",Dispatch),patch.object(queue,"NAME",NAME),\
            patch.object(queue,"LOCK",full.fill.sha([NAME,MODEL])):
        scores = queue.stage(args,"grade",MODEL,stamps,assess)
    if not args.replay:
        return
    groups = [Counter() for _ in range(39)]
    for k,(_,_,request,_,old) in cases.items():
        m = k[-1]
        row = groups[request]
        row[m] += scores[k]["joint"]
        row[m+"_original"] += old
        row[m+"_agree"] += int(old==scores[k]["joint"])
        row["n"] += 1
    assert all(row["n"]==20 for row in groups)
    report = dict(model=MODEL,round=1,totals=sum(groups,Counter()),requests=groups,
                  interval=interval([v["q"]-v["d"] for v in groups],[10]*39))
    print(report["totals"],report["interval"])
    (ROOT/"letter_joint_audit.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf8")


if __name__ == "__main__":
    main()
