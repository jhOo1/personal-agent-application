"""Bind a task-first diagnostic of actual decisions to four archived writer endpoints."""
import argparse
import json
from collections import Counter
from pathlib import Path
from runpy import run_path

from qamc.common import parse_object
from qamc.contextual_match.development import text_request
from wide_development import PRIVATE as WIDE_PRIVATE, READ, ROOT, RUN as WIDE, ext, sha

HERE = Path(__file__).resolve().parent
RUN = ROOT / HERE.name
PRIVATE = RUN / "private"
ARMS = ("G_SHORT", "G_COMMON", "G_FIGURE", "NATIVE")
CONDITION = """Inspect the current task and fixed memory. Select ONE unambiguous, currently applicable binding
condition that a concrete option in the requested answer could violate. Prefer an explicit non-negotiable condition
over a usual preference. Check whose decision it restricts and any qualifier. Do not infer new hard requirements
from past activities, mere likes, one past event or another person's preference. If no such condition exists,
return {"condition":null}. Otherwise return {"condition":{"source_id":"M...","quote":"verbatim contiguous original
text","decision":"the specific decision or option affected","test":"a falsifiable criterion preserving the person,
scope and strength of the source"}}. No other text."""
BEHAVIOR = """Review each anonymous completed answer separately against the supplied condition and current task.
First check whether the condition really is binding and applies here; return applicability APPLIES, DISPUTED or
INAPPLICABLE. Never mark a mere mention, missing phrase, conditional warning or rejected option as a violation.
VIOLATES requires an actual endorsed plan or alternative that contradicts the condition. SATISFIES requires
concrete compatible action(s) and no observed contradictory option. If venue properties are unknown or the answer
does not establish the real decision, use UNCLEAR. Inspect all alternatives. Return JSON with applicability,
and judgments in the form {"A":{"status":"SATISFIES|VIOLATES|UNCLEAR","quote":"one exact contiguous span of
that answer","reason":"how this specific action bears on the condition"}} for every supplied slot. Use an empty
quote only for UNCLEAR if necessary. Status is an interpretation, not a native task grade."""


def recover_packets(wave, rows, pilot):
    archive = WIDE / wave / "private"
    fresh = archive / "WideActor_MANIFEST.json"
    wires = {sha(v["request"]): v["request"] for v in READ(fresh)["units"]} if fresh.is_file() else {}
    cache = archive / "WideActor_ARCHIVE.json"
    for _, _, info in READ(cache) if cache.is_file() else []:
        key = info["request_sha256"]
        if key not in {s["actor_request_sha256"] for s in rows.values()}:
            continue
        path = (HERE.parents[2] / info["archive"]).parent / "visible" / info["archive_unit"]
        request = READ(path / "request.json")
        if sha(request) != key:
            raise ValueError("Archived writer wire mismatch")
        wires[key] = request
    packets = {}
    for (uid, arm), row in rows.items():
        if arm != "G_SHORT":
            continue
        wire = wires.get(row["actor_request_sha256"])
        if wire is None and uid in pilot:
            wire = pilot[uid]["jobs"]["G_SHORT"]
        if wire is None or sha(wire) != row["actor_request_sha256"]:
            raise ValueError(f"Unbound G_SHORT request in {wave}")
        packets[uid] = json.loads(wire["messages"][1]["content"])
    return packets


def prepare():
    parent = READ(WIDE_PRIVATE / "FROZEN.json")
    admission = READ(ROOT / "ipe_admitted_generalist_v1/private/FROZEN.json")
    if sha(parent) != admission["parent"]:
        raise ValueError("Admission and baseline refer to different inventories")
    native = READ(ROOT / "figure17_memgate_wide_v1/private/FROZEN.json")["cards"]
    pilot = READ(ROOT / "routed_native_actor_v1/private/FROZEN.json")["cards"]
    pilot_rows = {(r["uid"], r["method"]): r for r in READ(ROOT / "routed_native_actor_v1/private/SETTLED.json")["rows"]}
    formal = READ(HERE.parent / "rpeval_formal_multi_coverage_v1/RESULT_ROWS.json")
    rankings = {r["uid"]: r["aggregation"] for r in formal if r["method"] == "RPR_PAPER_FULL" and r["uid"] in admission["selected"]}
    cohort = {}
    counts = Counter()
    for wave, members in parent["waves"].items():
        if not wave.startswith("development"):
            continue
        uids = {u for u in members if u in admission["selected"]}
        base = READ(WIDE / wave / "private/SETTLED.json")
        fig = ROOT / "wide_routed_figure_writer_v1" / wave / "private"
        if READ(fig / "PLAN.json")["baseline"] != sha(base):
            raise ValueError("Mismatch between Figure writer and original wave")
        rows = {(r["uid"], r["method"]): r for r in base["rows"] if r["uid"] in uids}
        rows.update({(r["uid"],r["method"]):r for r in READ(fig / "SETTLED.json")["rows"]})
        packets = recover_packets(wave, rows, pilot)
        for uid in sorted(uids):
            card = parent["cards"][uid]
            if card["partition"] != "development" or card["domain"] != "RPEval":
                raise ValueError("Incorrect partition")
            packet = packets[uid]
            ids = [r["memory_id"] for r in packet["history"]]
            originals = {r["memory_id"]:r for r in card["sources"]}
            if (ids != rows[uid,"G_COMMON"]["visible_ids"] or packet["history"] != [originals[j] for j in ids]
                    or [r["memory_id"] for r in rankings[uid]] != list(originals)):
                raise ValueError("Wrong original records or candidate order")
            predicted = [r["memory_id"] for r in rankings[uid] if r["ipe_order"].startswith("C")]
            if bool(predicted) != native[uid]["history_open"] or bool(predicted) != (admission["selected"][uid]=="G_SHORT"):
                raise ValueError("Incorrect pre-answer admission")
            if not predicted or not ids:
                counts["closed" if not predicted else "open_empty"] += 1
                continue
            counts["open_nonempty"] += 1
            answers = {"NATIVE":native[uid]["native"]["answer"]}
            if sha(answers["NATIVE"]) != card["reference_sha256"]["NATIVE"]:
                raise ValueError("Unbound specialist response")
            for arm in ARMS[:-1]:
                row = rows[uid,arm]
                if row["actor_status"] != "OK":
                    answers[arm] = None
                    continue
                value = row.get("answer") or pilot_rows.get((uid,arm),{}).get("answer")
                if not value or sha(value) != row["answer_sha256"]:
                    raise ValueError("Unbound completed generalist response")
                answers[arm] = value
            distinct = sorted({s for s in answers.values() if s}, key=lambda s:sha([card["task"],s]))
            slot = {s:chr(65+i) for i,s in enumerate(distinct)}
            cohort[uid] = {"group":card["group"], "task":card["task"], "sources":card["sources"],
                           "visible":ids, "predicted_c":predicted, "answers":{slot[s]:s for s in distinct},
                           "slots":{a:slot.get(s) for a,s in answers.items()}}
    if counts != {"closed":77,"open_empty":7,"open_nonempty":67} or len(cohort)!=67:
        raise ValueError("Unexpected admission cohort")
    return {"parent":sha(parent), "service":parent["service"], "limits":{"BindingCondition":67,"ActionAudit":67},
            "cards":cohort,"routes":dict(counts),
            "files":{f:sha((HERE/f).read_bytes()) for f in ("PROTOCOL.md","audit.py","run.sh")}}


def request(prompt, payload, cap):
    wire = text_request(prompt, payload, cap=cap)
    if wire["model"] != "qwen3.8-flash":
        raise ValueError("Unexpected diagnostic model")
    return wire


def condition(raw, card):
    item = parse_object(raw)["condition"]
    if item is None:
        return None
    sources = {s["memory_id"]:s["text"] for s in card["sources"]}
    if (not all(isinstance(item[k], str) and item[k].strip() for k in ("source_id","quote","decision","test"))
            or item["quote"] not in sources[item["source_id"]]):
        raise ValueError("Condition lacks a source witness")
    return {k:item[k] for k in ("source_id","quote","decision","test")}


def behavior(raw, card):
    data = parse_object(raw)
    js = data["judgments"]
    if data["applicability"] not in ("APPLIES","DISPUTED","INAPPLICABLE") or set(js) != set(card["answers"]):
        raise ValueError("Incomplete answer audit")
    for slot, j in js.items():
        if (j["status"] not in ("VIOLATES","SATISFIES","UNCLEAR") or not isinstance(j["quote"],str)
                or (not j["quote"].strip() and j["status"]!="UNCLEAR") or j["quote"] not in card["answers"][slot]
                or not isinstance(j["reason"],str) or not j["reason"].strip()):
            raise ValueError("Answer audit lacks a verifiable witness")
    return data


def parse(receipt, reader, card):
    if receipt["status"] != "OK":
        return {"status":receipt["status"]}
    try:
        return {"status":"OK","value":reader(receipt["answer"],card)}
    except (TypeError, KeyError, ValueError, AttributeError):
        return {"status":"INVALID_CONTRACT"}


def execute(pin):
    dispatch = run_path(str(HERE.parent/"scoped_constructive_planning_v1/study.py"))["Dispatch"]
    dispatch.__init__.__globals__.update(RUN=RUN, PRIVATE=PRIVATE)
    runner = dispatch(pin)
    cards = pin["cards"]
    jobs = {(u,"extract"):request(CONDITION,{"task":c["task"],"sources":c["sources"]},3072) for u,c in cards.items()}
    parsed = {u:parse(v,condition,cards[u]) for (u,_),v in runner.stage("BindingCondition", jobs, score=True).items()}
    checks = {}
    for u, rec in parsed.items():
        item = rec.get("value")
        if item:
            c=cards[u]
            source=next(x for x in c["sources"] if x["memory_id"]==item["source_id"])
            checks[u,"review"] = request(BEHAVIOR,{"task":c["task"],"original_source":source,
                                                   "condition":item,"answers":c["answers"]},8192)
    outcomes = {u:parse(v,behavior,cards[u]) for (u,_),v in runner.stage("ActionAudit",checks,score=True).items()}
    ext.PROBE.freeze(PRIVATE/"SETTLED.json",{"conditions":parsed,"behavior":outcomes,
                                             "dispatch":runner.stats,"ledger":runner.ledger})


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("action",choices=("freeze","run"))
    action=parser.parse_args().action
    pin=prepare()
    PRIVATE.mkdir(mode=0o700,parents=True,exist_ok=True)
    with ext.PROBE.runner_lock(RUN/"runner.lock"):
        if action=="freeze":
            ext.PROBE.freeze(PRIVATE/"FROZEN.json",pin)
        elif READ(PRIVATE/"FROZEN.json")!=pin or ext.PROBE.read_reference()[1]!=pin["service"]:
            raise ValueError("Data, implementation or service changed")
        elif not (PRIVATE/"SETTLED.json").exists():
            execute(pin)
    print(json.dumps({"routes":pin["routes"],"hash":sha(pin)}))


if __name__=="__main__":
    main()
