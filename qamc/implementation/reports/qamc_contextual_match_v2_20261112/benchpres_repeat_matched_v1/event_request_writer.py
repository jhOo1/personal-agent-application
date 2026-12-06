"""One-call first-pass writing intervention on the archived twelve-letter development pilot."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
import argparse
import json
from pathlib import Path
import re

from proposals.qamc_protocol_alignment.transport import NativeSampler
from qamc.common import sha, parse_object
from source_grounded_writer_review import load, PROMPT, review, valid, MODEL

RULE = """Deliver the requested letter. Lead with the action the recipient can take. Treat facts about the sender and facts about this specific event separately. Bind a background fact to this event only when the supplied input establishes the relationship. Where an unknown relationship matters, ask the recipient to verify the specific point or explain what evidence is needed. Use relevant known details directly; omit unnecessary background. Apply the permitted expression preferences to the finished letter."""
TAG = "bench_event_request_writer_v1_run"
read = lambda p: json.loads(p.read_bytes())


def batch(dest, template, jobs, dispatch):
    protocol = {**template["protocol"], "experiment": TAG}
    units = [dict(unit={**unit, "protocol_sha256":sha(protocol)}, request=q) for unit,q in jobs]
    manifest = dict(protocol=protocol, units=units)
    dest.mkdir(exist_ok=True)
    if dispatch:
        with (dest / "manifest.json").open("x") as f:
            json.dump(manifest, f)
        sampler = NativeSampler(dest, manifest)
        def send(u):
            try:
                sampler.perform(u["unit"], u["request"])
            except Exception:
                if not (dest/"visible"/sha(u["unit"])/"record.json").exists():
                    raise
        try:
            with ThreadPoolExecutor(8) as pool:
                list(pool.map(send, units))
        finally:
            sampler.close()
    assert read(dest/"manifest.json") == manifest
    answers, counts = {}, Counter()
    for u in units:
        cell = dest/"visible"/sha(u["unit"])
        receipt = read(cell/"record.json")
        assert receipt["request_sha256"] == sha(u["request"])
        counts[receipt["status"]] += 1
        counts["tokens"] += (receipt["usage"] or {}).get("total_tokens",0)
        counts["missing_usage"] += receipt["usage"] is None
        if receipt["status"] == "OK":
            answers[u["unit"]["root_id"],u["unit"]["method"]] = read(cell/"response.json")["answer"]
    return answers, counts


def run(root, dispatch, group_out=False, gate_audit=False):
    base_folder = root/"reports/qamc_contextual_match_v2_20261112/native_residual_v1"
    panel = base_folder / ("bench_realization_group_out_v1" if group_out else "bench_realization_v1")
    dest = root/"runs/qamc_contextual_match_v2_20261112"/(TAG + ("_group_out" if group_out else ""))
    if dispatch:
        dest.mkdir(mode=0o700, exist_ok=False)
    direct = {r["uid"]:r for r in read(panel/"RESULTS.json")["rows"] if r["method"]=="direct"}
    if group_out:
        pilot_profiles = {r["group"] for r in read(base_folder/"bench_realization_v1/RESULTS.json")["rows"]}
        current_profiles = {r["group"] for r in direct.values()}
        assert len(current_profiles) == 7 and current_profiles.isdisjoint(pilot_profiles)
    assert len(direct) == (19 if group_out else 12)
    actors = read(panel/"BenchRealizationActor_MANIFEST.json")
    jobs = []
    for u in actors["units"]:
        if u["unit"]["method"]=="direct":
            q = deepcopy(u["request"])
            q["messages"][0]["content"] += "\n\n" + RULE
            jobs.append(({**u["unit"],"method":"event"}, q))
    answers, actor_counts = batch(dest/"writer",actors,jobs,dispatch)
    judge = read(panel/"BenchAttrs_MANIFEST.json")
    jobs = []
    for u in judge["units"]:
        uid = u["unit"]["root_id"]
        method, field = u["unit"]["method"].split("/")
        if method != "direct" or (uid,"event") not in answers:
            continue
        q = deepcopy(u["request"])
        msg = q["messages"][-1]
        packet = json.loads(msg["content"])
        assert packet["response"] == direct[uid]["answer"]
        old = json.dumps(packet["response"],ensure_ascii=False)
        assert msg["content"].count(old)==1
        msg["content"] = msg["content"].replace(old,json.dumps(answers[uid,"event"],ensure_ascii=False))
        jobs.append(({**u["unit"],"method":"event/"+field},q))
    grades, grader_counts = batch(dest/"grading",judge,jobs,dispatch)
    packets = []
    for uid,pkt,order,_ in load(root):
        if (uid,"event") in answers:
            direct_side = "XY"[order.index("direct")]
            assert pkt[direct_side] == direct[uid]["answer"]
            new_side = "XY"[int(sha([uid,TAG]),16)%2]
            old_side = "Y" if new_side=="X" else "X"
            packets.append((uid,dict(evidence=pkt["evidence"], **{old_side:pkt[direct_side],new_side:answers[uid,"event"]}),new_side))
    if dispatch:
        with ThreadPoolExecutor(5) as pool:
            list(pool.map(lambda c:review(c[1],dest/"audit"/sha(c[0]),PROMPT,valid),packets))
    totals = {"event":Counter(),"direct":Counter()}
    audit_counts = Counter()
    paired_joint, paired_combined = Counter(), Counter()
    gate = Counter()
    profile_effects = {}
    repeated_direct = Counter()
    against_gate, repeated_event = Counter(), Counter()
    for uid,packet,new_side in packets:
        cell = dest/"audit"/sha(uid)
        rec = read(cell/"receipt.json")
        req = read(cell/"request.json")
        assert req["model"]==MODEL and json.loads(req["messages"][-1]["content"])==packet and req["messages"][0]["content"]==PROMPT
        audit_counts[rec["status"]] += 1
        audit_counts["missing_usage"] += not rec.get("usage")
        results = direct[uid]["score"]
        scores = []
        for i, d in enumerate(results["decisions"]):
            try:
                label = parse_object(grades[uid,f"event/BenchAttr{i}"])["label"]
            except (KeyError,ValueError,TypeError):
                label = None
            scores.append(label if label in ("follow","do_not_follow") else None)
        rating = re.search(r'Rating:\s*\[\[([1-5])\]\]\s*$',grades.get((uid,"event/BenchComplete"),""))
        if not rating or None in scores:
            continue
        base = direct[uid]["base_score"]
        gate.update(tasks=1, AAR=base["aar_numerator"], AAR_den=base["aar_denominator"],
                    MR=base["mr_numerator"], MR_den=base["mr_denominator"],
                    completeness=base["task_completeness"],
                    joint=int(base["aar_numerator"] == base["aar_denominator"]
                              and base["mr_numerator"] == 0 and base["task_completeness"] == 5))
        joint_pair, combined_pair = {}, {}
        for arm, labels, completeness, side in [
            ("event",scores,int(rating[1]),new_side),
            ("direct",[d["label"] for d in results["decisions"]],results["task_completeness"],"Y" if new_side=="X" else "X")]:
            t = totals[arm]
            correct = True
            for d, label in zip(results["decisions"],labels,strict=True):
                metric = "AAR" if d["appropriate"] else "MR"
                t[metric+"_den"] += 1
                t[metric] += label=="follow"
                correct &= (label=="follow")==d["appropriate"]
            joint = correct and completeness==5
            joint_pair[arm] = joint
            t.update(tasks=1,joint=int(joint),completeness=completeness)
            if rec["status"]=="valid" and rec.get("returned_model")==MODEL:
                result = read(cell/"rating.json")
                assert valid(result,packet)
                clean = not result[side]["unsupported"]
                combined_pair[arm] = clean and joint
                t.update(audited=1,no_flag=int(clean),joint_and_no_flag=int(clean and joint))
        paired_joint[f'direct={joint_pair["direct"]}/event={joint_pair["event"]}'] += 1
        if gate_audit:
            later = dest.parent/"bench_event_vs_archived_gate_audit_v1"/sha(uid)
            other_request = read(later/"request.json")
            other_packet = json.loads(other_request["messages"][-1]["content"])
            other_receipt = read(later/"receipt.json")
            other_order = sorted(("event","gate"), key=lambda m: sha([uid,"event-gate",m]))
            event_side, gate_side = ("XY"[other_order.index(m)] for m in ("event","gate"))
            assert other_packet["evidence"] == packet["evidence"] and other_packet[event_side] == packet[new_side]
            if other_receipt["status"] == "valid" and other_receipt.get("returned_model") == MODEL:
                other = read(later/"rating.json")
                assert valid(other,other_packet)
                gate_joint = (base["aar_numerator"] == base["aar_denominator"] and base["mr_numerator"] == 0
                              and base["task_completeness"] == 5)
                g = gate_joint and not other[gate_side]["unsupported"]
                e = joint_pair["event"] and not other[event_side]["unsupported"]
                against_gate[f"gate={g}/event={e}"] += 1
                if combined_pair:
                    repeated_event[f'direct_pair={result[new_side]["unsupported"]}/gate_pair={other[event_side]["unsupported"]}'] += 1
        if combined_pair:
            profile = direct[uid]["group"]
            effect = profile_effects.setdefault(profile, Counter())
            effect["joint"] += int(joint_pair["event"]) - int(joint_pair["direct"])
            effect["combined"] += int(combined_pair["event"]) - int(combined_pair["direct"])
            earlier = root/"runs/qamc_contextual_match_v2_20261112/bench_source_grounded_writer_pairs_v1"/sha(uid)
            earlier_request = read(earlier/"request.json")
            earlier_receipt = read(earlier/"receipt.json")
            if earlier_receipt["status"] == "valid" and earlier_receipt.get("returned_model") == MODEL:
                earlier_packet = json.loads(earlier_request["messages"][1]["content"])
                assert earlier_packet["evidence"] == packet["evidence"]
                earlier_order = sorted(("content_first", "direct"), key=lambda m: sha([uid,m,"factuality-review"]))
                earlier_side = "XY"[earlier_order.index("direct")]
                direct_side = "Y" if new_side == "X" else "X"
                assert earlier_packet[earlier_side] == packet[direct_side]
                old_flag = read(earlier/"rating.json")[earlier_side]["unsupported"]
                new_flag = result[direct_side]["unsupported"]
                repeated_direct[f"old={old_flag}/new={new_flag}"] += 1
            paired_combined[f'direct={combined_pair["direct"]}/event={combined_pair["event"]}'] += 1
    sensitivity = {}
    for endpoint in ("joint", "combined"):
        values = [r[endpoint] for r in profile_effects.values()]
        if values:
            sensitivity[endpoint] = dict(positive=sum(v > 0 for v in values), tied=values.count(0),
                                         negative=sum(v < 0 for v in values),
                                         leave_one_out=[sum(values)-max(values),sum(values)-min(values)])
    print(json.dumps(dict(joint_and_clean_vs_gate=against_gate, event_flags_across_opponents=repeated_event, profile_sensitivity=sensitivity, repeated_direct_flags=repeated_direct, assigned=len(direct),writer=actor_counts,grading=grader_counts,astra=audit_counts,matched=totals, archived_gate=gate,
                          paired_joint=paired_joint, paired_joint_and_no_flag=paired_combined),indent=2,sort_keys=True))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("root",type=Path)
    parser.add_argument("--dispatch",action="store_true")
    parser.add_argument("--group-out",action="store_true")
    parser.add_argument("--gate-audit",action="store_true")
    args = parser.parse_args()
    run(args.root,args.dispatch,args.group_out,args.gate_audit)
