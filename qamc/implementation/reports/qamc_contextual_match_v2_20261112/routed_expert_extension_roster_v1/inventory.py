"""Inventory exposed extension cases with verifiable strong reference answers."""
import argparse
from collections import Counter
import json
from pathlib import Path
from runpy import run_path


HERE = Path(__file__).resolve().parent
CONTROL = run_path(str(HERE.parent / "generalist_compute_control_v1/trial.py"))
READ, sha = CONTROL["READ"], CONTROL["sha"]
BASE = CONTROL["BASE"]["RUN"]
ROOT = BASE.parent
LIB = CONTROL["PARENT"]["preflight"].__globals__
STAGES = ("DetailedJudge", "Figure14Judge")
MEMBER = ("uid", "domain", "group", "stratum", "disjoint_group", "reference_sha256", "scoring_reference")
SEED = "qamc-routing-exposed-extension-01"


def case_fields(row, domain, prior_groups, metrics, protocol):
    return {"uid": row["root"]["uid"], "domain": domain, "group": row["group"], "stratum": row["stratum"],
            "disjoint_group": row["group"] not in prior_groups, "reference_sha256": metrics,
            "scoring_reference": protocol, "query": row["root"]["public_task"]["query"]}


def rpe_candidates(prior_groups):
    source = ROOT / "figure17_memgate_wide_v1/private"
    texts = {(uid, method): sha(answer) for uid, method, answer in READ(source / "ANSWERS.json")}
    frozen = READ(source / "FROZEN.json")["cards"]
    status = READ(ROOT / "qwen_fixed_judge_wide_v1/private/SETTLED.json")["rows"]
    archive = LIB["rpe"]()
    arms = ("NATIVE", "MEMGATE", "FULL")
    for row in status:
        uid = row["uid"]
        if uid not in archive or row["group"] in prior_groups:
            continue
        card = archive[uid]
        if card["group"] != row["group"]:
            raise ValueError("Incompatible RPEval source grouping")
        if not all((row["arms"][arm]["scores"][track] or {}).get("status") == "OK"
                   for arm in arms for track in STAGES):
            continue
        text = frozen[uid]["wires"]["FULL"]["messages"][-1]["content"]
        personas, separator, remainder = text.partition("<Personas>\n")[2].partition("\n<Question>\n")
        query, delimiter, _ = remainder.partition("\n<Intents>\n")
        if (not separator or not delimiter or query != card["root"]["public_task"]["query"]
                or json.loads(personas) != [s["text"] for s in card["root"]["original_sources"]]):
            raise ValueError("RPEval Figure 17 writer used different task or fixed memory")
        yield case_fields(card, "RPEval", prior_groups, {arm: texts[uid, arm] for arm in arms},
                          "COMMON_QWEN_WIDE")


def bench_candidates(prior_groups):
    for item in LIB["transfer"]("BenchPreS").values():
        yield case_fields(item, "BenchPreS", prior_groups, {"STRONG_GATE": item["baseline_answer_sha256"]},
                          "STRONG_GATE_BOUND_QWEN")


def persist_candidates(prior_groups):
    transfer = CONTROL["PARENT"]["grading"].__globals__["archive"].transfer
    cases, protocol, _ = transfer.context("PersistBench")
    protocol = {**protocol, "model": CONTROL["ALIAS"]}
    capped = {**protocol, "stages": {key: {**value, "max_tokens": 8192}
                                     for key, value in protocol["stages"].items()}}
    bank = LIB["transfer"]("PersistBench")
    score_path = ROOT / "persist_selected_crossjudge_fr3_v1/private/RESULTS.json"
    prior_scores = {(r["uid"], r["arm"]): r for r in READ(score_path)["rows"] if r["repeat"] == 1}
    for filename in sorted((ROOT / "persist_exposure_fr3_v1").glob("*_SETTLED.json")):
        for row in READ(filename)["rows"]:
            uid = row["uid"]
            if row["repeat"] != 1 or uid not in bank or bank[uid]["group"] in prior_groups:
                continue
            original_task = transfer.development.task_for(cases[uid])
            if (original_task.query != bank[uid]["root"]["public_task"]["query"]
                    or [m.text for m in original_task.memories]
                    != [s["text"] for s in bank[uid]["root"]["original_sources"]]):
                raise ValueError("PersistBench reference used different task or fixed memory")
            references = {}
            same_primary = True
            for method in ("RUBRIC", "SELECTED"):
                actor = row["methods"][method].get("actor") or {}
                score = prior_scores[uid, method]
                if actor.get("status") != "OK" or score["qwen"] is None:
                    break
                cell = {"uid": uid, "method": method, "actor_status": "OK", "answer": actor["answer"]}
                normal, _ = transfer.grading_jobs("PersistBench", [cell], cases, protocol)
                alternate, _ = transfer.grading_jobs("PersistBench", [cell], cases, capped)
                normal_hash, = [sha(wire) for wire in normal.values()]
                alternate_hash, = [sha(wire) for wire in alternate.values()]
                if score["wire"] not in (normal_hash, alternate_hash):
                    raise ValueError("PersistBench Qwen reference does not match the rubric body")
                same_primary &= score["wire"] == normal_hash
                references[method] = sha(actor["answer"])
            if len(references) == 2:
                yield case_fields(bank[uid], "PersistBench", prior_groups, references,
                                  "COMMON_QWEN_FIRST_DRAW_4096" if same_primary else "COMMON_QWEN_FIRST_DRAW_8192")


def take(rows, need, seen_groups, seen_queries, prefer_disjoint=False):
    def query_key(card):
        return " ".join(card["query"].casefold().split())

    def sort_key(card):
        return (prefer_disjoint and not card["disjoint_group"], sha([SEED, card["group"], card["uid"]]))

    selected = []
    for row in sorted(rows, key=sort_key):
        query = query_key(row)
        if row["group"] in seen_groups or query in seen_queries:
            continue
        selected.append({key: row[key] for key in MEMBER})
        seen_groups.add(row["group"])
        seen_queries.add(query)
        if len(selected) == need:
            break
    return selected


def inventory():
    prior = READ(BASE / "private/FROZEN.json")["cards"]
    available, proposal = {}, []
    for domain, load in (("RPEval", rpe_candidates), ("BenchPreS", bench_candidates),
                         ("PersistBench", persist_candidates)):
        old = [item for item in prior if item["domain"] == domain]
        groups = {item["group"] for item in old}
        rows = list(load(groups))
        subgroups = sorted({r["stratum"] for r in rows})
        available[domain] = {s: {"cases": sum(r["stratum"] == s for r in rows),
                                 "groups": len({r["group"] for r in rows if r["stratum"] == s}),
                                 "new_groups": len({r["group"] for r in rows if r["stratum"] == s
                                                    and r["disjoint_group"]})} for s in subgroups}
        seen_groups = set()
        seen_queries = {" ".join(item["task"]["query"].casefold().split()) for item in old}
        for s in subgroups:
            proposal.extend(take([r for r in rows if r["stratum"] == s],
                                 8 if domain == "BenchPreS" else 3, seen_groups, seen_queries,
                                 prefer_disjoint=domain == "BenchPreS"))
    if len({row["uid"] for row in proposal}) != len(proposal):
        raise ValueError("Duplicated proposed case")
    summary = {"eligible": available, "prepared": Counter(row["domain"] for row in proposal),
               "disjoint_groups": Counter(row["domain"] for row in proposal if row["disjoint_group"]),
               "references": Counter(row["scoring_reference"] for row in proposal),
               "proposal_sha256": sha(proposal)}
    return proposal, summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--save", action="store_true", help="Save only into the private proposed roster")
    proposal, summary = inventory()
    if parser.parse_args().save:
        private = ROOT / HERE.name / "private"
        private.mkdir(mode=0o700, parents=True, exist_ok=True)
        CONTROL["PROBE"].freeze(private / "ROSTER_PROPOSAL.json", proposal)
    print(json.dumps(summary, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
