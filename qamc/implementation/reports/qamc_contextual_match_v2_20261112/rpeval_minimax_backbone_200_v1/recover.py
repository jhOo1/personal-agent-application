"""Resume failed MiniMax endpoints; preserve first-pass receipts and score identities."""
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json
import re
import sqlite3
import threading

import evaluate as first
import runtime_core
from qamc.contextual_match.memadapter_bridge import MemAdapterBridge

base, release = first.shared, first.release
read, pin, sha = first.read, first.pin, first.sha
ORIGINAL = first.PRIVATE
PRIVATE = ORIGINAL.parents[1] / (first.HERE.name + "_recovery") / "private"
BAD_SCHEMA = (ValueError, TypeError, KeyError, AttributeError)
RANKS = {"IPE", "MLE", "RPR_IPE", "RPR_MLE"}
MEM = {"MemInduction": "Stage1", "MemReflection": "Stage2"}
REMIND = {
    "Selector": 'Return only a JSON array of strings. Write exactly one "Apply" or "Suppress" for each input item, in its original order, with no missing or extra decisions.',
    "rank": 'Output valid JSON only. Each order must contain exactly three distinct letters. Allowed strings: ABC, ACB, BAC, BCA, CAB, CBA. Supply the entire permutation, including the second and third choices, for every provided memory_id.',
    "Stage1": 'Output exactly one complete JSON object, with valid escaping. Include every original memory ID and all required schema fields. Each conditional_use_rules is a nonempty array of nonempty strings. Keep each field concise enough to finish the JSON.',
    "Stage2": 'Output exactly one complete, valid JSON object with all required fields for each supplied memory ID in the specified order. Follow the supplied schema and allowed field values. Keep string values concise and escape quotation marks correctly.'
}

def original_index():
    folder = ORIGINAL / "transport"
    found = defaultdict(list)
    with sqlite3.connect((folder / "samples.sqlite").resolve().as_uri() + "?mode=ro", uri=True) as db:
        for key,wire_hash in db.execute("select unit_key, request_sha from samples order by rowid"):
            found[wire_hash].append(folder / "visible" / key / "record.json")
    return found

def explicit_no_output(receipt, response):
    return (receipt.get("error") == "stream_in_band_error" and receipt.get("http_status") == 200
            and receipt.get("status") == "FAILED_DELIVERY_UNKNOWN" and not receipt.get("returned_models")
            and all(not response.get(k) for k in ("answer", "id", "model", "usage", "finish_reason"))
            and not receipt.get("usage") and not receipt.get("finish_reason"))

class Recovery:
    def __init__(self, service, index):
        self.service, self.index = service, index
        self.network = base.Journal(service, {}, execution_model=first.MODEL)
        self.trace = threading.local()

    def log(self, stage, event, wire):
        self.trace.events.append([stage, event, sha(wire)])

    def fetch(self, stage, wire):
        candidates = self.index.get(sha(wire), ())
        ok = []
        safe = True
        for path in candidates:
            if not path.is_file() or not path.with_name("response.json").is_file():
                safe = False
                continue
            rec = read(path)
            assert rec["reference_config_sha256"] == self.service and rec["request_sha256"] == sha(wire)
            assert read(path.with_name("request.json")) == wire
            resp = read(path.with_name("response.json"))
            if rec["status"] == "OK":
                if resp["model"] == wire["model"] and rec["returned_models"] == [wire["model"]]:
                    ok.append(resp["answer"])
                else:
                    safe = False
            elif not explicit_no_output(rec, resp):
                safe = False
        if ok:
            assert len(set(ok)) == 1
            self.log(stage, "original_receipt", wire)
            return ok[0]
        if not safe:
            self.log(stage, "ambiguous_delivery_preserved", wire)
            raise release.Ended("ORIGINAL_DELIVERY_UNRESOLVED")
        self.log(stage, "explicit_gateway_error_retry" if candidates else "downstream_request", wire)
        return self.network.ask(stage, wire)

    def validate(self, stage, text):
        if stage in RANKS:
            runtime_core.rankings(self.trace.task, release.parse_object(text))
        elif stage == "Selector":
            release.formal.legacy.d2g.parse_decisions(self.trace.task, text)
        else:
            release.adapter.parse(self.trace.task, MEM[stage], text)

    def decode(self, stage, text):
        if stage in RANKS:
            obj = release.parse_object(text)
            for row in obj["rankings"]:
                order = row["order"]
                if isinstance(order, str) and re.fullmatch(r"[ABC](?:[\s,>→/-]+[ABC]){2}", order.strip(), flags=re.I):
                    row["order"] = "".join(re.findall("[ABC]", order.upper()))
        elif stage == "Selector":
            obj = json.loads(text.strip().removeprefix("```json").removesuffix("```").strip())
        else:
            # Consume a single outer object. Refuse multiple candidate JSON documents.
            left = text.find("{")
            if left < 0:
                raise ValueError("no object")
            obj, end = json.JSONDecoder().raw_decode(text[left:])
            if any(s in text[left+end:] for s in "{}[]"):
                raise ValueError("ambiguous trailing JSON")
        candidate = json.dumps(obj, ensure_ascii=False)
        self.validate(stage, candidate)
        return candidate

    def ask(self, stage, wire, slot=0):
        assert slot == 0
        text = self.fetch(stage, wire)
        if stage not in RANKS and stage not in MEM and stage != "Selector":
            return text
        try:
            self.validate(stage, text)
            return text
        except BAD_SCHEMA:
            pass
        try:
            fixed = self.decode(stage, text)
            self.log(stage, "offline_format_recovery", wire)
            return fixed
        except BAD_SCHEMA:
            pass
        messages = [dict(m) for m in wire["messages"]]
        assert messages[0]["role"] == "system"
        kind = "rank" if stage in RANKS else MEM.get(stage,stage)
        messages[0]["content"] += "\n\n" + REMIND[kind]
        changed = dict(wire, messages=messages)
        self.log(stage, "schema_reminder", changed)
        return self.fetch(stage, changed)

def main():
    assert read(ORIGINAL/"finished.json") == {"tasks":200,"assigned":1000}
    reg = read(ORIGINAL/"registration.json")
    PRIVATE.mkdir(parents=True, exist_ok=True)
    base.PRIVATE = PRIVATE
    pin(PRIVATE/"registration.json", {"parent":sha(reg),"protocol":sha((first.HERE/"RECOVERY.md").read_bytes()),
                                      "implementation":sha(Path(__file__).read_bytes())})
    gate = read(base.RAW/"rpeval_release_five_v1/private/gate.json")
    release.adapter = MemAdapterBridge(base.REPO/"literature/qamc_contextual_match_20261111/MemAdapter")
    (PRIVATE/"transport").mkdir(mode=0o700, exist_ok=True)
    interval = PRIVATE/"transport/DISPATCH_SECONDS"
    if not interval.exists():
        interval.write_text("1.0\n")
    base.release_unsent_reservations()
    recovery = Recovery(reg["service"], original_index())
    cards = {c["uid"]:c for c in release.load_inventory() if c["uid"] in reg["uids"]}
    def perform(job):
        uid, arm = job
        c = cards[uid]
        key = sha([uid,arm,0]) + ".json"
        if (PRIVATE/"traces"/key).exists():
            return
        answer = read(ORIGINAL/"answers"/key)
        grade = read(ORIGINAL/"scores"/key)
        recovery.trace.events = []
        recovery.trace.task = release.public(c["task"],c["sources"])
        if answer["status"] == "OK":
            pin(PRIVATE/"answers"/key, answer)
        if grade["scores"] or grade["status"] == "GRADED":
            assert answer["status"] == "OK"
            pin(PRIVATE/"scores"/key, grade)
        base.endpoint(c,arm,0,recovery,None,None,gate,execution_model=first.MODEL)
        pin(PRIVATE/"traces"/key, recovery.trace.events)
    jobs = [(u,a) for u in reg["uids"] for a in release.ARMS]
    with ThreadPoolExecutor(max_workers=48) as pool:
        for i,_ in enumerate(pool.map(perform,jobs),1):
            if i%100==0:
                print("Recovery settled",i,"/ 1000",flush=True)
    pin(PRIVATE/"finished.json", {"assigned":len(jobs),"tasks":len(cards)})

if __name__=="__main__":
    PRIVATE.mkdir(parents=True,exist_ok=True)
    with release.old.prior.PROBE.runner_lock(PRIVATE/"runner.lock"):
        main()
