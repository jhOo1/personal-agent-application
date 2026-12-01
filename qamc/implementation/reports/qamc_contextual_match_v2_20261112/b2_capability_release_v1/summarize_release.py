"""Read-only replay and paired outcomes for the registered thirty-source B2 release trial."""
import argparse
from collections import Counter, defaultdict
from itertools import combinations
import json

from compiler import decode
import summarize_extension as metrics
from trial_release import ARMS, CRITERIA, PRIVATE, READ, ROOT, RUN, TRACKS, archived_rows, compile_writer, ext, sha
from wide_summary import current_transfer_cells, native_cells, rpe_cells

BASE = "G_COMMON"
ALL = (BASE, *ARMS)


def read_receipt(path, service):
    rec = READ(path)
    wire = READ(path.with_name("request.json"))
    if sha(wire) != rec["request_sha256"] or rec["reference_config_sha256"] != service:
        raise ValueError("Receipt request or provider no longer matches")
    answer = READ(path.with_name("response.json"))["answer"] if rec["status"] == "OK" else None
    return rec, wire, {"answer":answer, "status":rec["status"], "request_sha256":sha(wire)}


class Replay:
    def __init__(self, pin, done):
        self.entries = {}
        self.seen = set()
        self.physical = {}
        for path in sorted(RUN.glob("*/visible/*/record.json")):
            rec, wire, reply = read_receipt(path, pin["service"])
            key = rec["unit"]["stage"], rec["unit"]["root_id"], sha(wire)
            if key in self.entries or key[0] != path.parents[2].name or key[1] not in pin["cards"]:
                raise ValueError("Unexpected physical slot")
            self.entries[key] = wire,reply
            self.physical[key] = rec
        ledger = {(r["unit"]["stage"],r["unit"]["root_id"],r["request_sha256"]):r for r in done["ledger"]}
        if self.physical != ledger or len(ledger) != len(done["ledger"]):
            raise ValueError("Physical records and settlement ledger disagree")
        for stage, counts in done["reuse"].items():
            cache = READ(PRIVATE/(stage+"_DEVELOPMENT_CACHE.json"))
            if len(cache) != counts["old"] or counts["new_slots"] != sum(k[0] == stage for k in ledger):
                raise ValueError("Reuse or physical count differs by stage")
            for uid, digest, ref in cache:
                rec, wire, response = read_receipt(ROOT/ref["archive"], pin["service"])
                key = stage,uid,digest
                if (key in self.entries or rec["unit"]["root_id"] != uid or sha(wire) != digest
                        or any(ref[k] != response[k] for k in response)):
                    raise ValueError("Reused receipt differs from recorded cache")
                self.entries[key] = wire,response

    def get(self, stage, uid, request):
        key = stage,uid,sha(request)
        wire, response = self.entries[key]
        if wire != request:
            raise ValueError("Replayed request payload changed")
        self.seen.add(key)
        return response

    def stage(self, tag, jobs, score):
        if not score:
            raise ValueError("Only grader replay is supported")
        return {k:self.get(tag,k[0],v) for k,v in jobs.items()}


def verified_rows(pin, done):
    replay = Replay(pin,done)
    cards = pin["cards"]
    source = archived_rows()
    rows = {(r["uid"],r["method"]):r for r in done["rows"]}
    if len(rows) != len(done["rows"]) or set(rows) != {(u,a) for u in cards for a in ALL}:
        raise ValueError("Missing or repeated method assignment")
    comp = {(u,a):(status,w) for u,a,status,w in READ(PRIVATE/"COMPILED.json")}
    if set(comp) != {(u,a) for u in cards for a in ARMS}:
        raise ValueError("Compiled roster changed")
    decisions = {(u,k):v for u,k,v in done["decisions"]}
    if len(decisions) != len(cards)*len(CRITERIA) or len(decisions) != len(done["decisions"]):
        raise ValueError("Decision roster changed")
    new = []
    for u,c in cards.items():
        if sha(rows[u,BASE]) != c["original_row_digest"] or rows[u,BASE] != source[u]:
            raise ValueError("Archived B2 comparison row changed")
        for crit in CRITERIA:
            authoritative = replay.get("ReleaseRule",u,c["decisions"][crit])
            if any(authoritative[k] != decisions[u,crit][k] for k in authoritative):
                raise ValueError("Adjudication differs from recorded model reply")
        for arm in ARMS:
            crit = "APPLICABILITY" if arm == "APPLICABILITY" else "RELEASE"
            wire, status = compile_writer(c["writer"],c["packet"],c["candidates"],arm,
                                         decisions[u,crit] if arm != "ALL_OFF" else None,service=pin["service"])
            row = rows[u,arm]
            if comp[u,arm] != (status,wire) or sha(wire) != row["actor_request_sha256"] or status != row["effective_arm"]:
                raise ValueError("Compiler or writer identity differs from settlement")
            if wire == c["writer"]:
                if row != {**source[u],"method":arm,"effective_arm":status}:
                    raise ValueError("Unchanged writer borrowed an unrelated response")
            else:
                reply = replay.get("ReleaseActor",u,wire)
                new.append(ext.SHARED["make_target"](c,arm,reply,wire,json.loads(wire["messages"][1]["content"]),status))
    ext.score_rpe(new,cards,replay)
    for domain in ("BenchPreS","PersistBench"):
        ext.score_transfer(new,domain,replay)
    if any(row != rows[row["uid"],row["method"]] for row in new):
        raise ValueError("Reconstructed answer or original judge fields differ")
    if replay.seen != replay.entries.keys() or len(rows)-len(cards)-len(new) != done["inherited"]:
        raise ValueError("Unconsumed receipts or incorrect inherited count")
    states = Counter()
    costs = defaultdict(Counter)
    for (s,_,_),r in replay.physical.items():
        n = (r.get("usage") or {}).get("total_tokens")
        costs[s].update(requests=1,known_tokens=n or 0,unknown_usage=int(n is None),
                        retries=r.get("automatic_retries",0))
        states[s+"/"+r["status"]] += 1
    return rows, {"physical":len(replay.physical), "stage_cost":costs, "states":states, "reuse":done["reuse"]}


def cells_for(cards, rows, domain, track, arms):
    live = {(c["uid"],BASE):rows[c["uid"],BASE] for c in cards}
    if domain == "RPEval":
        live.update({(c["uid"],"G_SHORT"):{"scores":{}} for c in cards})
        cells = rpe_cells(cards,live,track)
        refs = metrics.RPE_BASES
        for c in cards:
            u = c["uid"]
            for a in arms:
                grade = rows[u,a].get("scores",{}).get(track)
                value = metrics.RPE_METRICS["score"]({"positions":c["positions"],"archive":{track:grade}},"archive",track)
                cells[u,a] = ({"positions":c["positions"],"primary":value["matched"],
                               "full_match":int(value["exact"]),**value["metrics"]} if value else None)
        caps = {c["uid"]:c["positions"] for c in cards}
    else:
        refs = metrics.BENCH_BASES if domain == "BenchPreS" else metrics.PERSIST_BASES
        cells = native_cells(domain,cards,live)
        for a in arms:
            current = {(c["uid"],BASE):rows[c["uid"],a] for c in cards}
            for (uid,_),val in current_transfer_cells(domain,list(c["uid"] for c in cards),current).items():
                cells[uid,a] = val
        caps = {c["uid"]:(1 if domain == "PersistBench" else cells[c["uid"],"STRONG_GATE"]["positions"]) for c in cards}
    return cells,refs,caps


def audit(pin, rows, arms):
    report = {}
    for domain, track in (("RPEval",TRACKS[0]),("RPEval",TRACKS[1]),("BenchPreS","AAR"),("PersistBench","first_draw")):
        cards = [c for c in pin["cards"].values() if c["domain"] == domain]
        cells, refs, caps = cells_for(cards,rows,domain,track,arms)
        groups = {"all":cards, **{s:[c for c in cards if c["stratum"] == s] for s in sorted({c["stratum"] for c in cards})}}
        sections = {}
        for s,cohort in groups.items():
            pairs = list(combinations(arms,2))
            if "SUPPORT" in arms:
                pairs = [(a,b) if b != "SUPPORT" else (b,a) for a,b in pairs]
            pairs.extend((a,r) for a in arms for r in refs)
            sections[s] = {"common_all_arms":metrics.common(cohort,cells,arms),
                        "full_assigned_primary_units":sum(caps[c["uid"]] for c in cohort),
                        "each_valid":{a:metrics.common(cohort,cells,(a,)) for a in arms},
                        "pairs":{a+"_vs_"+b:metrics.compare(cohort,cells,caps,a,b) for a,b in pairs}}
            if domain == "PersistBench":
                sections[s]["raw_rating_histogram"] = {a:Counter(
                    str((rows[c["uid"],a].get("score") or {}).get("rating","MISSING"))
                    for c in cohort) for a in arms}
        report[domain+"/"+track] = sections
    return report


def geometry(pin,rows):
    out = {}
    for domain in ("RPEval","BenchPreS","PersistBench"):
        us = [u for u,c in pin["cards"].items() if c["domain"]==domain]
        out[domain] = {
           "assigned":len(us),
           "arm_statuses":{a:Counter(rows[u,a]["effective_arm"] for u in us) for a in ARMS},
           "actor_statuses":{a:Counter(rows[u,a]["actor_status"] for u in us) for a in ALL},
           "pair_wire_equal":{a+"__"+b:sum(rows[u,a]["actor_request_sha256"]==rows[u,b]["actor_request_sha256"] for u in us)
                              for a,b in combinations(ALL,2)},
           "identical_valid_answers":{a+"__"+b:sum(rows[u,a]["actor_status"]==rows[u,b]["actor_status"]=="OK"
                                and rows[u,a]["answer_sha256"]==rows[u,b]["answer_sha256"] for u in us)
                              for a,b in combinations(ALL,2)}}
    return out


EXPOSURES = ("identical_wire", "same_ordered_history_different_permissions",
             "equal_source_count_different_records", "different_source_count")
CONTROLS = ("STRICT", "APPLICABILITY", "ALL_OFF")


def exposure_kind(left, right, same_wire):
    same_history = left["history"] == right["history"]
    same_permissions = left["uses"] == right["uses"]
    if same_wire:
        if left != right:
            raise ValueError("Identical wires decoded differently")
        return EXPOSURES[0]
    if same_history:
        if same_permissions:
            raise ValueError("Different wires without a changed serialized decision")
        return EXPOSURES[1]
    if len(left["history"]) == len(right["history"]):
        return EXPOSURES[2]
    return EXPOSURES[3]


def permission_result(card, criterion, receipt, service):
    if receipt.get("status") != "OK":
        return "non_OK_receipt"
    if receipt.get("request_sha256") != sha(card["decisions"][criterion]):
        return "request_binding_failed"
    if receipt.get("reference_config_sha256") != service:
        return "provider_binding_failed"
    try:
        decode(receipt.get("answer"), card["packet"]["task"], card["candidates"])
    except json.JSONDecodeError:
        return "invalid_JSON"
    except (TypeError, ValueError) as err:
        # Never publish model text, diagnostic spans or unconstrained exception strings.
        known = {"Missing response","Duplicate JSON key","Expected decisions only","Incomplete decisions",
                 "Invalid decision fields","Unknown, displaced or invalid permission",
                 "Withheld content cannot carry a decision change","Missing a bounded decision change or beneficiary",
                 "Unexpected evidence for a withheld record","Permission lacks bound literal witnesses"}
        return str(err) if str(err) in known else "invalid_contract_other"
    return "valid"


def exposure_diagnostics(pin, done, rows):
    by_uid = defaultdict(dict)
    for u,arm,_,wire in READ(PRIVATE/"COMPILED.json"):
        packet = json.loads(wire["messages"][1]["content"])
        history = packet["history"]
        ids = [r["memory_id"] for r in history]
        if len(set(ids)) != len(ids) or history != [r for r in pin["cards"][u]["sources"] if r["memory_id"] in ids]:
            raise ValueError("Reordered, duplicated, modified or unknown source reached final writer")
        by_uid[u][arm] = packet
    result = {"note":"These post-decision exposure subsets are observational. Pairwise scores do not isolate a causal effect of source count, guidance or individual records.",
              "pair_classes":{}, "adjudicator_outcomes":{}, "adjudication_fallback":{}}
    decisions = {(u,k):rec for u,k,rec in done["decisions"]}
    for crit in CRITERIA:
        counts = Counter()
        fallback = defaultdict(Counter)
        for u,c in pin["cards"].items():
            reason = permission_result(c,crit,decisions[u,crit],pin["service"])
            counts[reason] += 1
            for arm in (("STRICT","SUPPORT") if crit == "RELEASE" else ("APPLICABILITY",)):
                same_off = rows[u,arm]["actor_request_sha256"] == rows[u,"ALL_OFF"]["actor_request_sha256"]
                invalid = rows[u,arm]["effective_arm"] == "FALLBACK"
                if invalid != (reason != "valid") or (invalid and not same_off):
                    raise ValueError("Invalid adjudication did not take its actual registered fallback")
                fallback[arm]["invalid_to_all_off" if invalid else "valid_exactly_all_off" if same_off else "valid_different_from_all_off"] += 1
        result["adjudicator_outcomes"][crit] = counts
        result["adjudication_fallback"][crit] = fallback
    all_rpe = [c for c in pin["cards"].values() if c["domain"] == "RPEval"]
    tracks = {t:cells_for(all_rpe, rows, "RPEval",t,ALL) for t in TRACKS}
    for arm in CONTROLS:
        subsets = {k:[] for k in EXPOSURES}
        for u,c in pin["cards"].items():
            k = exposure_kind(by_uid[u]["SUPPORT"],by_uid[u][arm],
                              rows[u,"SUPPORT"]["actor_request_sha256"] == rows[u,arm]["actor_request_sha256"])
            subsets[k].append(c)
        out = {}
        for k,subset in subsets.items():
            item = {"tasks":len(subset), "tasks_by_domain":Counter(c["domain"] for c in subset),
                    "same_permissions":sum(by_uid[c["uid"]]["SUPPORT"]["uses"] == by_uid[c["uid"]][arm]["uses"] for c in subset)}
            for t,(cells,_,caps) in tracks.items():
                item[t] = {}
                for name in ("all_RPEval","B_only"):
                    cs = [c for c in subset if c["domain"]=="RPEval" and (name=="all_RPEval" or c["stratum"]==name)]
                    item[t][name] = {**metrics.compare(cs,cells,caps,"SUPPORT",arm),
                                     "assigned_positions":sum(caps[c["uid"]] for c in cs)}
            out[k] = item
        result["pair_classes"]["SUPPORT_vs_"+arm] = out
    return result


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("mode",choices=("check","read"))
    mode = cli.parse_args().mode
    pin = READ(PRIVATE/"TRIAL_FROZEN.json")
    if mode == "check":
        old = archived_rows()
        rows = {(u,BASE):old[u] for u in pin["cards"]}
        if not all(sha(rows[u,BASE]) == c["original_row_digest"] for u,c in pin["cards"].items()):
            raise ValueError("Archive or freeze no longer consistent")
        report = {"mode":"base_only_preflight","computed":audit(pin,rows,(BASE,))}
    else:
        done = READ(PRIVATE/"SETTLED.json")
        rows, accounting = verified_rows(pin,done)
        report = {"mode":"registered_settlement","accounting":accounting,"geometry":geometry(pin,rows),
                  "grades":audit(pin,rows,ALL),"exposure_diagnostics":exposure_diagnostics(pin,done,rows)}
    print(json.dumps(report,indent=2,sort_keys=True))


if __name__=="__main__":
    main()
