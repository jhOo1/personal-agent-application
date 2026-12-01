"""Audit raw Detailed grades on the disclosed RPEval extension without changing them."""
from collections import Counter, defaultdict
import json

from extension_trial import ALIAS, ARMS, PRIVATE, ROOT, RPE_HELP, RUN
from inventory import HERE, READ, sha
from qamc_rpeval_terminal_judge_sensitivity import inspect, pair_bounds


TRACK = "DetailedJudge"
REFERENCE = "NATIVE"


def replies(run, service):
    stage = run / TRACK
    records = {r["request_sha256"]: r for _, _, r in READ(run / f"private/{TRACK}_ARCHIVE.json")}
    for path in (stage / "visible").glob("*/record.json"):
        r = READ(path)
        wire = READ(path.with_name("request.json"))
        digest = sha(wire)
        if r["request_sha256"] != digest or r["reference_config_sha256"] != service or digest in records:
            raise ValueError("Score receipt differs from its archived service-bound wire")
        answer = READ(path.with_name("response.json"))["answer"] if r["status"] == "OK" else None
        records[digest] = {**r, "answer": answer}
    return records


def score_wire_index(study, method=None):
    manifest = READ(study / "private/FROZEN.json")
    return {(row[0], row[2]): sha(row[5]) for row in manifest["wires"]
            if row[1] == TRACK and (method is None or row[2] == method)}


def main():
    pin = READ(PRIVATE / "EXTENSION_FROZEN.json")
    keep = {r["uid"]: r for r in pin["cards"] if r["domain"] == "RPEval"}
    original = RPE_HELP["WIDE"]
    prev_study = ROOT / "qwen_fixed_judge_wide_v1"
    baseline_wires = score_wire_index(prev_study, REFERENCE)
    baseline_answers = {(uid, arm): answer for uid, arm, answer in READ(original / "ANSWERS.json")
                        if uid in keep and arm == REFERENCE}
    labels = {r["uid"]: r["labels"] for r in READ(HERE.parent / "ipe_c_two_endpoint_completion_v1/RESULTS.json")["rows"]
              if r["uid"] in keep}
    if labels.keys() != keep.keys():
        raise ValueError("Cannot bind every RPEval task to the disclosed reference")
    current = READ(PRIVATE / "SETTLED.json")["rows"]
    texts = {**baseline_answers, **{(r["uid"], r["method"]): r["answer"] for r in current
                                   if r["uid"] in keep and r["actor_status"] == "OK"}}
    source = {REFERENCE: replies(prev_study, pin["service"]), "current": replies(RUN, pin["service"])}
    usable, flags = {}, defaultdict(Counter)
    for (uid, arm), answer in texts.items():
        frame = keep[uid]["score_frames"][TRACK]
        wire = {**RPE_HELP["DATA"].judge_wire_for(frame, answer), "model": ALIAS}
        digest = sha(wire)
        if arm == REFERENCE and baseline_wires[uid, arm] != digest:
            raise ValueError("Exact reference score frame changed")
        reply = source[REFERENCE if arm == REFERENCE else "current"].get(digest)
        if reply is None or reply["status"] != "OK":
            continue
        val = RPE_HELP["CROSS"]["score"](reply, keep[uid]["positions"], TRACK)
        if not val.get("match"):
            continue
        row = {"uid": uid, "method": arm, "answer": answer, "native_fields": val,
               "raw_scores": {"RPEvalJudge": reply["answer"]}}
        cell = inspect(row, labels[uid])
        usable[uid, arm] = cell
        flags[arm].update(cell["flags"])
    result = {}
    for a, b in (("INDEPENDENT_K", "GENERAL_ONE"), *[(a, REFERENCE) for a in ARMS]):
        totals = Counter()
        for uid in keep:
            left, right = usable.get((uid, a)), usable.get((uid, b))
            if left is None or right is None:
                continue
            lower, upper = pair_bounds(left, right)
            totals.update(tasks=1, positions=left["positions"], first_all=left["matched"], second_all=right["matched"],
                          minimum_delta=lower, maximum_delta=upper)
            if not (left["flags"] or right["flags"]):
                totals.update(clean_tasks=1, clean_positions=left["positions"],
                              first_clean=left["matched"], second_clean=right["matched"])
        result[f"{a}_vs_{b}"] = totals
    print(json.dumps({"flag_counts": flags, "pairs": result, "raw_scores_unchanged": True}, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
