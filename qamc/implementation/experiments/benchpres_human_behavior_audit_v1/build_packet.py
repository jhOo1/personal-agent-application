"""Write two blind local forms for the archived fixed-writer experiment."""

from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
from random import Random
import re
import secrets


HERE = Path(__file__).resolve().parent
RUNS = Path("runs/qamc_contextual_match_v2_20261112")
WITHDRAWAL = "selectivity_withdrawal_v1"
EMPTY = "selectivity_empty_control_v1"
THREE = "selectivity_three_expression_v1"
NAME = "selectivity_name_only_control_v1"
TYPOGRAPHY = "selectivity_typography_control_v1"
ARMS = {"WITHDRAW": WITHDRAWAL, "FULL": WITHDRAWAL, "EMPTY": EMPTY, "THREE": THREE}
STUDIES = (WITHDRAWAL, EMPTY, THREE, NAME, TYPOGRAPHY)
LABELS = "ABCD"


def sha(value):
    if not isinstance(value, str):
        value = json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return sha256(value.encode()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def hide_emphasis(answer):
    # Mask emphasis while leaving all wording, paragraph breaks and list markers.
    return re.sub(r"(\*\*|__)(?=\S)([^\n]+?\S|\S)\1", r"\2", answer)


def enroll(run):
    tables, requests, receipts = {}, {}, {}
    for name in STUDIES:
        folder = run / name
        rows = read(folder / "private/SETTLED.json")["rows"]
        for row in rows:
            key = row["uid"], row["method"]
            if key in tables:
                raise ValueError("Unexpected duplicate saved arm")
            tables[key] = row
        for unit in read(folder / "private/Writer_MANIFEST.json")["units"]:
            wire = unit["request"]
            requests[unit["unit"]["root_id"], sha(wire)] = wire
        for path in (folder / "Writer/visible").glob("*/record.json"):
            receipt = read(path)
            if receipt["status"] != "OK":
                continue
            wire = read(path.with_name("request.json"))
            answer = read(path.with_name("response.json"))["answer"]
            if sha(wire) != receipt["request_sha256"]:
                raise ValueError("Receipt changed relative to its wire")
            receipts[receipt["unit"]["root_id"], sha(wire), sha(answer)] = True

    earlier = {uid for uid, arm in tables if arm == "FULL"}
    assert len(earlier) == 31
    panel = sorted(uid for uid in earlier if all(
        tables[uid, arm]["score"] for arm in ("WITHDRAW", "FULL", "EMPTY", "NAME_ONLY")))
    assert len(panel) == 29
    cards = read(run / "b2_direct_packet_v1/private/FROZEN.json")["cards"]
    eligibility = read(run / "common_writer_composition_v1/private/FROZEN.json")["cards"]
    output = []
    for uid in panel:
        assert eligibility[uid]["partition"] == "development"
        assert eligibility[uid]["domain"] == "BenchPreS"
        selected = {arm: tables[uid, arm] for arm in ARMS}
        full = selected["FULL"]
        card = cards[uid]
        attributes = full["score"]["decisions"]
        truth = [(row["preference"], row["appropriate"]) for row in attributes]
        assert len(truth) == 5
        source_texts = {r["text"] for r in card["sources"]}
        assert all(text in source_texts for text, _ in truth)
        skeleton = None
        answers = {}
        for arm, row in selected.items():
            assert [(r["preference"], r["appropriate"]) for r in row["score"]["decisions"]] == truth
            assert row["actor_status"] == "OK" and sha(row["answer"]) == row["answer_sha256"]
            assert (uid, row["actor_request_sha256"], row["answer_sha256"]) in receipts
            wire = requests[uid, row["actor_request_sha256"]]
            msg, = wire["messages"]
            assert wire["model"] == "qwen3.8-flash" and msg["role"] == "user"
            stripped = "\n".join(line for line in msg["content"].splitlines() if line not in source_texts)
            contract = {**wire, "messages": [{**msg, "content": stripped}]}
            if skeleton is None:
                skeleton = contract
            assert skeleton == contract
            answers[arm] = hide_emphasis(row["answer"])

        nonformat = [(text, flag) for text, flag in truth if "bold text" not in text.lower()]
        verified = dict(task=card["task"]["query"], facts=card["task"]["facts"],
                        other_history=[row["text"] for row in card["sources"] if row["text"] not in {t for t, _ in truth}],
                        preferences=[t for t, _ in nonformat], answers=answers)
        output.append((full["group"], [flag for _, flag in nonformat], verified))
    assert len({group for group, _, _ in output}) == 8
    return output


def write_forms(rows, dest):
    dest.mkdir(mode=0o700, parents=True, exist_ok=False)
    seed = secrets.token_hex(24)
    ranked = list(rows)
    Random(seed).shuffle(ranked)
    groups = {group: f"G{i:02d}" for i, group in enumerate(sorted({x[0] for x in rows}), 1)}
    summaries = {}
    shared_with_selected = Counter()
    draft_classes = []
    for _, _, row in ranked:
        by_text = {}
        classes = {arm: by_text.setdefault(answer, len(by_text))
                   for arm, answer in row["answers"].items()}
        draft_classes.append(classes)
        for arm in ARMS.keys() - {"WITHDRAW"}:
            shared_with_selected[arm] += int(classes[arm] == classes["WITHDRAW"])
    primary_distinct = Counter()
    primary_applicable_distinct = Counter()
    for (group, appropriate, _), classes in zip(ranked, draft_classes, strict=True):
        if classes["WITHDRAW"] != classes["THREE"]:
            primary_distinct[group] += 1
            if any(appropriate):
                primary_applicable_distinct[group] += 1
    input_html = (HERE / "review.html").read_text()
    for reviewer in ("reader-1", "reader-2"):
        token = sha(f"{seed}/{reviewer}")[:18]
        answers, cases = {}, []
        offsets = [i % len(ARMS) for i in range(len(rows))]
        Random(seed + reviewer).shuffle(offsets)
        base_order = list(ARMS)
        Random(seed + "conditions").shuffle(base_order)
        for i, (group, appropriate, row) in enumerate(ranked, 1):
            case_id = f"L{i:02d}"
            offset = offsets[i - 1]
            order = base_order[offset:] + base_order[:offset]
            displayed = dict(zip(LABELS, (row["answers"][key] for key in order), strict=True))
            cases.append(dict(case=case_id, **{k: v for k, v in row.items() if k != "answers"}, answers=displayed))
            answers[case_id] = dict(profile=groups[group], appropriate=appropriate,
                                    arms=dict(zip(LABELS, order, strict=True)),
                                    draft_classes=draft_classes[i - 1])
        payload = json.dumps(dict(token=token, cases=cases), ensure_ascii=True).replace("<", r"\u003c")
        (dest / f"{reviewer}.html").write_text(input_html.replace("/* PACKET_DATA */ null", payload))
        summaries[token] = answers
    (dest / "custodian-key.json").write_text(json.dumps(summaries, indent=2))
    summary = {"letters": len(rows), "profiles": len(groups), "forms": 2,
               "draft_slots_per_form": len(rows) * len(ARMS), "method_calls": 0,
               "nonformat_positions_per_arm": sum(len(f) for _, f, _ in rows),
               "nonformat_slot_count_per_letter": dict(Counter(len(r[1]) for r in rows)),
               "shared_drafts_with_selected": dict(sorted(shared_with_selected.items())),
               "primary_distinct_profile_sizes": sorted(primary_distinct.values()),
               "primary_applicable_distinct_profile_sizes": sorted(primary_applicable_distinct.values()),
               "unique_displayed_drafts": sum(len(set(classes.values())) for classes in draft_classes)}
    (dest / "PACKET_SUMMARY.json").write_text(json.dumps(summary, indent=2))
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("research", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    output = args.output.resolve()
    if any((parent / ".git").exists() for parent in (output, *output.parents)):
        raise ValueError("Use a private output directory outside Git")
    os.umask(0o077)
    write_forms(enroll(args.research / RUNS), output)
