"""Independently reconstruct each delivered and graded row from its physical receipt."""
import argparse
from collections import Counter, defaultdict
from statistics import median
import json
from empty_compiler import HERE, PRIVATE, RUN, READ, sha, grade_jobs, make_row, receipt, ext, WRITER, PAIR, files


def require(test, message):
    if not test:
        raise ValueError(message)


class Receipts:
    def __init__(self, pin, settled):
        self.pin, self.done = pin, settled
        self.physical = {}
        self.records = {}
        self.audit = {}
        for tag in pin["limits"]:
            stats = settled["dispatch"][tag]
            count = stats["new_dispatch_slots"]
            if not count:
                self.audit[tag] = {"physical": 0}
                continue
            manifest = READ(PRIVATE / (tag + "_MANIFEST.json"))
            protocol = manifest["protocol"]
            require(protocol["model"] == "qwen3.8-flash" and protocol["automatic_retries"] == 0, "Changed serving protocol")
            planned = {(j["unit"]["root_id"], j["unit"]["method"]): (j["unit"], j["request"])
                       for j in manifest["units"]}
            require(len(planned) == len(manifest["units"]) == count <= pin["limits"][tag], "Stage cardinality changed")
            statuses, usage, by_method = Counter(), Counter(), defaultdict(Counter)
            known = 0
            for path in (RUN / tag / "visible").glob("*/record.json"):
                rec = READ(path)
                uid, arm = key = rec["unit"]["root_id"], rec["unit"]["method"]
                unit, wire = planned.pop(key)
                d = sha(wire)
                require(unit == rec["unit"] and READ(path.with_name("request.json")) == wire and rec["request_sha256"] == d
                        and unit["protocol_sha256"] == sha(protocol) and unit["stage"] == tag
                        and rec["reference_config_sha256"] == pin["service"] and rec["automatic_retries"] == 0,
                        "Physical receipt does not match manifest, service or stage")
                ok = rec["status"] == "OK"
                if ok:
                    require(rec["returned_models"] == [wire["model"]] and rec["received_done"], "Bad successful stream")
                answer = READ(path.with_name("response.json"))["answer"] if ok else None
                self.records[tag, uid, arm] = rec
                self.physical[tag, uid, arm] = {"request_sha256": d, "status": rec["status"], "answer": answer}
                statuses[rec["status"]] += 1
                if tag == WRITER:
                    by_method[arm]["physical"] += 1
                us = rec.get("usage") or {}
                counters = ("prompt_tokens", "completion_tokens", "total_tokens")
                if all(type(us.get(k)) is int for k in counters):
                    known += 1
                    usage.update({k: us[k] for k in counters})
                    if tag == WRITER:
                        by_method[arm]["known_usage"] += 1
                        by_method[arm].update({k: us[k] for k in counters})
            require(not planned, "Physical records missing from manifest")
            self.audit[tag] = {"physical": count, "statuses": dict(statuses), "usage": dict(usage), "known_usage": known}
            if by_method:
                self.audit[tag]["physical_writer_arms"] = by_method
        ledger = {(r["unit"]["stage"], r["unit"]["root_id"], r["unit"]["method"]): r for r in settled["ledger"]}
        require(self.records == ledger and len(ledger) == len(settled["ledger"]), "Settled ledger changed")

    def stage(self, tag, jobs, score):
        require(score, "Replay must grade already-drawn answers")
        info = self.done["grading"][tag]
        archived = {(u, a): p for u, a, p in READ(PRIVATE / (tag + "_REFERENCES.json"))}
        links = {(u, a): ((v, b), d) for u, a, v, b, d in info["links"]}
        require(not set(archived) & set(links) and set(jobs) == set(archived) | set(links),
                "Physical and historical grade links do not partition logical work")
        require(len(jobs) == info["logical"] and len(archived) == info["archived"], "Grade assignment total differs")
        used = set()
        replies = {}
        for k, w in jobs.items():
            if k in archived:
                replies[k] = receipt(archived[k], w, self.pin["service"])
            else:
                rep, d = links[k]
                used.add(rep)
                row = self.physical[(tag, *rep)]
                require(d == sha(w) == row["request_sha256"], "Reconstructed grade request differs from stored wire")
                replies[k] = row
        require(used == {k[1:] for k in self.physical if k[0] == tag}, "Unexplained physical grade")
        self.audit[tag].update(logical=len(jobs), archived=len(archived), shared_new=len(links)-len(used))
        return replies


def audit():
    p = READ(PRIVATE / "TRIAL_FROZEN.json")
    d = READ(PRIVATE / "SETTLED.json")
    require(sha(p) == d["freeze"] == READ(HERE / "REGISTRATION.json")["freeze"] and p["files"] == files(),
            "Registration differs")
    recs = Receipts(p, d)
    paid = {(u, a): w for u, a, w in p["physical"]}
    for k, w in paid.items():
        require(recs.physical[(WRITER, *k)]["request_sha256"] == sha(w), "Writer manifest differs from preassignment")
    links = {(u, a): (v, b) for u, a, v, b in p["links"]}
    refs = {(u, a): r for u, a, r in p["refs"]}
    expected = {(r["uid"], r["method"]): r for r in d["rows"]}
    require(len(expected) == len(d["rows"]) == 468, "Missing or duplicated row")
    require(set(links.values()) == set(paid), "Unexplained physical writer")
    check = []
    aliases = Counter()
    uses = defaultdict(list)
    for u, c in p["cards"].items():
        original = c["incumbent"]
        require(expected[u, "INCUMBENT"] == original, "Incumbent reconstruction differs")
        if not c["active"]:
            inherited = {**original, "method": "DIRECT", "writer_provenance": {"inherited": "INCUMBENT"}}
            require(expected[u, "DIRECT"] == inherited, "Untriggered row changed")
            continue
        require(c["packet"]["history"] == [], "Nonempty history triggered treatment")
        for a in ["DIRECT"] + (list(PAIR) if u in p["selected"] else []):
            k = u, a
            w = c["wires"][PAIR.get(a, a)]
            original_wire = c["wires"]["INCUMBENT"]
            require(w["messages"][0] == original_wire["messages"][0] and
                    {k:v for k,v in w.items() if k != "messages"} == {k:v for k,v in original_wire.items() if k != "messages"},
                    "Changed system or decode")
            packet = json.loads(w["messages"][1]["content"])
            intended = c["packet"]
            if a in ("DIRECT", "PAIR_DIRECT"):
                intended = {"task": intended["task"]}
            elif a == "PAIR_NOPLAN":
                intended = {k:v for k,v in intended.items() if k != "task_expert"}
            require(packet == intended, "Writer ablation changed task information")
            if k in refs:
                reply = receipt(refs[k], w, p["service"])
                provenance = {"archive": refs[k]}
            else:
                rep = links[k]
                reply = recs.physical[(WRITER, *rep)]
                provenance = {"physical": list(rep)}
                if a == "DIRECT":
                    uses[rep].append(u)
                    aliases["deployed_direct_using_same_physical_concurrent_direct"] += int(rep[1] == "PAIR_DIRECT")
                    aliases["deployed_direct_using_other_root_physical"] += int(rep[0] != u)
            row = make_row(c, a, reply, w)
            row["writer_provenance"] = provenance
            check.append(row)
    grade_jobs(check, p["cards"], recs)
    for row in check:
        require(row == expected[row["uid"], row["method"]], "Offline native score or delivery reconstruction differs")
    recs.audit[WRITER].update(logical=len(check), archived=len(refs), shared_new=len(links)-len(paid))
    aliases["distinct_new_deployed_direct_draws"] = len(uses)
    aliases["draws_used_by_two_or_more_deployed_roots"] = sum(len(us)>1 for us in uses.values())
    aliases["draws_used_by_two_or_more_source_groups"] = sum(len({p['cards'][u]['group'] for u in us})>1 for us in uses.values())
    pair_cost = {a: Counter() for a in PAIR}
    pair_lengths = defaultdict(list)
    group_count = 0
    for u in p["selected"]:
        if any((u, a) not in links for a in PAIR):
            continue
        observations = {a: recs.records[(WRITER, *links[u, a])] for a in PAIR}
        if not all(v["status"] == "OK" and (v.get("usage") or {}).get("total_tokens") is not None
                   for v in observations.values()):
            continue
        group_count += 1
        for a, v in observations.items():
            pair_cost[a].update({k:v["usage"][k] for k in ("prompt_tokens", "completion_tokens", "total_tokens")})
            pair_lengths[a].append(len(expected[u, a]["answer"]))
    matched = {"assigned_groups": len(p["selected"]), "all_three_delivered_and_metered": group_count,
               "three_way_usage": pair_cost, "median_delivered_characters": {a:median(v) for a,v in pair_lengths.items()}}
    domains = defaultdict(set)
    for c in p["cards"].values():
        domains[c["domain"]].add(c["group"])
    return {"freeze": sha(p), "settlement_sha256": sha(d), "logical_rows_verified": len(expected),
            "new_answer_assignments_reconstructed": len(check), "inherited_direct_rows": len(p["cards"])-sum(c["active"] for c in p["cards"].values()),
            "unique_source_groups_by_domain": {domain:len(s) for domain,s in domains.items()},
            "new_physical_total": len(recs.records), "automatic_retries": 0, "stages": recs.audit,
            "concurrent_matched_cost": matched,
            "deployed_draw_sharing": aliases}


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("--write", action="store_true")
    flag = cli.parse_args().write
    result = audit()
    if flag:
        ext.PROBE.freeze(HERE / "MATCHED_WRITER_COST.json", result["concurrent_matched_cost"])
        ext.PROBE.freeze(HERE / "RECEIPT_SUMMARY.json", {k:v for k,v in result.items() if k != "concurrent_matched_cost"})
    print(json.dumps(result, indent=2, sort_keys=True))
