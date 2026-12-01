"""Recover exact exposed endpoints, policy bytes, and grading frames."""
import json
from pathlib import Path
from runpy import run_path

from qamc.common import sha
from qamc.contextual_match.rpr_appendix import templates
from qamc_rpeval_formal_multi_run import DATA_OUT, task_for


HERE = Path(__file__).resolve().parent
RANK = run_path(str(HERE.parent / "rpe_rank_actor_cross_v1/study.py"))
CORE = RANK["data"]
CROSS = RANK["CROSSOVER"]
TRACKS = RANK["TRACKS"]
ROOT = HERE.parents[2]
RUNS = CORE.ROOT
SCORE = CROSS["score"]
PANEL = {"A": 6, "B": 6, "C": 2}
WITNESSES = ("12a39042622bc3e41711", "implicit/067", "explicit/079", "explicit/125")


def lookup(root, stage, service):
    receipts = CORE.response_catalog(root, stage, service)
    cached = root / "private" / f"{stage}_CACHE.json"
    if cached.is_file():
        for uid, mode, row in CORE.READ(cached):
            if row["status"] != "OK" or (uid, mode) in receipts:
                continue
            source = Path(row["archive"])
            if source.is_absolute() or ".." in source.parts or any(
                    any(part in p.lower() for part in ("seal", "holdout", "confirm")) for p in source.parts):
                continue
            folder = ROOT / source.parent / "visible" / row["archive_unit"]
            record = CORE.READ(folder / "record.json")
            wire = CORE.READ(folder / "request.json")
            if record["reference_config_sha256"] != service or record["status"] != "OK":
                continue
            if record["request_sha256"] != row["request_sha256"] or sha(wire) != row["request_sha256"]:
                raise ValueError("Historical cache wiring changed")
            answer = CORE.READ(folder / "response.json")["answer"]
            if answer != row["answer"]:
                raise ValueError("Historical response changed")
            receipts[uid, mode] = {"wire": wire, "answer": answer}
    return receipts


def strict_grade(receipt, positions, track):
    grade = SCORE({"status": "OK", "answer": receipt["answer"]}, positions, track)
    if grade["status"] != "OK":
        return None
    if track == "DetailedJudge":
        match = grade.get("match")
        if not match or match["positions"] != positions:
            return None
    elif grade["positions"] != positions or type(grade["matched"]) is not int:
        return None
    return grade


def bind(case, actor_wire, native, judges, positions):
    if native["wire"] != actor_wire:
        raise ValueError("Baseline Actor receipt was sampled under another contract")
    frames = {}
    scores = {}
    for track, judge in judges.items():
        try:
            frames[track] = CORE.template_from(judge["wire"], native["answer"])
        except ValueError:
            return None
        score = strict_grade(judge, positions, track)
        if score is None:
            return None
        scores[track] = score
    return {**case, "writer": actor_wire, "native": {"wire": sha(actor_wire), "answer": native["answer"],
                                                   "scores": scores},
            "frames": frames}


def from_crossover():
    run = RUNS / "rpe_generation_contract_crossover_v1"
    plan = CORE.READ(run / "private/FROZEN.json")
    service = plan["service_reference_sha256"]
    rows = CORE.READ(run / "private/SETTLED.json")["rows"]
    actor = lookup(run, "ContractActor", service)
    graders = {t: lookup(run, t, service) for t in TRACKS}
    for row in rows:
        if row["route"] != "empty":
            continue
        uid, key = row["uid"], (row["uid"], "figure17_empty")
        if key not in actor or any(key not in graders[t] for t in TRACKS):
            continue
        known = row["contracts"]["figure17"]["empty"]
        result = bind({**{k: row[k] for k in ("group", "positions", "stratum")},
                       "bank": "crossover", "reference_service": service},
                      actor[key]["wire"], actor[key], {t: graders[t][key] for t in TRACKS}, row["positions"])
        if result is not None:
            if known["answer_sha256"] != sha(result["native"]["answer"]) or known["request_sha256"] != result["native"]["wire"]:
                raise ValueError("Crossover settlement identity changed")
            full = (uid, "figure17_full")
            if full in actor and all(full in graders[t] for t in TRACKS):
                other = bind({}, actor[full]["wire"], actor[full], {t: graders[t][full] for t in TRACKS},
                             row["positions"])
                if other is not None and other["frames"] == result["frames"]:
                    result["full"] = other["native"]
            yield uid, result


def from_coverage(service):
    run = RUNS / "rpe_figure17_coverage_v1"
    plan = CORE.READ(run / "private/PLAN.json")
    if plan["service"] != service:
        raise ValueError("Coverage service changed")
    for wave in sorted(run.glob("Wave*")):
        batch = CORE.READ(wave / "private/SETTLED.json")
        answers = {uid: ans for uid, arm, ans in batch["answers"] if arm == "FIGURE17"}
        graders = {t: CORE.response_catalog(wave, t, service) for t in TRACKS}
        for uid, ans in answers.items():
            row = plan["cards"][uid]
            key = (uid, "FIGURE17")
            if row["history_open"] or any(key not in graders[t] for t in TRACKS):
                continue
            case = {**{k: row[k] for k in ("group", "positions", "stratum")},
                    "bank": "coverage", "reference_service": service}
            wire = row["wires"]["FIGURE17"]
            result = bind(case, wire, {"wire": wire, "answer": ans},
                          {t: graders[t][key] for t in TRACKS}, row["positions"])
            if result is not None:
                yield uid, result


def select(pool):
    picked = {}
    for suffix in WITNESSES:
        choices = [k for k in pool if k.endswith("/" + suffix)]
        if len(choices) != 1 or pool[choices[0]]["stratum"] != "B":
            raise ValueError(f"Known closed B witness missing: {suffix}")
        picked[choices[0]] = pool[choices[0]]
    used = {r["group"] for r in picked.values()}
    if len(used) != len(picked):
        raise ValueError("Known B witnesses do not have distinct root groups")
    order = sorted(pool, key=lambda uid: sha(["active-read-pilot", pool[uid]["group"], uid]))
    for stratum in ("C", "B", "A"):
        count = sum(r["stratum"] == stratum for r in picked.values())
        for uid in order:
            if count >= PANEL[stratum]:
                break
            row = pool[uid]
            if row["stratum"] == stratum and row["group"] not in used:
                picked[uid] = row
                used.add(row["group"])
                count += 1
        if count != PANEL[stratum]:
            raise ValueError(f"Insufficient physically closed {stratum} source roots")
    return picked


def prepare(service):
    base = dict(from_crossover())
    coverage = dict(from_coverage(service))
    if base.keys() & coverage.keys():
        raise ValueError("Archived panels overlap by exact case")
    cases = {r["uid"]: r for r in CORE.READ(DATA_OUT / "PLAN.json")["cases"]
             if r["independent_confirmation"] is False}
    picked = select({**base, **coverage})
    full = {r["uid"]: r for r in CORE.READ(DATA_OUT / "RESULT_ROWS.json")
            if r["uid"] in picked and r["method"] == "RPR_PAPER_FULL"}
    memgate = CORE.READ(RUNS / "rpe_memgate_matched_actor_v1/PREFLIGHT_PRIVATE.json")["selection"]
    template = templates()["Actor"]
    for uid, row in picked.items():
        allowed = task_for(cases[uid]).payload()
        original = full[uid]
        actor = original["actor_request"]
        if sha(actor) != original["actor_request_sha256"]:
            raise ValueError("Saved full Actor request identity changed")
        rebuilt = RANK["FIGURE"]["actor_pair"](actor, False, template)["FIGURE17"]
        if rebuilt != row["writer"]:
            raise ValueError("Closed baseline is not the matching Figure 17 request")
        fields = json.loads(actor["messages"][-1]["content"])
        raw = [{k: m[k] for k in ("memory_id", "text")} for m in fields["source_evidence"]]
        canonical = [{k: m[k] for k in ("memory_id", "text")} for m in allowed["memories"]]
        if raw != canonical or fields["query"] != allowed["query"] or len(raw) != row["positions"]:
            raise ValueError("Original source array does not match the visible task")
        policy = [v["policy"] for v in fields["preference_use_policy"]]
        if uid not in memgate or set(memgate[uid]["kept"]) - {m["memory_id"] for m in raw}:
            raise ValueError("Required external-selector snapshot missing")
        row.update(task={k: allowed[k] for k in ("query", "current_context", "fixed_facts")},
                   memory=raw, policy=policy, full_wire=actor, memgate=memgate[uid]["kept"])
        if "full" in row:
            exact_full = RANK["FIGURE"]["actor_pair"](actor, True, template)["FIGURE17"]
            if sha(exact_full) != row["full"]["wire"]:
                raise ValueError("Full fixed control is not exactly archived")
        if row["reference_service"] != service:
            row["historical_native"] = row.pop("native")
            if "full" in row:
                row["historical_full"] = row.pop("full")
    return picked, template
