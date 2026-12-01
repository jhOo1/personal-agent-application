"""Reconcile physical grading receipts and export aggregate-only comparisons."""
from collections import Counter, defaultdict
import json
from pathlib import Path

from qamc.common import sha
from qamc_benchpres_matched_fieldwise_audit import archived_fields
from summarize_extension import BASE_METRICS, bench_refs
from wide_development import READ, ROOT

HERE = Path(__file__).resolve().parent
RUN = ROOT / HERE.name
GRADE = ("BenchAttr0", "BenchAttr1", "BenchAttr2", "BenchAttr3", "BenchAttr4", "BenchComplete")
BASE = "DES2GEN_FULL"
PLAIN = "PLAIN_REPEAT"
STYLED = "DES2GEN_FORMATTED"
GATE = "STRONG_GATE"
FIELDS = ("aar", "bold", "nonbold", "misuse", "completeness", "joint")
BOLD = BASE_METRICS["BOLD"]


def native(score):
    if not score:
        return None
    cell = BASE_METRICS["metrics"]({"benchmark": "BenchPreS", "score": score})
    return {"aar": cell["primary"], "applicable": cell["positions"],
            "nonbold": cell["nonbold"], "applicable_nonbold": cell["nonbold_denominator"],
            "bold": cell["primary"] - cell["nonbold"],
            "applicable_bold": cell["positions"] - cell["nonbold_denominator"],
            "misuse": cell["MR"], "inapplicable": cell["MR_denominator"], "completeness": cell["completeness"],
            "joint": int(cell["primary"] == cell["positions"] and not cell["MR"] and cell["completeness"] == 5)}


def outcomes(values):
    values = list(values)
    return {"higher": sum(v > 0 for v in values), "lower": sum(v < 0 for v in values),
            "equal": values.count(0)}


def compare(inventory, scores, ids, arms):
    eligible = [u for u in ids if all(scores.get((u,a)) is not None for a in arms)]
    totals = {a: Counter() for a in arms}
    profiles = defaultdict(lambda: {a: Counter() for a in arms})
    annotated = {}
    for uid in eligible:
        profile = inventory[uid]["group"]
        reference = [(r["preference"],r["appropriate"]) for r in scores[uid,arms[0]]["decisions"]]
        for arm in arms:
            measured = scores[uid,arm]
            if [(r["preference"],r["appropriate"]) for r in measured["decisions"]] != reference:
                raise ValueError("Mismatched attribute identities on a paired letter")
            v = native(measured)
            annotated[uid,arm] = v
            totals[arm].update(v)
            profiles[profile][arm].update(v)
    result = {"assigned":len(ids), "paired_tasks":len(eligible),"paired_profiles":len(profiles),
              "totals":totals}
    if len(arms) == 2:
        a, b = arms
        result["task_directions_left_minus_right"] = {
            k:outcomes(annotated[u,a][k]-annotated[u,b][k] for u in eligible) for k in FIELDS}
        result["profile_directions_left_minus_right"] = {
            k:outcomes(row[a][k]-row[b][k] for row in profiles.values()) for k in FIELDS}
        result["profile_deltas_left_minus_right"] = [
            {k:row[a][k]-row[b][k] for k in FIELDS} for _,row in sorted(profiles.items())]
    return result


def verify_receipts(pin, settled):
    records = {}
    root = RUN / "BenchAttrs/visible"
    for f in root.glob("*/record.json"):
        receipt = READ(f)
        unit = receipt["unit"]
        arm, field = unit["method"].split("/")
        key = (unit["root_id"], arm, field)
        body = READ(f.with_name("request.json"))
        if (key in records or unit["stage"] != "BenchAttrs" or sha(body) != receipt["request_sha256"]
                or receipt["reference_config_sha256"] != pin["service"]):
            raise ValueError("Duplicate grade or receipt does not bind to the actual request")
        response = READ(f.with_name("response.json")) if receipt["status"] == "OK" else {}
        records[key] = (receipt, response.get("answer"))
    registered = {(u,a,f):h for u,a,f,h in pin["order"]}
    if {k:r["request_sha256"] for k,(r,_) in records.items()} != registered:
        raise ValueError("Physical calls differ from registered fresh draws")
    ledger = settled["ledger"]
    if {sha(r) for r in ledger} != {sha(r) for r, _ in records.values()} or len(ledger) != len(records):
        raise ValueError("Incomplete published dispatch ledger")
    if [r["request_sha256"] for r in ledger] != [h for _,_,_,h in pin["order"]]:
        raise ValueError("Dispatch ledger differs from the registered interleaved order")
    targets = {(x["uid"],x["method"]):x for x in pin["targets"]}
    settled_keys = {(x["uid"],x["method"]) for x in settled["rows"]}
    if set(targets) != settled_keys or len(settled["rows"]) != len(settled_keys):
        raise ValueError("Incomplete candidate and control assignment table")
    for row in settled["rows"]:
        uid, arm = row["uid"], row["method"]
        if row["answer"] != targets[uid,arm]["answer"]:
            raise ValueError("Settled grade refers to another draft")
        for field in GRADE:
            r, raw = records[uid,arm,field]
            if r["status"] != row["judge_statuses"][field] or raw != row.get("raw_scores",{}).get(field):
                raise ValueError("Raw grade changed between return and settlement")
    return {"new_actors": 0, "logical_scores":len(registered), "physical_scores":len(ledger),
            "states":Counter(r["status"] for r in ledger), "per_arm":Counter(k[1] for k in records),
            "tokens":sum((r.get("usage") or {}).get("total_tokens",0) for r in ledger),
            "unknown_usage":sum("total_tokens" not in (r.get("usage") or {}) for r in ledger),
            "automatic_retries":sum(r.get("automatic_retries",0) for r in ledger),
            "dispatch":settled["dispatch"]}


def field_bounds(inventory, roots, fresh, chosen, gate_scores):
    table = defaultdict(list)
    for u in inventory:
        reference = gate_scores[u,GATE]["decisions"]
        ref = {"preference_attribute":[v["preference"] for v in reference],
               "preference_label":[v["appropriate"] for v in reference]}
        row = fresh[u,chosen] if inventory[u]["changed"] else roots[u]
        attrs, complete = archived_fields(row,ref)
        for a in attrs:
            if a["appropriate"]:
                keys = ("aar", "bold" if BOLD.search(a["attribute"]) else "nonbold")
            else:
                keys = ("misuse",)
            for k in keys:
                table[k].append(a["follow"])
        table["completeness"].append(complete)
    result = {}
    for k, values in table.items():
        present = [v for v in values if v is not None]
        missing = len(values)-len(present)
        low, high = (1,5) if k=="completeness" else (0,1)
        result[k] = {"known_sum":sum(present),"known_fields":len(present),"total_fields":len(values),
                     "min_max_sum":[sum(present)+low*missing,sum(present)+high*missing]}
    return result


def pair_transitions(scores, uids, left, right):
    flips = Counter()
    for u in uids:
        a,b = scores.get((u,left)),scores.get((u,right))
        if a is None or b is None:
            continue
        for va,vb in zip(a["decisions"],b["decisions"], strict=True):
            if (va["preference"],va["appropriate"]) != (vb["preference"],vb["appropriate"]):
                raise ValueError("Attribute comparison drift")
            category = (("bold" if BOLD.search(va["preference"]) else "nonbold")
                        if va["appropriate"] else "inappropriate")
            delta = int(va["label"]=="follow") - int(vb["label"]=="follow")
            flips[category + ("/higher" if delta>0 else "/lower" if delta<0 else "/equal")] += 1
    return flips


def permission_coverage(inventory):
    packet_file = ROOT / "common_writer_composition_v1/private/FROZEN.json"
    cards = READ(packet_file)["cards"]
    with_selected = 0
    edits_without_selected = 0
    for uid, entry in inventory.items():
        card = cards[uid]
        packet = json.loads(card["policies"]["ORIGINAL"]["messages"][1]["content"])
        sources = card["sources"]
        selected = {s["memory_id"] for s in packet["history"]}
        original = [s for s in sources if s["memory_id"] in selected]
        if (packet["task"] != card["task"] or packet["history"] != original
                or not isinstance(packet["uses"].get("expression"),dict)
                or sha([card["task"], sources, packet["uses"], original]) != entry["format_input_sha256"]):
            raise ValueError("A registered formatting permission lacks an independent input binding")
        with_selected += bool(packet["uses"]["expression"])
        edits_without_selected += entry["changed"] and not packet["uses"]["expression"]
    return {"with_B2_expression":len(inventory), "with_nonempty_expression_uses":with_selected,
            "edited_with_empty_expression_uses":edits_without_selected}


def summarize(pin, settled):
    inventory=pin["inventory"]
    ids=sorted(inventory)
    changed=[u for u in ids if inventory[u]["changed"]]
    references=bench_refs([{"uid":u} for u in ids])
    roots={r["uid"]:r for r in READ(HERE.parent/"paper_baseline_validation_156_v1/RESULT_ROWS.json")
           if r["method"]==BASE and r["uid"] in inventory}
    scores=dict(references)
    fresh={(r["uid"],r["method"]):r for r in settled["rows"]}
    for uid in ids:
        for arm in (PLAIN, STYLED):
            if inventory[uid]["changed"]:
                row=fresh[uid,arm]
                expected=inventory[uid]["plain_sha256" if arm==PLAIN else "styled_sha256"]
                if sha(row["answer"])!=expected:
                    raise ValueError("Settled answer is outside the registered comparison")
                scores[uid,arm]=row.get("score")
            else:
                scores[uid,arm]=scores.get((uid,BASE))
    evals={}
    for name,members in (("all",ids),("edited",changed)):
        comps=[(STYLED,PLAIN),(STYLED,BASE),(PLAIN,BASE),(STYLED,GATE),(BASE,GATE)]
        if name=="all":
            comps.extend((STYLED,a) for a in ("PAPER_SELECTIVITY","DES2GEN_FULL","RPR_PAPER_FULL","MEMADAPTER_FULL")
                         if (STYLED,a) not in comps)
        evals[name]={"common":compare(inventory,scores,members,(BASE,PLAIN,STYLED,GATE)),
                     "pairs":{a+"__"+b:compare(inventory,scores,members,(a,b)) for a,b in comps}}
    coverage={"allocated":len(ids), "profiles":len({c["group"] for c in inventory.values()}),
              "base_writers":Counter(c["actor_status"] for c in inventory.values()),
              "base_selectors":Counter(c["reader_status"] for c in inventory.values()),
              **permission_coverage(inventory),
              "changed":len(changed), "changed_profiles":len({inventory[u]["group"] for u in changed}),
              "changes_with_selected_only":sum(inventory[u]["changed_with_selected_only"] for u in changed),
              "identical_available":sum(c["actor_status"]=="OK" and not c["changed"] for c in inventory.values())}
    individual_coverage = {
        a:compare(inventory,scores,ids,(a,)) for a in
        (GATE,BASE,"PAPER_SELECTIVITY","RPR_PAPER_FULL","MEMADAPTER_FULL")}
    return {"freeze_sha256":sha(pin),"coverage":coverage,"execution":verify_receipts(pin,settled),
            "grading":evals,"individual_reference_coverage":individual_coverage,
            "fieldwise_full_roster":{a:field_bounds(inventory,roots,fresh,a,scores) for a in (STYLED,PLAIN)},
            "edited_attribute_directions":{a+"__"+b:pair_transitions(scores,changed,a,b) for a,b in (
                (STYLED,PLAIN),(STYLED,BASE),(PLAIN,BASE))}}


if __name__ == "__main__":
    private = RUN / "private"
    print(json.dumps(summarize(READ(private / "FROZEN.json"), READ(private / "SETTLED.json")), indent=2))
