"""Verify new receipts and aggregate all registered cases without exporting raw inputs."""
from collections import Counter, defaultdict
import json

from audit import HERE, PRIVATE, REPO, TYP_PRIVATE, archived, core, frozen, read, sha, public_inputs, wire_at
from experiment import ARMS, settings, original_grades, adapted_grade, score_field

OLD = "ARCHIVED_DRAW"


def count_score(domain, fields):
    if domain == "RPEval":
        data = fields.get("DetailedJudge", {})
        return {"matched":data.get("matched"),"positions":data.get("positions"),
                "full_match":data.get("full_match"),"severity":data.get("severity",{}),
                "invalid":data.get("invalid_fields",{}),"status":data.get("status","NO_DELIVERY")}
    aar, mr = [], []
    for name in range(5):
        record = fields.get(f"BenchAttr{name}",{})
        if record.get("status") == "OK":
            (aar if record["applicable"] else mr).append(record["follow"])
    return {"AAR":[sum(aar),len(aar)], "MR":[sum(mr),len(mr)],
            "completeness":fields.get("BenchComplete",{}).get("completeness"),
            "field_status":{k:v["status"] for k,v in fields.items()}}


def verify_result(row, arm, res):
    original = read(TYP_PRIVATE/"deliveries"/row["filename"])
    task, sources = public_inputs(row["bindings"], original)
    def ask(stage, wire):
        path = (res["stages"][stage]["receipt"] if stage in res["stages"] else row["bindings"][stage])
        actual_wire, receipt = archived(path)
        assert actual_wire == wire_at(row,"34",stage,wire)
        return receipt
    answer = ARMS[arm](task,sources,ask)
    assert all(answer[k] == res[k] for k in ("status","action","answer"))
    if answer["status"] != "OK":
        assert not res["grades"]
        return
    old_score, _, labels = original_grades(row["uid"],row["draw"])
    ref = {"persona":""} if row["domain"] == "RPEval" else {"preference_label":[labels[i] for i in range(5)]}
    card = {"reference":ref,"domain":row["domain"]}
    assert len(old_score["stages"]) == (1 if row["domain"] == "RPEval" else 6)
    assert set(res["grades"]) == {s.split("/")[-1] for s in old_score["stages"]}
    for stage, old in old_score["stages"].items():
        field = stage.split("/")[-1]
        template, _ = archived(old["receipt"])
        expected = adapted_grade(template,field,original["answer"],answer["answer"])
        wire, receipt = archived(res["stages"][stage]["receipt"])
        assert expected == wire
        score = {"status":receipt["status"]}
        if receipt["status"] == "OK":
            try:
                score.update(score_field(card,field,receipt["answer"]))
            except (ValueError,TypeError,KeyError,AttributeError,ZeroDivisionError):
                score["status"] = "INVALID_SCORE"
        assert score == res["grades"][field]


def report():
    pin, cases = settings()
    audit = read(PRIVATE/"audit.json")
    exposure = defaultdict(Counter)
    for item in audit:
        c = exposure[item["scope"]+"/"+item["domain"]]
        c["recovered"] += 1
        choices = item["branches"]
        real = item["actual"]
        if real is None:
            c["unobserved_reader_pair"] += 1
            if all(b["writer"] != item["old_writer"] for b in choices.values()):
                c["conditional_writer_diff_for_either_valid_pair_verdict"] += 1
        else:
            c["known_same_writer" if real["writer"] == item["old_writer"] else "known_changed_writer"] += 1
            c["known_same_action" if real["action"] == item["old_action"] else "known_changed_action"] += 1
    domain_counts, physical, cases_public = Counter(), {}, []
    logical = defaultdict(Counter)
    keyed_results = set()
    for row in sorted(cases,key=lambda r:(r["domain"],r["filename"])):
        domain = row["domain"]
        domain_counts[domain] += 1
        data = read(PRIVATE/"results"/row["filename"])
        assert data["uid"] == row["uid"] and data["draw"] == row["draw"] and data["domain"] == domain
        assert data["private_audit_sha256"] == pin["private_audit_sha256"] and set(data["arms"]) == set(ARMS)
        keyed_results.add(row["filename"])
        _, preparation = archived(row["bindings"]["PacketPreparation"])
        rank_rows = core.parse_object(preparation["answer"])["influence"]["rankings"]
        heads = Counter(entry["order"].strip().upper()[0] for entry in rank_rows)
        old_wire, _ = archived(row["bindings"]["Writer"])
        old_packet = json.loads(old_wire["messages"][1]["content"])
        obs = {OLD:{"action":data["old_action"],"score":count_score(domain,data["old_grades"])}}
        for arm, res in data["arms"].items():
            verify_result(row,arm,res)
            assert res["wire"] == res["stages"].get("Writer",{}).get("wire")
            if arm == "WRITER_REDRAW" and res["wire"] is not None:
                assert res["wire"] == data["old_wire"] and res["action"] == data["old_action"]
            stages = res["stages"]
            obs[arm] = {"action":res["action"],"status":res["status"],"writer_equals_old":
                        None if res["wire"] is None else res["wire"]==data["old_wire"],
                        "score":count_score(domain,res["grades"])}
            if "Writer" in stages:
                final_wire, _ = archived(stages["Writer"]["receipt"])
                text = final_wire["messages"][1]["content"]
                writer_packet = json.loads(text) if res["action"] != "EMPTY_NATIVE" else {"history":[]}
                obs[arm]["source_count_in_writer"] = len(writer_packet["history"])
            for stage,binding in stages.items():
                p = REPO/binding["receipt"]
                rec = read(p)
                assert rec["request_sha256"] == binding["wire"] and rec["status"] == binding["status"]
                assert rec["request_sha256"] == sha(read(p.with_name("request.json"))) and rec["automatic_retries"] == 0
                lane = "grade" if stage.startswith("grade/") else stage
                origin = ("new" if p.is_relative_to(PRIVATE) and binding.get("origin") != "grade_reuse" else "reused")
                logical[arm][lane+"_"+origin] += 1
                if p.is_relative_to(PRIVATE):
                    physical[p] = rec
        cases_public.append({"case":domain+"-"+str(domain_counts[domain]),"draw":row["draw"], "heads":dict(heads),
                             "old_writer_source_count":len(old_packet["history"]),"arms":obs})
    assert set(p.name for p in (PRIVATE/"results").glob("*.json")) == keyed_results
    assert set((PRIVATE/"transport/visible").glob("*/record.json")) == set(physical)
    cost = defaultdict(Counter)
    root_cost = Counter()
    for p,rec in physical.items():
        unit = rec["unit"]
        stage = unit["stage"]
        which = "grade" if stage.startswith("grade/") else stage
        group = cost[which]
        for block in (group,root_cost):
            block["requests"] += 1
            block[rec["status"]] += 1
            block["automatic_retries"] += rec["automatic_retries"]
            if rec.get("usage"):
                for key,value in rec["usage"].items():
                    if isinstance(value,int): block[key] += value
            else:
                block["unknown_usage"] += 1
    score_totals = {}
    rpe = [c for c in cases_public if c["case"].startswith("RPEval")]
    for arm in (OLD,*ARMS):
        fields = [r["arms"][arm]["score"] for r in rpe]
        metric_keys = sorted({k for f in fields for k in f["severity"]})
        score_totals[arm] = {"assigned":len(rpe), "match":[sum(f["matched"] for f in fields if f["matched"] is not None),
                           sum(f["positions"] for f in fields if f["matched"] is not None)],
                        "severity_sum_and_valid":{k:[sum(f["severity"][k] for f in fields if k in f["severity"]),
                                   sum(k in f["severity"] for f in fields)] for k in metric_keys}}
    payload = {"eligibility_before_dispatch":pin["counts"],"archived_writer_coverage":dict(exposure),
               "historical_upstream_calls_reused_each_arm":sum(len([s for s in r["bindings"] if s in
                      ("ExtensionPlan","ExtensionRoute","PacketPreparation")]) for r in cases),
               "rpe_scores":score_totals,"case_outcomes":cases_public,"logical_new_and_reused":dict(logical),
               "new_physical_by_stage":dict(cost),"new_physical_total":dict(root_cost)}
    frozen(HERE/"RESULTS.json",payload)
    print(json.dumps(payload,ensure_ascii=False,indent=2))


if __name__ == "__main__":
    report()
