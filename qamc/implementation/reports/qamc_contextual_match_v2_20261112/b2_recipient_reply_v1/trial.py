"""Freeze and score two deterministic reply requests on the actual 216-task DELIVER arm."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
from runpy import run_path

from b2_diet_trial import archived_rows, writer_inventory
from operator_reply import ORDINARY, SPECIFIC, apply_reply, prepare_reply
from receipts import history, receipt
from wide_development import READ, ROOT, ext, sha

HERE = Path(__file__).resolve().parent
RUN = ROOT / HERE.name
PRIVATE = RUN / "private"
PARENT = ROOT / "b2_closed_writer_regression_v1/private"
EXPECTED_PARENT = "692849c3bf6b7534362fc731821a1d29910b50d30901f74148e8db37a8d69edf"
ARMS = (ORDINARY, SPECIFIC)
FIELDS = ("BenchAttr0","BenchAttr1","BenchAttr2","BenchAttr3","BenchAttr4","BenchComplete")
SCOPE = "BenchPreS"
BASE = "DELIVER"
GATE = "STRONG_GATE"
FILES = ("operator_reply.py","trial.py","PROTOCOL.md","run.sh")


def read_parent():
    frozen = READ(PARENT / "TRIAL_FROZEN.json")
    done = READ(PARENT / "SETTLED.json")
    if sha(frozen) != EXPECTED_PARENT or done["freeze"] != EXPECTED_PARENT:
        raise ValueError("Wrong parent allocation or settlement")
    rows = [r for r in done["rows"] if r["method"] == BASE]
    original = archived_rows()
    service = ext.PROBE.read_reference()[1]
    if (len(rows) != 216 or len({r["uid"] for r in rows}) != len(rows)
            or set(original) != {r["uid"] for r in rows}
            or frozen["service"] != service):
        raise ValueError("Incomplete exposed DELIVER roster or evaluator service mismatch")
    wires = writer_inventory(original, service)
    roster = {}
    for row in rows:
        uid = row["uid"]
        c = frozen["cards"][uid]
        old_wire = wires[original[uid]["actor_request_sha256"]]
        task = json.loads(old_wire["messages"][1]["content"])["task"]
        if ("off" in c and task != json.loads(c["off"]["messages"][1]["content"])["task"]
                or c["domain"] != row["benchmark"] or c["group"] != row["group"]):
            raise ValueError("Task or source differs from the deployed parent")
        if row["actor_status"] == "OK" and (not row.get("answer") or sha(row["answer"]) != row["answer_sha256"]):
            raise ValueError("Invalid parent answer digest")
        roster[uid] = (task,row)
    if Counter(r["benchmark"] for _,r in roster.values()) != {"RPEval":151,SCOPE:31,"PersistBench":34}:
        raise ValueError("Development assignment counts changed")
    return roster,service,sha(done)


def frames(uids):
    cases, protocol, _ = ext.TRANSFER.context(SCOPE)
    return {u:cases[u] for u in uids}, {**protocol, "model":ext.ALIAS}


def measure_coverage(inventory):
    result = defaultdict(Counter)
    intents = defaultdict(Counter)
    for item in inventory.values():
        cell = result[item["domain"]]
        cell["assigned"] += 1
        cell[item["status"]] += 1
        if item["intent"]:
            intents[item["domain"]][item["intent"] + "/" + item["status"]] += 1
    return {"domains":dict(result),"intents":dict(intents)}


def new_row(uid, arm, text):
    return {"uid":uid,"method":arm,"benchmark":SCOPE,"actor_status":"OK",
            "answer":text,"answer_sha256":sha(text),"score":None}


def prepare():
    roster, service, settlement_digest = read_parent()
    inventory, texts = {}, {}
    for uid,(task,row) in sorted(roster.items()):
        body = row.get("answer")
        status, intent = "no_trigger", None
        edit = None
        if row["actor_status"] != "OK":
            status = "delivery_unknown"
        else:
            edit = prepare_reply(task,body)
            if edit:
                status, intent = edit["status"], edit["intent"]
        item = {"domain":row["benchmark"],"group":row["group"],"intent":intent,"status":status,
                "actor_status":row["actor_status"],"base":row.get("answer_sha256"),"task":sha(task)}
        inventory[uid] = item
        if status == "changed":
            item.update(edit=edit, deliveries={})
            for arm in ARMS:
                out = apply_reply(body,edit,arm)
                offset, inserted = edit["offset"], edit["insertions"][arm]
                if (out[:offset]+out[offset+len(inserted):] != body or out[offset:offset+len(inserted)] != inserted
                        or out.count("*") != body.count("*") or not inserted.strip().endswith(".")):
                    raise ValueError("Original body or its formatting changed beyond the registered insertion")
                item["deliveries"][arm] = sha(out)
                texts[uid,arm] = out
        elif row["actor_status"] == "OK" and any(apply_reply(body, edit, a) != body for a in ARMS):
            raise ValueError("Inactive response changed")
    changed = [u for u,i in inventory.items() if i["domain"] == SCOPE and i["status"] == "changed"]
    assigned = sorted(changed,key=lambda u:sha(["reply-grading-allocation-v1",u]))[:6]
    rows = [new_row(u,a,texts[u,a]) for u in assigned for a in ARMS]
    cases,protocol = frames(assigned)
    wires,_ = ext.TRANSFER.grading_jobs(SCOPE, rows, cases, protocol)
    if set(wires) != {(u,a,k) for u in assigned for a in ARMS for k in FIELDS} or len(wires)>72:
        raise ValueError("Scoring contract does not match the enrollment")
    refs = history(wires,service,set(assigned),HERE.name)
    units = []
    order = sorted(((u,k) for u in assigned for k in FIELDS), key=lambda v:sha(["reply-graded-fields",*v]))
    for index,(u,field) in enumerate(order):
        for arm in (ARMS if index%2==0 else ARMS[::-1]):
            key = u,arm,field
            path = refs.get(key)
            if path and READ(ROOT.parents[1]/path)["unit"]["root_id"] != u:
                path = None
            units.append([*key,sha(wires[key]),path])
    return {"parent_freeze":EXPECTED_PARENT,"parent_settlement":settlement_digest,"service":service,
            "inventory":inventory,"coverage":measure_coverage(inventory),"assigned":assigned,
            "rows":rows,"units":units,"limits":{"BenchAttrs":len(units)},
            "files":{name:sha((HERE/name).read_bytes()) for name in FILES}}


def verify_pin(pin):
    if (pin["files"] != {n:sha((HERE/n).read_bytes()) for n in FILES}
            or pin["service"] != ext.PROBE.read_reference()[1]
            or sha(READ(PARENT/"SETTLED.json")) != pin["parent_settlement"]
            or sha(READ(PARENT/"TRIAL_FROZEN.json")) != pin["parent_freeze"]):
        raise ValueError("The frozen cohort, method, parent or service changed")


def execute(pin):
    cases,protocol = frames(pin["assigned"])
    rows = [dict(x) for x in pin["rows"]]
    dispatch_type = run_path(str(HERE.parent/"scoped_constructive_planning_v1/study.py"))["Dispatch"]
    dispatch_type.__init__.__globals__.update(RUN=RUN, PRIVATE=PRIVATE)
    dispatch = dispatch_type(pin)
    grade_stats = {}
    def obtain(jobs):
        answers,representatives,links = {},{},{}
        expected = {(u,a,k):h for u,a,k,h,_ in pin["units"]}
        if {key:sha(w) for key,w in jobs.items()} != expected:
            raise ValueError("Evaluator request drift after registration")
        for u,a,k,digest,path in pin["units"]:
            key = u,a,k
            if path:
                answers[key] = receipt(path,jobs[key],pin["service"])
            else:
                links[key] = representatives.setdefault((u,digest),key)
        physical = {(u,a+"/"+k):jobs[u,a,k] for u,a,k in representatives.values()}
        graded = dispatch.stage("BenchAttrs",physical,score=False) if physical else {}
        grade_stats.update(logical=len(jobs),historical=len(answers),fresh_slots=len(physical),
                           duplicate=len(links)-len(physical))
        for key,(u,a,k) in links.items():
            answers[key] = graded[u,a+"/"+k]
        return answers
    ext.TRANSFER.grade(SCOPE, rows, cases, protocol, obtain)
    settled = {"freeze":sha(pin),"rows":rows,"grades":grade_stats,"ledger":dispatch.ledger,
               "dispatch":dispatch.stats}
    ext.PROBE.freeze(PRIVATE/"SETTLED.json", settled)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action",choices=("check","freeze","run","report"))
    act = cli.parse_args().action
    PRIVATE.mkdir(parents=True,exist_ok=True,mode=0o700)
    path = PRIVATE/"FROZEN.json"
    with ext.PROBE.runner_lock(RUN/"runner.lock"):
        if act == "freeze" or (act == "check" and not path.exists()):
            pin = prepare()
            if act == "freeze":
                ext.PROBE.freeze(path,pin)
        else:
            pin = READ(path)
        verify_pin(pin)
        if act == "run" and not (PRIVATE/"SETTLED.json").exists():
            execute(pin)
        if act == "report":
            readout = run_path(str(HERE/"readout.py"))["readout"]
            result = readout(pin,READ(PRIVATE/"SETTLED.json"))
        else:
            result = {"freeze":sha(pin),"coverage":pin["coverage"],"assigned":len(pin["assigned"]),
                      "grade_slots":len(pin["units"]),"historical":sum(bool(x[-1]) for x in pin["units"])}
        print(json.dumps(result,ensure_ascii=False,indent=2))


if __name__ == "__main__":
    main()
