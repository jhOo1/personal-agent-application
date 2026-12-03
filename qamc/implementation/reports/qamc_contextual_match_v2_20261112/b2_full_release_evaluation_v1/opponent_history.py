"""Build an offline stage index from service-bound physical comparator receipts."""
from collections import Counter, defaultdict
import json
from pathlib import Path
import subprocess

from full_opponents import HERE, ROOT, formal_ids, generate_opponent, opponent_name
from full_grading import archive_stage, grading_jobs
from release_inputs import iter_release_cards
from qamc.common import sha
from qamc.transport_helpers import atomic_json, read_reference

RUNS = ROOT / "runs"
OUT = RUNS / HERE.parent.name / HERE.name / "private/opponent_cache.json"
RP_FIRST = {"rpe_rank_actor_cross_v1": "Q", "scoped_constructive_planning_v1": ""}
RP_GRADERS = ("admission_rp_reference_v1", "rpe_external_coverage_v1")
RP = "RPR_PAPER_FULL"


def read(path):
    return json.loads(path.read_bytes())


def records(service):
    # Exclude this very evaluation's records. It owns fresh draws separately.
    args = ["rg", "--files-with-matches", "--no-ignore", "--hidden", "-g", "record.json",
            "-g", "!" + HERE.name + "/**", service, str(RUNS)]
    paths = subprocess.run(args, capture_output=True, check=True, text=True).stdout.splitlines()
    by_wire = defaultdict(list)
    for name in paths:
        path = Path(name)
        if HERE.name in path.parts:
            continue
        record = read(path)
        if record.get("reference_config_sha256") == service and "unit" in record:
            by_wire[record["request_sha256"]].append((path, record["unit"]))
    return by_wire


def main():
    service = read_reference()[1]
    by_wire = records(service)
    cards = list(iter_release_cards())
    cached = {}
    counts = Counter()
    formal = formal_ids()
    old_path = HERE.parent / "rpeval_formal_multi_coverage_v1/RESULT_ROWS.json"
    answers = {r["uid"]: r["answer"] for r in read(old_path) if r["method"] == RP and r.get("answer")}

    def select(card, stage, wire, candidates, draw=1):
        if len(candidates) != 1:
            if candidates:
                counts["ambiguous_first_draw"] += 1
            return None
        path, unit = candidates[0]
        if read(path.with_name("request.json")) != wire:
            raise ValueError("Comparator receipt wire mismatch")
        status = read(path)["status"]
        reply = read(path.with_name("response.json"))["answer"] if status == "OK" else None
        cached.setdefault(card["uid"], {}).setdefault(str(draw), {})[stage] = str(path.relative_to(ROOT))
        counts[card["domain"] + "/" + stage] += 1
        return {"status": status, "answer": reply, "request_sha256": sha(wire)}

    for card in cards:
        method = opponent_name(card)
        uid = formal.get((card["source_file"], card["row_index"])) if method == RP else None
        old_uid = uid or card.get("development_uid") or card["uid"]
        ranks = {"rankings": [{"memory_id": m["memory_id"], "order": "ABC"} for m in card["sources"]]}
        complete_parents = True

        def lookup(stage, wire):
            nonlocal complete_parents
            candidates = []
            for path, unit in by_wire.get(sha(wire), []):
                study = path.relative_to(RUNS).parts[1]
                if method != RP and stage == "Writer":
                    counts[card["domain"] + "/exact_writer_hits_all_methods"] += 1
                if unit.get("root_id") != old_uid:
                    continue
                if method == RP and stage in ("RPR_MLE", "RPR_IPE"):
                    # Both registered studies explicitly ran the Qwen RP ranker first draw.
                    if (study in RP_FIRST and unit["method"] == stage and unit["replicate"] == 0
                            and unit["stage"] == RP_FIRST[study] + stage):
                        candidates.append((path, unit))
                elif (unit.get("method") == method and unit.get("stage") in ("Actor", "Writer")
                      and unit.get("replicate") == 0 and complete_parents):
                    candidates.append((path, unit))
            result = select(card, stage, wire, candidates)
            if result is not None:
                return result
            if stage.startswith("RPR_"):
                # Collect the other independent ranker even if its sibling is absent.
                # A placeholder never qualifies a dependent Actor for reuse.
                complete_parents = False
                return {"status": "OK", "answer": json.dumps(ranks), "request_sha256": sha(wire)}
            return {"status": "NO_ARCHIVE", "answer": None, "request_sha256": sha(wire)}

        generate_opponent(card, lookup)
        if uid not in answers:
            continue
        for field, wire in grading_jobs(card, answers[uid]).items():
            stage, slot = archive_stage(card, field)
            hits = [(p, u) for p, u in by_wire.get(sha(wire), [])
                    if u.get("root_id") == uid and u.get("method") == RP and u.get("replicate") == 0]
            # Prefer the original registered comparator adjudication where available.
            for study in RP_GRADERS:
                matches = [(p, u) for p, u in hits if study in p.parts]
                if matches:
                    select(card, "grade/" + stage + "/" + slot, wire, matches)
                    break
    if OUT.exists() and read(OUT) != cached:
        raise ValueError("Prior opponent cache differs")
    if not OUT.exists():
        atomic_json(OUT, cached)
    print(json.dumps({"registered": counts, "roots": len(cached),
                      "archived_service_records": sum(map(len, by_wire.values()))}, sort_keys=True))


if __name__ == "__main__":
    main()
