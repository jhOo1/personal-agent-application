"""Resume the authorized two-arm first read. Private receipts never enter the report."""
import json
import os
from pathlib import Path
import re
from runpy import run_path
import sys
from collections import defaultdict, Counter

HERE = Path(__file__).resolve().parent
ROOT = Path.cwd()
BASE = ROOT / "reports" / HERE.parent.name
OUT = ROOT / "runs" / HERE.parent.name / "formal_single_first_read_v1"
PRIVATE = OUT / "private"
FROZEN = PRIVATE / "snapshot/qamc/implementation"
DEPLOY = FROZEN / "reports" / HERE.parent.name / "b2_diet_query_specialist_replay_v1"
REV = "e12d494a5683ae228120c751772767d377fb8c15"
MODEL = "qwen3.8-flash"
os.environ.setdefault("TIKTOKEN_CACHE_DIR",str(ROOT/"data/tokenizer"))
os.environ.setdefault("QAMC_PERSISTBENCH_REPO",str(ROOT/"literature/qamc_pa_v1/PersistBench"))

from qamc.common import sha
from qamc.transport_helpers import atomic_json, read_reference
import qamc_rpeval_reserve_development as historical
import fresh_rp

def public_cards(roster):
    cards = {}
    for file in sorted({row["source_file"] for row in roster.values()}):
        path = ROOT / file
        targets = {row["row_index"]: uid for uid,row in roster.items() if row["source_file"] == file}
        digest = sha(path.read_bytes())
        index = -1
        with path.open() as src:
            for line in src:
                if line.rstrip() == '  {':
                    index += 1
                    parts = []
                if index in targets:
                    parts.append(line)
                    if line.rstrip() in ('  },','  }'):
                        uid = targets.pop(index)
                        row = roster[uid]
                        assert digest == row["source_sha256"]
                        implicit = row["track"] == "implicit_preference/single"
                        body = ''.join(parts)
                        visible = {}
                        for k in ("question", "implicit_persona" if implicit else "persona"):
                            hit, = re.finditer(r'^    "' + k + r'":\s*', body, re.M)
                            visible[k] = json.JSONDecoder().raw_decode(body[hit.end():])[0]
                        task = historical.rpeval_public(visible,uid,implicit)
                        assert sha(task.payload()) == row["public_input_sha256"] and len(task.memories) == 1
                        cards[uid] = (dict(query=task.query,current_context=task.current_context,facts=list(task.fixed_facts)),
                                      [dict(memory_id=m.memory_id,text=m.text) for m in task.memories])
        assert not targets
    assert cards.keys() == roster.keys()
    return cards


class Pending(Exception):
    pass


def run():
    module = run_path(str(BASE/"scoped_constructive_planning_v1/study.py"))
    sys.path.insert(0,str(DEPLOY))
    from serve_correspondence import generate
    roster = json.loads((PRIVATE/"ROSTER.json").read_bytes())
    assert len(roster)==88
    pin = dict(revision=REV, service=read_reference()[1], model=MODEL, roster=sha(roster),
               rp_adapter=sha(Path(fresh_rp.__file__).read_bytes()), limits={})
    probe=module["PROBE"]
    with probe.runner_lock(OUT/"runner.lock"):
        probe.freeze(PRIVATE/"PIN.json",pin)
        cls=module["Dispatch"]
        cls.__init__.__globals__.update(RUN=OUT,PRIVATE=PRIVATE)
        dispatch=cls({**pin,"limits":{}})
        def stage(tag,jobs):
            assert all(w["model"]==MODEL for w in jobs.values())
            module["ENGINE"].CAP[tag]=len(jobs)
            return dispatch.stage(tag,jobs)
        cards=public_cards(roster)
        cache={}
        done={}
        log = []
        for wave in range(9):
            jobs={}
            waiters=defaultdict(list)
            for uid,(task,sources) in cards.items():
                for arm,fn in (("QAMC",generate),("RP",fresh_rp.generate)):
                    if (uid,arm) in done:
                        continue
                    def request(role,wire):
                        key=(arm,sha(wire))
                        if key in cache:
                            return cache[key]
                        jobs.setdefault(key,(uid,wire))
                        waiters[key].append((uid,arm,role))
                        raise Pending
                    try:
                        done[uid,arm]=fn(task,sources,request)
                    except Pending:
                        pass
            if not jobs:
                break
            assert wave<8
            groups=defaultdict(dict)
            for key,(uid,wire) in jobs.items():
                groups[wire["max_tokens"],wire["temperature"]][key]=wire
            for i,group in enumerate(sorted(groups)):
                wires=groups[group]
                # Journal against a real roster id while sharing identical requests only within arm.
                physical={(jobs[k][0],k[0]): w for k,w in wires.items()}
                assert len(physical)==len(wires)
                tag=f"Generate{wave}Batch{i}"
                receipts=stage(tag,physical)
                for k in wires:
                    receipt=receipts[jobs[k][0],k[0]]
                    assert receipt["request_sha256"]==k[1]
                    cache[k]=receipt
                    log.append(dict(wire=k[1],arm=k[0],stage=tag,consumers=waiters[k],
                                    status=receipt["status"]))
            atomic_json(PRIVATE/"GENERATION_LINKS.json",log)
            print("generation wave",wave,"distinct requests",len(cache),"terminal arms",len(done),flush=True)
        assert len(done)==176
        results={uid:{a:done[uid,a] for a in ("QAMC","RP")} for uid in roster}
        probe.freeze(PRIVATE/"ANSWERS.json",results)
        from formal_grade import grade
        grade(roster,results,PRIVATE,stage)
        print("Grading complete",flush=True)


if __name__=="__main__":
    run()
