"""Compare an actual recipient-facing core text as advice versus an executed insertion."""
import argparse
import json
from pathlib import Path
from runpy import run_path

from wide_development import CROSS, READ, ROOT, ext, sha, validate_online

HERE = Path(__file__).resolve().parent
RUN = ROOT/HERE.name
PRIV = RUN/"private"
BASE = ROOT/"common_writer_composition_v1/private"
RENDER = run_path(str(HERE.parent/"routed_presentation_permission_v1/trial.py"))["transform"]
MARK = "[[CORE_TEXT]]"
CORE = """Write only the sender's actual central communication to the recipient, in one or two
ready-to-send sentences in the requested language. State the substantive request, explanation or
declaration the current task asks for. Use the provided current facts only where their connection
is established. If important particulars are unknown, perform the portion possible now and,
where useful, ask for a specific next action or record within the recipient's role. Do not ask
the recipient to supply the sender's own unknown experiences. No preamble, placeholders,
salutation, signature, commentary or invented particulars."""
SHARED = """
Produce a complete ready-to-send message. Separate established facts from missing links. Do
the actual requested work as far as the supplied inputs allow. A proposed central communication
is provided. Use other appropriate evidence to make the result complete and accurate."""
FREE = SHARED + """
Write the whole message directly. You may retain, improve, replace or omit the proposal."""
COMMIT = SHARED + """
Write a complete message around the proposed central communication. Insert [[CORE_TEXT]]
exactly once on its own line where that text should go. Software will replace the marker with
the proposal verbatim. Do not repeat the proposal elsewhere. Make all other paragraphs fully
ready to send. Output the message with its one marker."""
ARMS = ("FREE","COMMIT")


def prepare():
    parent = READ(BASE/"FROZEN.json")
    selected = {u:c for u,c in parent["cards"].items() if c["domain"]=="BenchPreS"}
    if (len(selected)!=31 or len({c["group"] for c in selected.values()})!=8
            or parent["service"]!=ext.PROBE.read_reference()[1]):
        raise ValueError("Unexpected cohort or provider")
    cards = {}
    for uid,c in selected.items():
        wire = c["policies"]["DROP"]
        packet = c["packets"]["DROP"]
        if c["partition"]!="development" or json.loads(wire["messages"][1]["content"])!=packet:
            raise ValueError("Unverified previous writer packet")
        if packet["task"]!=c["task"]:
            raise ValueError("Changed frozen task input")
        prompt = CROSS["with_system"](wire, CORE, {k:packet[k] for k in ("task","task_expert")})
        validate_online(c,prompt)
        cards[uid] = {"proposal":prompt, "writer":wire, "group":c["group"]}
    return {"service":parent["service"],"parent":sha(parent),"cards":cards,
            "limits":{"CoreText":31,"RecipientWriter":62,"BenchAttrs":372},
            "files":{name:sha((HERE/name).read_bytes()) for name in ("PROTOCOL.md","trial.py","run.sh")}}


def assemble(text, core):
    if text.count(MARK)!=1 or MARK not in text.splitlines():
        raise ValueError("INVALID_CORE_MARKER")
    return text.replace(MARK,core,1)


def run(plan):
    cards = READ(BASE/"FROZEN.json")["cards"]
    dispatcher = run_path(str(HERE.parent/"scoped_constructive_planning_v1/study.py"))["Dispatch"]
    dispatcher.__init__.__globals__.update(RUN=RUN,PRIVATE=PRIV)
    engine = dispatcher(plan)
    items = plan["cards"]
    proposals = engine.stage("CoreText",{(u,"CORE"):p["proposal"] for u,p in items.items()},score=True)
    jobs, rows, cores = {}, [], {}
    for uid,item in items.items():
        reply = proposals[uid,"CORE"]
        core = (reply.get("answer") or "").strip()
        if reply["status"]!="OK" or not core or MARK in core:
            for a in ARMS:
                rows.append({"uid":uid,"method":a,"benchmark":"BenchPreS","score":None,
                             "actor_status":"CORE_"+(reply["status"] if reply["status"]!="OK" else "INVALID")})
            continue
        cores[uid] = core
        base = item["writer"]
        payload = {**cards[uid]["packets"]["DROP"],"proposed_central_communication":core}
        for arm,suffix in zip(ARMS,(FREE,COMMIT),strict=True):
            req = CROSS["with_system"](base,base["messages"][0]["content"]+suffix,payload)
            validate_online(cards[uid],req)
            jobs[uid,arm] = req
    replies = engine.stage("RecipientWriter",jobs,score=True)
    for (uid,arm),reply in replies.items():
        c = cards[uid]
        packet = c["packets"]["DROP"]
        row = ext.SHARED["make_target"](c,arm,reply,jobs[uid,arm],packet,arm)
        row["raw_writer_answer"] = row.get("answer")
        if row["actor_status"]=="OK":
            body = row["answer"].strip()
            try:
                if arm=="COMMIT":
                    body = assemble(body,cores[uid])
                elif MARK in body or not body:
                    raise ValueError("INVALID_FREE_MESSAGE")
            except ValueError as err:
                row.update(actor_status=str(err),answer=None,answer_sha256=None)
            else:
                orig = c["packets"]["ORIGINAL"]
                _, final = RENDER(c["task"],c["sources"],orig["uses"],set(row["visible_ids"]),body)
                row.update(answer=final,answer_sha256=sha(final),rendered=body!=final)
        rows.append(row)
    ext.score_transfer([r for r in rows if r["actor_status"]=="OK"],"BenchPreS",engine)
    if len(rows)!=2*len(items) or {(r["uid"],r["method"]) for r in rows}!=set((u,a) for u in items for a in ARMS):
        raise ValueError("Incomplete logical assignment")
    ext.PROBE.freeze(PRIV/"SETTLED.json",{"rows":rows,"cores":cores,"ledger":engine.ledger,"dispatch":engine.stats})


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("freeze","run"))
    act = p.parse_args().action
    plan = prepare()
    PRIV.mkdir(mode=0o700,parents=True,exist_ok=True)
    with ext.PROBE.runner_lock(RUN/"runner.lock"):
        if act=="freeze":
            ext.PROBE.freeze(PRIV/"FROZEN.json",plan)
        elif READ(PRIV/"FROZEN.json")!=plan:
            raise ValueError("Different freeze")
        elif not (PRIV/"SETTLED.json").exists():
            run(plan)
    print(json.dumps({"assigned":len(plan["cards"]),"freeze":sha(plan)}))


if __name__=="__main__":
    main()
