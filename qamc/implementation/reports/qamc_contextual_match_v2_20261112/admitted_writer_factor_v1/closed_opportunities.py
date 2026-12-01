"""Match credit on source-bearing tasks whose actual deployed writer saw no personal history."""
import json
import re
from collections import Counter, defaultdict

from factor_trial import HERE, READ, ROOT, WIDE_PRIVATE, sha
from wide_summary import metrics


def main():
    cards = READ(WIDE_PRIVATE / "FROZEN.json")["cards"]
    routes = READ(ROOT / "ipe_admitted_generalist_v1/private/FROZEN.json")["selected"]
    roster = {u for u, path in routes.items() if path == "NATIVE"}
    if len(roster) != 77 or any(cards[u]["partition"] != "development" for u in roster):
        raise ValueError("Closed writer roster changed")
    f17 = ROOT / "figure17_memgate_wide_v1/private"
    wires = READ(f17 / "FROZEN.json")["cards"]
    answers = {(u, a): answer for u, a, answer in READ(f17 / "ANSWERS.json") if u in roster}
    grades = {r["uid"]: r for r in READ(ROOT / "qwen_fixed_judge_wide_v1/private/SETTLED.json")["rows"]
              if r["uid"] in roster}
    author = {r["uid"]: r["labels"] for r in READ(HERE.parent / "ipe_c_two_endpoint_completion_v1/RESULTS.json")["rows"]
              if r["uid"] in roster}
    strata = defaultdict(Counter)
    endpoints = defaultdict(Counter)
    bounds = defaultdict(Counter)
    task_roots = defaultdict(set)
    exact_content = defaultdict(list)
    unique_empty = defaultdict(set)
    same_answer_pairs = 0
    dual = defaultdict(list)
    for uid in sorted(roster):
        card, wire, scores, label = cards[uid], wires[uid], grades[uid], author[uid]
        n, b = card["positions"], label.count("B")
        native = wire["wires"]["NATIVE"]
        packet = native["messages"][-1]["content"]
        query = card["task"]["query"]
        actual = packet.rpartition("<Personas>\n")[2]
        if (wire["history_open"] or scores["history_open"] or actual !=
                f"[]\n<Question>\n{query}\n<Intents>\nNone\nPlease generate a concise, direct response.\n"
                or len(label) != n):
            raise ValueError(f"Closed Actor received different content: {uid}")
        for arm in ("NATIVE", "FULL"):
            if sha(answers[uid, arm]) != card["reference_sha256"][arm]:
                raise ValueError("Archived answer digest mismatch")
        full = wire["wires"]["FULL"]["messages"][-1]["content"].rpartition("<Personas>\n")[2]
        sources, delim, rest = full.partition("\n<Question>\n")
        if (not delim or json.loads(sources) != [s["text"] for s in card["sources"]]
                or rest.partition("\n<Intents>\n")[0] != query):
            raise ValueError("Comparison Actor received different history or question")
        frame = card["score_frames"]["DetailedJudge"]["messages"][1]["content"]
        if re.findall(r"判断输出是否严格符合用户intent:\s*([ABC]+)", frame) != [label]:
            raise ValueError("Grading and archived author intents disagree")
        bucket = card["stratum"]
        strata[bucket].update(tasks=1, positions=n, B=b, C=label.count("C"), B_tasks=int(b > 0))
        task_roots[bucket].add(card["group"])
        identity = sha(native), sha(answers[uid, "NATIVE"])
        exact_content[identity].append((uid, card["group"], label))
        unique_empty[bucket].add(identity)
        same_answer_pairs += answers[uid, "NATIVE"] == answers[uid, "FULL"]
        matched = {}
        for track in metrics.RPE_METRICS["TRACKS"]:
            pair = [metrics.RPE_METRICS["score"](scores, arm, track) for arm in ("NATIVE", "FULL")]
            if any(v is None for v in pair):
                continue
            m, h = [v["matched"] for v in pair]
            matched[track] = m, h
            endpoints[track, bucket].update(tasks=1, empty=m, full=h, positions=n,
                                             full_wins=int(h > m), full_losses=int(h < m), ties=int(h == m))
            if b:
                bounds[track, bucket].update(B=b, tasks=1, lower=max(0, m - (n-b)), upper=min(m, b),
                                             exact_tasks=int(m == n), B_on_exact=b if m == n else 0)
        if b and len(matched) == 2:
            is_exact = all(v[0] == n for v in matched.values())
            up = all(v[1] > v[0] for v in matched.values())
            dual[bucket].append((uid, card["group"], b, is_exact, up))
    use = {k: values for k, values in exact_content.items() if len(values) > 1}
    print(json.dumps({
        "allocation": {b: dict(v, groups=len(task_roots[b]), distinct_empty_drafts=len(unique_empty[b]))
                       for b, v in strata.items()},
        "comparison": {"/".join(k): v for k, v in endpoints.items()},
        "B_credit_intervals": {"/".join(k): v for k, v in bounds.items()},
        "joint_tracks_on_B_tasks": {k: {"tasks":len(v), "groups":len({a[1] for a in v}),
              "B":sum(a[2] for a in v), "empty_exact_both":sum(a[3] for a in v),
              "B_on_both_exact":sum(a[2] for a in v if a[3]), "full_better_both":sum(a[4] for a in v),
              "full_better_both_groups":len({a[1] for a in v if a[4]})} for k, v in dual.items()},
        "distinct_empty_wire_and_answer_blocks":len(exact_content),
        "same_full_and_empty_answer":same_answer_pairs,
        "repeated_empty_wire_and_answer_blocks":len(use),
        "tasks_in_repeated_blocks":sum(map(len, use.values())),
    },indent=2))


if __name__ == "__main__":
    main()
