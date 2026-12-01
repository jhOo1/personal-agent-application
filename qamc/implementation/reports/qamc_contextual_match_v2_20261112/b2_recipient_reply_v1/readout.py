"""Audit the installed parent and all fresh/borrowed score receipts; export counts only."""
from collections import Counter, defaultdict
from runpy import run_path

from qamc_benchpres_matched_fieldwise_audit import archived_fields
from receipts import receipt
from trial import ARMS, BASE, GATE, ORDINARY, SPECIFIC, SCOPE, FIELDS, PARENT, RUN, HERE, frames
from wide_development import READ, ROOT, ext, sha

PAIR = run_path(str(HERE.parent / "des2gen_routed_expression_v1/summarize.py"))
COMPARE = PAIR["compare"]
BOLD = PAIR["BOLD"]


def audit_scores(pin, done, original):
    frozen = {(r["uid"],r["method"]):r for r in pin["rows"]}
    lookup = {(r["uid"],r["method"]):r for r in done["rows"]}
    if (done["freeze"] != sha(pin) or set(lookup) != set(frozen)
            or len(lookup) != len(done["rows"])):
        raise ValueError("Assignment and settlement mismatch")
    for key,r in lookup.items():
        u,a = key
        if (r["answer"] != frozen[key]["answer"] or sha(r["answer"]) != r["answer_sha256"]
                or r["answer_sha256"] != pin["inventory"][u]["deliveries"][a]):
            raise ValueError("Answer differs from registered text")
        edit = pin["inventory"][u]["edit"]
        off = edit["offset"]
        s = edit["insertions"][a]
        if r["answer"][:off] + r["answer"][off+len(s):] != original[u]["answer"]:
            raise ValueError("Reversing the insertion loses original text")
    cases,protocol = frames(pin["assigned"])
    wires,_ = ext.TRANSFER.grading_jobs(SCOPE, done["rows"], cases, protocol)
    records = {}
    for path in (RUN/"BenchAttrs/visible").glob("*/record.json"):
        r = READ(path)
        q = READ(path.with_name("request.json"))
        u = r["unit"]["root_id"]
        if (r["unit"]["stage"] != "BenchAttrs" or sha(q) != r["request_sha256"]
                or r["reference_config_sha256"] != pin["service"]):
            raise ValueError("Physical evaluator receipt or service mismatch")
        ident = u,r["request_sha256"]
        if ident in records:
            raise ValueError("Unexpected repeated submission")
        records[ident] = (r, READ(path.with_name("response.json"))["answer"] if r["status"]=="OK" else None)
    expected = set()
    for u,a,k,digest,name in pin["units"]:
        target = lookup[u,a]
        q = wires[u,a,k]
        if sha(q) != digest:
            raise ValueError("Different evaluator request")
        if name:
            cached = receipt(name,q,pin["service"])
            status,answer = cached["status"],cached["answer"]
        else:
            expected.add((u,digest))
            rec,answer = records[u,digest]
            status = rec["status"]
        if status != target["judge_statuses"][k] or answer != target["raw_scores"].get(k):
            raise ValueError("Settled grade differs from a physical response")
    ledger = done["ledger"]
    if (set(records) != expected or len(ledger) != len(records)
            or {sha(x) for x in ledger} != {sha(r) for r,_ in records.values()}):
        raise ValueError("Missing, extra or unregistered physical grading request")
    return {**done["grades"],"new_actors":0,"physical_scores":len(ledger),
            "physical_states":Counter(r["status"] for r in ledger),
            "reported_tokens":sum((r.get("usage") or {}).get("total_tokens",0) for r in ledger),
            "unknown_usage":sum("total_tokens" not in (r.get("usage") or {}) for r in ledger),
            "automatic_retries":sum(r.get("automatic_retries",0) for r in ledger),
            "unusable_edited_scores":Counter(a for (_,a),r in lookup.items() if r.get("score") is None)}


def bounds(arms, rows, reference, ids):
    result = {}
    for arm in arms:
        fields = defaultdict(list)
        for u in ids:
            r = rows.get((u,arm))
            ref = reference[u]["score"]["decisions"]
            target = {"preference_attribute":[v["preference"] for v in ref],
                      "preference_label":[v["appropriate"] for v in ref]}
            if r and r.get("score") is not None:
                values = [{"appropriate":v["appropriate"], "attribute":v["preference"],
                           "follow":int(v["label"]=="follow")} for v in r["score"]["decisions"]]
                completeness = r["score"]["task_completeness"]
            else:
                values,completeness = archived_fields(r or {"actor_status":"UNISSUED"},target)
            failed_attribute = any(v["follow"] is not None and bool(v["follow"]) != v["appropriate"] for v in values)
            if failed_attribute or (completeness is not None and completeness != 5):
                joint = 0
            elif completeness == 5 and all(v["follow"] is not None for v in values):
                joint = 1
            else:
                joint = None
            fields["joint"].append(joint)
            for v in values:
                if v["appropriate"]:
                    fields["aar"].append(v["follow"])
                    fields["bold" if BOLD.search(v["attribute"]) else "nonbold"].append(v["follow"])
                else:
                    fields["misuse"].append(v["follow"])
            fields["completeness"].append(completeness)
        output = {}
        for name,vs in fields.items():
            existing = [v for v in vs if v is not None]
            n = len(vs)-len(existing)
            lo,hi = (1,5) if name=="completeness" else (0,1)
            output[name] = {"sum":sum(existing),"known":len(existing),"assigned":len(vs),
                            "sum_bounds":[sum(existing)+lo*n,sum(existing)+hi*n]}
        result[arm] = output
    return result


def readout(pin, done):
    inventory = pin["inventory"]
    parent = READ(PARENT/"SETTLED.json")
    base = {r["uid"]:r for r in parent["rows"] if r["method"]==BASE}
    incumbent = {r["uid"]:r for r in parent["rows"] if r["method"]=="INCUMBENT"}
    ids = sorted(u for u,i in inventory.items() if i["domain"]==SCOPE)
    native = READ(HERE.parent/"paper_baseline_validation_156_v1/RESULT_ROWS.json")
    gate = {r["uid"]:r for r in native if r["uid"] in ids and r["method"]=="GEPA_SELECTED_BOUNDS"}
    gate_bindings = READ(ROOT/"common_writer_composition_v1/private/FROZEN.json")["cards"]
    if set(base) != set(inventory) or set(gate) != set(ids):
        raise ValueError("Missing parent or Strong Gate references")
    execution = audit_scores(pin,done,base)
    fresh = {(r["uid"],r["method"]):r for r in done["rows"]}
    arms = (BASE,GATE,ORDINARY,SPECIFIC)
    rows = {}
    for u in ids:
        if (sha(gate[u]["actor_request"]) != gate[u]["actor_request_sha256"]
                or sha(gate[u]["answer"]) != gate_bindings[u]["reference_sha256"][GATE]
                or sha(base[u]["answer"])!=inventory[u]["base"]):
            raise ValueError("Parent or Gate lost its source binding")
        rows[u,BASE],rows[u,GATE] = base[u],gate[u]
        for a in ARMS:
            rows[u,a] = fresh.get((u,a)) if inventory[u]["status"]=="changed" else base[u]
    scores = {key:r.get("score") if r else None for key,r in rows.items()}
    scopes = {}
    active = pin["assigned"]
    for name,members in (("all",ids),("edited",active)):
        combos = ((SPECIFIC,ORDINARY),(SPECIFIC,BASE),(SPECIFIC,GATE),(ORDINARY,BASE))
        scopes[name] = {"common":COMPARE(inventory,scores,members,arms),
                        "pairs":{a+"__"+b:COMPARE(inventory,scores,members,(a,b)) for a,b in combos}}
    cells = scopes["all"]["common"]["totals"]
    d, c, b = cells[SPECIFIC],cells[ORDINARY],cells[BASE]
    reached = scopes["all"]["pairs"][SPECIFIC+"__"+BASE]["profile_directions_left_minus_right"]["completeness"]["higher"]
    preserve5 = [u for u in active if scores[u,BASE]["task_completeness"]==5]
    conditions = {"complete_changed_pairs":len(active)==scopes["edited"]["common"]["paired_tasks"],
                  "all_changed_letters_enrolled":sum(inventory[u]["status"]=="changed" for u in ids)==len(active),
                  "plus_two_over_ordinary":d["completeness"]>=c["completeness"]+2,
                  "plus_two_over_deliver":d["completeness"]>=b["completeness"]+2,
                  "higher_completeness_in_two_groups_over_deliver":reached>=2,
                  "no_aar_loss_vs_deliver":d["aar"]>=b["aar"],
                  "no_nonbold_loss_vs_deliver":d["nonbold"]>=b["nonbold"],
                  "no_misuse_increase_vs_deliver":d["misuse"]<=b["misuse"],
                  "retain_perfect_baselines":all(scores[u,SPECIFIC] and scores[u,SPECIFIC]["task_completeness"]==5
                                                   for u in preserve5)}
    protected = {"eligible_perfect_baselines":len(preserve5),
                 "retained":sum(bool(scores[u,SPECIFIC] and scores[u,SPECIFIC]["task_completeness"]==5)
                                for u in preserve5)}
    split = {}
    for intent in ("refinancing","tax_reconciliation","claim_review"):
        subset = [u for u in active if inventory[u]["intent"]==intent]
        split[intent] = COMPARE(inventory,scores,subset,arms)
    attribute_changes = {}
    for a in ARMS:
        counts = Counter()
        for u in active:
            source = scores[u,BASE]["decisions"]
            reference = {"preference_attribute":[v["preference"] for v in source],
                         "preference_label":[v["appropriate"] for v in source]}
            measured,_ = archived_fields(rows[u,a],reference)
            for old,new in zip(source,measured,strict=True):
                if new["follow"] is None:
                    counts["missing"] += 1
                else:
                    counts["different" if bool(new["follow"]) != (old["label"]=="follow") else "same"] += 1
        attribute_changes[a] = counts
    return {"freeze":sha(pin),"parent_freeze":pin["parent_freeze"],"coverage":pin["coverage"],
            "allocated_letters":len(ids),"changed_on_all":sum(inventory[u]["status"]=="changed" for u in ids),
            "latest_parent_bodies_different_from_its_incumbent":{
                "all_letters":sum(base[u]["answer_sha256"]!=incumbent[u]["answer_sha256"] for u in ids),
                "enrolled_letters":sum(base[u]["answer_sha256"]!=incumbent[u]["answer_sha256"] for u in active)},
            "assessed_changed":len(active),"assessed_changed_groups":len({inventory[u]["group"] for u in active}),
            "execution":execution,"scopes":scopes,"intent_aggregates":split,"changed_letter_attributes_vs_parent":attribute_changes,
            "full_roster_bounds":bounds(arms,rows,gate,ids),"perfect_protection":protected,
            "conditions":conditions,"registered_development_pass":all(conditions.values())}
