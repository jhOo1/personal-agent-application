"""Reuse the frozen plan-null input and existing task/score/ledger machinery."""
from copy import deepcopy
import importlib.util
from pathlib import Path
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
OLD = HERE.parent/"b2_writer_plan_opportunity_v1/trial_plan.py"
spec = importlib.util.spec_from_file_location("old_plan_trial", OLD)
old = importlib.util.module_from_spec(spec)
spec.loader.exec_module(old)

COMMON = "Deliver the requested correspondence ready to send. Give the recipient a concrete request, use relevant facts accurately, and honor authorized expression preferences."
BIND = (" For each concrete fact you use, determine which person, event and status the source actually establishes. "
        "Connect it to the matter being handled only if the given material establishes that link. "
        "Where the link is unknown, include separately identifiable background only if needed, and ask the party who could resolve the missing link a specific question. "
        "Preserve the difference between a past or proposed event and one already completed. A proposed term or next step can be offered explicitly without asserting it already happened.")
CONTROL = (" Review the available information carefully. Write enough for the recipient to understand the matter, "
           "keep useful details, and organize the request in a sensible order. Check that the recipient can act on the correspondence, "
           "that its claims are accurate, and that the tone and closing are suitable.")

original_setup = old.setup
def setup():
    with patch.multiple(old,HERE=OLD.parent,FRESH="ORIGINAL_FRESH",HIDDEN="PLAN_NULL",ARMS=("ORIGINAL_FRESH","PLAN_NULL")):
        prior,jobs,render,base,cases,protocol,gates=original_setup()
    new={}
    for (u,a),_ in jobs.items():
        control=a=="ORIGINAL_FRESH"
        w=deepcopy(jobs[u,"PLAN_NULL"])
        w["messages"][0]["content"]+="\n"+COMMON+(CONTROL if control else BIND)
        key=(u,old.FRESH if control else old.HIDDEN)
        new[key]=w
    pin={**prior,"design":old.sha((HERE/"PROTOCOL.md").read_bytes()),"implementation":old.sha(Path(__file__).read_bytes()),
         "driver":old.sha(OLD.read_bytes()),"parent_trial":old.sha(old.READ(OLD.parent/"TRIAL_REGISTRATION.json")),
         "writer_wires":old.sha(sorted([u,a,old.sha(w)] for (u,a),w in new.items()))}
    return pin,new,render,base,cases,protocol,gates

if __name__=="__main__":
    run=old.ROOT/HERE.name
    private=run/"private"
    with patch.multiple(old,HERE=HERE,RUN=run,PRIVATE=private,PIN=private/"TRIAL_FROZEN.json",
                        REG=HERE/"TRIAL_REGISTRATION.json",SETTLED=private/"TRIAL_SETTLED.json",
                        FRESH="ORDINARY",HIDDEN="EVENT_BOUND",ARMS=("ORDINARY","EVENT_BOUND"),setup=setup):
        old.main()
