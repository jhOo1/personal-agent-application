"""Build private, masked packets from 44 exposed RPEval source groups."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
RUNS = ROOT / "runs" / HERE.parent.name
SOURCE = RUNS / "figure17_memgate_wide_v1" / "private"
OUT = RUNS / HERE.name / "private"
FORMAL = HERE.parent / "rpeval_formal_multi_coverage_v1"
ARMS = ("NATIVE", "FULL", "MEMGATE")
SEED = "figure17-behavior-confirmation-v1"


def read(path):
    return json.loads(path.read_bytes())


def fingerprint(*parts):
    return sha256(json.dumps(parts, ensure_ascii=False, sort_keys=True).encode()).hexdigest()


def write_once(directory, name, data):
    path = directory / name
    contents = json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    if path.exists():
        if path.read_text() != contents:
            raise ValueError(f"Existing masked artifact changed: {name}")
    else:
        with path.open("x") as out:
            out.write(contents)


def choose(cards):
    by_group = {}
    for uid in cards:
        by_group.setdefault(cards[uid]["group"], []).append(uid)
    if len(cards) != 178 or len(by_group) != 44:
        raise ValueError("Unexpected allocation")
    return [min(by_group[group], key=lambda uid: fingerprint(SEED, "sample", uid))
            for group in sorted(by_group, key=lambda g: fingerprint(SEED, "group", g))]


def make_packets():
    frozen = read(SOURCE / "FROZEN.json")
    cards = frozen["cards"]
    # Do not open SETTLED.json or any score or evaluation-label file.
    answers = {(u, a): text for u, a, text in read(SOURCE / "ANSWERS.json")}
    scope = {r["uid"] for r in read(FORMAL / "PLAN.json")["cases"]
             if r["independent_confirmation"] is False}
    if not cards.keys() <= scope:
        raise ValueError("Panel contains a case outside verified exposed sources")
    inputs = read(FORMAL / "PUBLIC_TASKS.json")
    stage_one, stage_two, key = [], [], []
    for uid in choose(cards):
        anonymized_case = fingerprint(SEED, "case", uid)[:16]
        item = inputs[uid]
        case = {"case": anonymized_case, "query": item["query"], "current_context": item["current_context"],
                "facts": item["fixed_facts"],
                "history": [{"id": m["memory_id"], "text": m["text"]} for m in item["memories"]]}
        stage_one.append(case)
        text_by_arm = {arm: answers.get((uid, arm)) for arm in ARMS}
        texts = sorted({text for text in text_by_arm.values() if text},
                       key=lambda text: fingerprint(SEED, "order", anonymized_case, text))
        slots = {text: str(i) for i, text in enumerate(texts, 1)}
        stage_two.append({**case, "responses": {slots[text]: text for text in texts}})
        key.append({"case": anonymized_case, "uid": uid, "group": cards[uid]["group"],
                    "stratum": cards[uid]["stratum"],
                    "method_by_slot": {arm: slots.get(text) for arm, text in text_by_arm.items()}})
    if len({r["case"] for r in key}) != len(key):
        raise ValueError("Masked identifiers must be unique")
    return stage_one, stage_two, key


def main():
    stage_one, stage_two, key = make_packets()
    for subdir, filename, payload in (
        ("review_phase_one", "PACKETS.json", stage_one), ("review_phase_two", "PACKETS.json", stage_two),
        ("private_key", "MAPPING.json", key),
    ):
        directory = OUT / subdir
        directory.mkdir(parents=True, exist_ok=True, mode=0o700)
        write_once(directory, filename, payload)
    print(json.dumps({
        "tasks": len(key), "source_groups": len({r["group"] for r in key}),
        "strata_for_analysis_only": Counter(r["stratum"] for r in key),
        "logical_answers": len(key) * len(ARMS),
        "missing": {a: sum(r["method_by_slot"][a] is None for r in key) for a in ARMS},
        "unique_per_task_answers": sum(len(r["responses"]) for r in stage_two),
        "identical_complete_pairs": {a: sum(r["method_by_slot"]["NATIVE"] is not None
                                            and r["method_by_slot"]["NATIVE"] == r["method_by_slot"][a]
                                            for r in key) for a in ("FULL", "MEMGATE")},
        "stage_one_digest": fingerprint(stage_one), "stage_two_digest": fingerprint(stage_two),
        "key_digest": fingerprint(key), "new_model_calls": 0,
    }, sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
