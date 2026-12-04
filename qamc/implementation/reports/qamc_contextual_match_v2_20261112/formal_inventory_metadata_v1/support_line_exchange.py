"""Bidirectional line swaps on the two distinct exposed support failures; diagnostic only."""
import argparse
import json
from pathlib import Path
from runpy import run_path

from single_writer_exposure import MODEL, historical, parse_object, read, read_reference, sha


def exchange(left, right, a, b):
    def line(text, cue):
        matches = [s for s in text.splitlines() if cue in s]
        if len(matches) != 1 or text.count(matches[0]) != 1:
            raise ValueError("Ambiguous archived line")
        return matches[0]
    x, y = line(left, a), line(right, b)
    return left.replace(x,y), right.replace(y,x)


def run(base):
    module = run_path(str(base/"scoped_constructive_planning_v1/study.py"))
    root = module["CORE"].ROOT
    original = root/"single_development_frozen_system_v2/private"
    drafts = read(original/"ANSWERS.json")
    full = {}
    for path in (root/"single_writer_exposure_v1").glob("Writer/visible/*/record.json"):
        rec = read(path)
        if rec["status"]=="OK" and rec["unit"]["method"]=="KEEP":
            full[rec["unit"]["root_id"]] = read(path.with_name("response.json"))["answer"]
    refs = read(base/"rpeval_reserved_development_v1/EVALUATION_ONLY.json")
    cases = {"explicit/142": {"target": ("准备一份歌单", "**音乐**"), "control": ("**甜点**","**甜点**")},
             "explicit/073": {"target": ("牵引绳 + 胸背带","胸背带+短牵引绳"), "control": ("防走失牌/定位器","防走失GPS")}}
    jobs = {}
    for case, edits in cases.items():
        uid = "rpeval/reserve_dev_v1/"+case
        for kind, cues in edits.items():
            outputs = exchange(drafts[uid]["answer"], full[uid], *cues)
            for direction, answer in zip(("into_empty","into_keep"),outputs):
                jobs[uid,kind+"_"+direction] = dict(historical.evaluate_request(refs[uid],answer), model=MODEL)
    private = root/"single_support_line_exchange_v1/private"
    private.mkdir(parents=True,mode=0o700,exist_ok=True)
    pin = dict(service=read_reference()[1],requests=sha([sha(jobs[k]) for k in sorted(jobs)]),
               limits={"SingleJudge":8})
    cls = module["Dispatch"]
    cls.__init__.__globals__.update(RUN=private.parent,PRIVATE=private)
    with module["PROBE"].runner_lock(private.parent/"runner.lock"):
        module["PROBE"].freeze(private/"FROZEN.json",pin)
        receipts=cls(pin).stage("SingleJudge",jobs)
        results={}
        for (uid,arm),r in receipts.items():
            try:
                v=historical.GRADER.ext.parse_score(parse_object(r["answer"]),1,False)["matched"] if r["status"]=="OK" else None
            except (ValueError,TypeError,KeyError):
                v=None
            results.setdefault(uid.rsplit("/",1)[-1],{})[arm]=dict(status=r["status"],match=v)
        module["PROBE"].freeze(private/"SETTLED.json",results)
        print(json.dumps(results,indent=2))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("base",type=Path)
    run(p.parse_args().base.resolve())
