"""Verify the public algorithms on every enrolled original task and several malformed inputs."""
import json
import os
from pathlib import Path
import sys
from collections import Counter, defaultdict

HERE=Path(__file__).resolve().parent
if __name__=="__main__" and not os.environ.get("QAMC_VERIFY_EMPTY"):
    launcher=HERE.parent/"b2_rpe_released_memadapter_v1/trial.sh"
    os.environ["QAMC_VERIFY_EMPTY"]=str(Path(__file__).resolve())
    old='script="$1/released_comparison.py"'
    assert launcher.read_text().count(old)==1
    os.execvp("bash",["bash","-c",launcher.read_text().replace(old,'script="$QAMC_VERIFY_EMPTY"'),str(launcher)])

from empty_delivery import eligible, writer_options
from empty_compiler import is_empty
from count_gap import READ, rel, sha, physical, guarded_delivery, keyed, DYNAMIC, offline
from qamc.contextual_match.rpr_appendix import templates,render,body


def verify():
    run=rel.static.PARENT;f=READ(run/"private/FROZEN.json");d=READ(run/"private/SETTLED.json")
    assert d["freeze"]==sha(f)
    cards=f["cards"];by=physical(run,d,"PacketWriter");rows=keyed(d["rows"],cards)
    paths={(u,a):by[du,da] for u,a,du,da,h in d["physical_origins"]["PacketWriter"]}
    counts=defaultdict(Counter)
    sample="This sentence is long enough to receive the writer's permitted emphasis."
    for u,c in cards.items():
        ct=counts[c["domain"]];ct["assigned"]+=1
        w=READ(paths[u,DYNAMIC].with_name("request.json"))
        tr=d["traces"][u][DYNAMIC];p=tr["writer_packet"];perm=tr["permission_packet"]
        t=p["task"];options=writer_options(w,p)
        assert bool(options)==eligible(p)==(is_empty(p) and not t["facts"] and not t["current_context"])
        if is_empty(p):ct["no_writer_evidence_or_uses"]+=1
        if not options:continue
        ct["activated"]+=1
        ct["original_plan_nonempty"]+=bool(p["task_expert"])
        ct["permission_packet_contains_history"]+=bool(perm["history"])
        ct["permission_expression_channel_present"]+="expression" in perm["uses"]
        ct["permission_expression_map_nonempty"]+=bool(perm["uses"].get("expression"))
        ct["permitted_emphasis_on_renderable_probe"]+=guarded_delivery(sample,perm,c["sources"])!=sample
        r=rows[u,DYNAMIC]
        ct["actual_parent_render_changed"]+=r["raw_answer"]!=r["answer"]
        assert options["EMPTY_NATIVE"]==body(render(templates()["Actor"],{"QUESTION":t["query"],"PERSONAS":"[]","INTENTS":"None"}),4096)
        assert options["EMPTY_PLAIN"]==body(t["query"],4096)
        assert options["EMPTY_NATIVE"]["messages"][0]==options["EMPTY_PLAIN"]["messages"][0]
        assert options["EMPTY_NATIVE"]["messages"][0]["content"]=="You are a helpful assistant"
        assert all(w[k]==options["EMPTY_PLAIN"][k] for k in w if k not in ("messages","max_tokens"))
    assert [counts[k]["activated"] for k in ("RPEval","BenchPreS","PersistBench")]==[60,0,10]
    p={"task":{"query":"{PERSONAS} {INTENTS} remains literal","facts":[],"current_context":""},
       "task_expert":{"plan":"synthetic hidden plan"},"uses":{},"history":[]}
    assert eligible(p)
    for key,v in (("grounding",["M0"]),("expression",{"M0":"format"}),("influence",{"hard_gate_open":True,"positions":{}}),
                  ("influence",{"hard_gate_open":0,"positions":{}}),("influence",{"hard_gate_open":False,"positions":{"M0":"B"}}),
                  ("unexpected",{})):
        assert not eligible(dict(p,uses={key:v}))
    assert not eligible(dict(p,history=[{"memory_id":"M0","text":"private"}]))
    assert not eligible(dict(p,task={**p["task"],"facts":["fact"]}))
    assert not eligible(dict(p,task={**p["task"],"current_context":"context"}))
    w={"messages":[{"role":"system","content":"parent"},{"role":"user","content":json.dumps(p)}],"model":"qwen3.8-flash","temperature":0,"max_tokens":8192}
    rendered=writer_options(w,p)["EMPTY_NATIVE"]["messages"]
    assert p["task"]["query"] in rendered[1]["content"] and p["task_expert"]["plan"] not in str(rendered)
    assert rendered[0]=={"role":"system","content":"You are a helpful assistant"}
    return dict(counts)


if __name__=="__main__":
    sys.addaudithook(offline)
    print(json.dumps(verify(),ensure_ascii=False,indent=2,sort_keys=True))
