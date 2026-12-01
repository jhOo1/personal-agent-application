"""Join the six registered criteria to physical middle/writer receipts without scores or masked packets."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
RUN = REPO / "runs" / HERE.parent.name / HERE.name
PRIVATE = RUN / "private"
MID_JUDGMENTS = "ac58f21b588c20cbfd0f06da6abe512b76e87dc2dd18bfa82cc19e62362cfe17"


def read(path):
    return json.loads(path.read_bytes())


def sha(obj):
    data = obj if isinstance(obj,str) else json.dumps(obj,ensure_ascii=False,separators=(",",":"),sort_keys=True)
    return hashlib.sha256(data.encode()).hexdigest()


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def receipt_lookup(stage):
    paths = {}
    for p in (RUN / stage / "visible").glob("*/record.json"):
        rec = read(p)
        k = rec["unit"]["root_id"], rec["unit"]["method"]
        check(k not in paths, "Duplicate physical receipt")
        paths[k] = p
    for u, a, d, filename in read(PRIVATE / (stage + "_TRACE_LINKS.json")):
        p = REPO / filename
        check((u,a) not in paths and read(p)["request_sha256"]==d, "Historical link differs")
        paths[u,a]=p
    return paths


def verified(path, service):
    r = read(path)
    w = read(path.with_name("request.json"))
    check(r["reference_config_sha256"] == service and r["request_sha256"] == sha(w), "Request binding differs")
    if r["status"] != "OK":
        return r, w, None
    check(r.get("received_done") and r.get("returned_models")==[w["model"]], "Unfinished stream or wrong writer")
    return r, w, read(path.with_name("response.json"))["answer"]


def decoded(answer):
    return json.JSONDecoder().raw_decode(answer[answer.index("{"):])[0]


def preserve(path, data):
    if path.exists():
        check(read(path)==data, "Existing flow artifact differs")
    else:
        path.write_text(json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True)+"\n")


def main():
    p = read(PRIVATE / "TRIAL_FROZEN.json")
    q = read(PRIVATE / "QUALIFIED_CASES.json")
    middle = read(PRIVATE / "MIDDLE_RESULT.json")
    doc = read(PRIVATE / "FLOW_MIDDLE_JUDGMENTS.json")
    check(sha(doc)==MID_JUDGMENTS and doc["qualification"]==sha(q) and doc["middle"]==sha(middle), "Middle review binding differs")
    observed = read(PRIVATE / "DELIVERED_ANSWERS.json")
    check(observed["freeze"] == sha(p), "Different final run")
    states = {(u,a):s for u,a,s in middle["status"]}
    hints = {(u,a):v for u,a,v in middle["notes"]}
    replies = {(u,a):v for u,a,v in middle["replies"]}
    obs = {(r["uid"],r["method"]):r for r in observed["rows"]}
    middle_physical = receipt_lookup("TraceMiddle")
    writer_physical = receipt_lookup("TraceWriter")
    final_notes = read(PRIVATE / "FLOW_FINAL_OBSERVATIONS.json")
    check(sha(final_notes)=="72efdfc4b2fb4d2eafc01d521e0ad459b9ee931d5e0773453ff6d566a515512b","Final case reading differs")
    final_reading = {(x["uid"], x["arm"]):x for x in final_notes["rows"]}
    critical = {r["uid"]:r for r in q["cases"]}
    count = Counter()
    per, bindings = [], []
    for item in doc["cases"]:
        u = item["uid"]
        case, c = critical[u], p["cards"][u]
        y0, pkt = c["y0"]["answer"], c["packet"]
        check(y0==case["delivered"]["COMPACT"]["answer"] and c["group"]==case["group"]==item["group"], "Wrong initial answer")
        sources={h["memory_id"]:h["text"] for h in pkt["history"]}
        check(all(sources[mid]==txt for mid,txt in case["source_quotes"].items()), "Critical original evidence absent")
        coverage = {"code":item["code"], "role":item["role"], "trace_class":item["trace_class"], "review_class":item["review_class"]}
        b = {"uid":u, "group":item["group"], "criterion":case["criterion"], "code":item["code"],
             "initial_answer_sha256":sha(y0), "authorized_packet_sha256":sha(pkt), "arms":{}}
        for a in ("REVIEW","TRACE"):
            k = u,a
            mr,mw,ma = verified(middle_physical[k],p["service"])
            check(mw==c["aux_wires"][a] and ma==replies[k]["answer"] and item["middle_response_hashes"][a]==sha(replies[k]), "Different middle receipt")
            mout=json.loads(mw["messages"][1]["content"])
            expected={"first_answer":y0}
            if a=="REVIEW":
                expected["authorized_writer_packet"]=pkt
            check(mout==expected, "Middle exposure differs")
            check(mr["status"]=="OK" and ma, "Unexpected transport failure in the six selected groups")
            parsed=decoded(ma)
            values = parsed["items" if a=="TRACE" else "notes"]
            numbers = item["trace_item_numbers" if a=="TRACE" else "review_note_numbers"]
            bound = {"physical_middle":str(middle_physical[k].relative_to(REPO)), "middle_status":mr["status"],
                     "middle_request":sha(mw), "middle_response":sha(ma), "targeted_evidence":[values[i-1] for i in numbers]}
            delivered=obs[k]
            if states[k]!="OK":
                misses = [i for i,x in enumerate(values,1) if x["quote"] not in y0]
                check(a=="TRACE" and item["code"]=="shared_menu" and states[k]=="INVALID_AUXILIARY" and misses==[2], "Unrecognized fallback")
                plain=lambda x:re.sub(r'\s+',' ',x.replace("**","")).strip()
                check(plain(values[1]["quote"]) in plain(y0), "Mismatch goes beyond quoted Markdown")
                check(k not in writer_physical and k not in hints and delivered["delivery_origin"]=="inherited_Y0_auxiliary_failure"
                      and delivered["answer"]==y0 and delivered["answer_sha256"]==sha(y0), "Fallback was not exact Y0")
                bound.update(nonliteral_indices=misses,final="NO_WRITER_INHERITED_Y0")
                coverage[a] = "INVALID_QUOTE_INHERITED_Y0"
                count["contract_fallback"]+=1
            else:
                notes=hints[k]
                if a=="TRACE":
                    check(all(x["quote"] in y0 for x in values)
                          and notes==[x["kind"].replace("_"," ")+": "+x["quote"] for x in values], "Unsupported trace text sent")
                else:
                    check(notes==values,"Review notes changed")
                wr,ww,wa=verified(writer_physical[k],p["service"])
                wd=json.loads(ww["messages"][1]["content"])
                private_notes=wd.pop("private_working_notes")
                check(wd==pkt and private_notes["items"]==notes and y0 not in ww["messages"][1]["content"],
                      "Authorized evidence or intermediate notes changed")
                check(ww["messages"][0]==c["compact_wire"]["messages"][0] and
                      {x:v for x,v in ww.items() if x!="messages"}=={x:v for x,v in c["compact_wire"].items() if x!="messages"},
                      "Writer or decoding changed")
                check(delivered["actor_status"]==wr["status"] and delivered["actor_request_sha256"]==sha(ww), "Wrong writer represented")
                if wa is not None:
                    check(delivered["answer_sha256"]==sha(delivered["answer"]), "Final delivery changed")
                bound.update(final=wr["status"], final_wire=sha(ww), final_physical=str(writer_physical[k].relative_to(REPO)),
                             writer_response_sha256=sha(wa) if wa else None, delivered_sha256=delivered['answer_sha256'],
                             note_sha256=sha(notes),critical_original_sources=list(case["source_quotes"]))
                coverage[a]=wr["status"]
                count["writer_requests_with_full_packet_and_matching_notes"]+=1
                count["writer_"+wr["status"]]+=1
            readout = final_reading[k]
            check(readout["code"]==item["code"] and all(w in delivered["answer"] for w in readout["literal_evidence"])
                  and readout["raw_answer_sha256"]==bound.get("writer_response_sha256",sha(y0)), "Final textual witness differs")
            bound.update(final_observation=readout["observation"], final_evidence=readout["literal_evidence"])
            coverage[a+"_final_observation"]=readout["observation"]
            b["arms"][a]=bound
        bindings.append(b)
        per.append(coverage)
    private={"freeze":sha(p),"middle":sha(middle),"middle_review":sha(doc),"final_review":sha(final_notes),"final":sha(observed),"cases":bindings}
    preserve(PRIVATE/"FLOW_EVIDENCE.json",private)
    public={"audited_groups":len(bindings),"opportunity_groups":4,"protection_groups":2,"middle_responses_OK":12,
            "semantic_review_fixed_before_final":sha(doc),"receipt_audit":count,"cases":per,
            "trace_coverage":Counter(x["trace_class"] for x in per), "review_guidance":Counter(x["review_class"] for x in per),
            "evidence_object_sha256":sha(private),"new_actor_or_judge_requests":0}
    preserve(HERE/"FLOW_SUMMARY.json",public)
    print(json.dumps(public,indent=2))


if __name__=="__main__":
    main()
