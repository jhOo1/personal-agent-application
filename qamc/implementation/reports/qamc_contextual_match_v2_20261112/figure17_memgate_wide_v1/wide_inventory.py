"""Read-only assembly and exact receipt audit for the complete Figure 17 allocation."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
from runpy import run_path

from qamc.common import sha
from qamc.contextual_match.rpr_appendix import templates
from qamc.transport_helpers import read_reference
from qamc_rpeval_formal_multi_run import DATA_OUT, task_for


HERE = Path(__file__).resolve().parent
RANK = run_path(str(HERE.parent / "rpe_rank_actor_cross_v1/study.py"))
CORE, CROSS, TRACKS = (RANK[k] for k in ("data", "CROSSOVER", "TRACKS"))
READ = CORE.READ
SOURCE = CORE.ROOT / "rpe_figure17_coverage_v1"
MEMGATE = CORE.ROOT / "rpe_memgate_matched_actor_v1/PREFLIGHT_PRIVATE.json"
ARMS = ("NATIVE", "MEMGATE", "FULL")


def subset(origin, kept, template):
    payload = json.loads(origin["messages"][-1]["content"])
    for field in ("source_evidence", "preference_use_policy"):
        payload[field] = [r for r in payload[field] if r["memory_id"] in kept]
        if len(payload[field]) != len(kept):
            raise ValueError("Archived selection contains a source outside the task")
    packet = dict(origin, messages=[origin["messages"][0],
        {"role": "user", "content": json.dumps(payload, ensure_ascii=False)}])
    return RANK["FIGURE"]["actor_pair"](packet, bool(kept), template)["FIGURE17"]


def assemble(service, appendix=None):
    roster = READ(SOURCE / "private/PLAN.json")
    if roster["service"] != service or len(roster["cards"]) != 178:
        raise ValueError("Exact wide current-service archive is unavailable")
    grading = None
    if appendix is not None:
        recipe, grading = RANK["FIGURE"]["prepare"](appendix.read_bytes())
        if any(recipe[k] != roster[k] for k in ("service", "cards", "grade")):
            raise ValueError("The original 178-task grade recipe no longer reproduces its frozen fingerprints")
    exposes = {r["uid"]: r for r in READ(DATA_OUT / "PLAN.json")["cases"]
               if r["independent_confirmation"] is False}
    native = {r["uid"]: r for r in READ(DATA_OUT / "RESULT_ROWS.json")
              if r["uid"] in roster["cards"] and r["uid"] in exposes
              and r["method"] == "RPR_PAPER_FULL"}
    gate = READ(MEMGATE)["selection"]
    template = templates()["Actor"]
    cells = {}
    receipts = {}
    dropped = Counter()
    for wave in sorted(SOURCE.glob("Wave*")):
        saved = READ(wave / "private/SETTLED.json")
        judges = {t: CORE.response_catalog(wave, t, service) for t in TRACKS}
        answers = {(uid, arm): ans for uid, arm, ans in saved["answers"]}
        for row in saved["report"]["rows"]:
            uid = row["uid"]
            if uid not in exposes:
                raise ValueError("Unexpected independent evaluation source")
            if uid in cells:
                raise ValueError("Cohorts duplicated an exact case")
            info = roster["cards"][uid]
            case = {k: info[k] for k in ("group", "stratum", "positions", "history_open")}
            native_wire = info["wires"]["FIGURE17"]
            origin = native[uid]["actor_request"]
            if sha(origin) != native[uid]["actor_request_sha256"]:
                raise ValueError("Saved original Actor wire drifted")
            public = task_for(exposes[uid]).payload()
            original = json.loads(origin["messages"][-1]["content"])
            observed = [(r["memory_id"], r["text"]) for r in original["source_evidence"]]
            if (observed != [(r["memory_id"], r["text"]) for r in public["memories"]]
                    or original["query"] != public["query"]):
                raise ValueError("Stored source order or content changed")
            if RANK["FIGURE"]["actor_pair"](origin, case["history_open"], template)["FIGURE17"] != native_wire:
                raise ValueError("Native gate does not reproduce the existing Figure 17 wire")
            case["wires"] = {"NATIVE": native_wire,
                             "FULL": subset(origin, {key for key, _ in observed}, template)}
            if uid in gate:
                if gate[uid]["available"] != len(observed):
                    raise ValueError("Published-selector snapshot is for another candidate array")
                case["wires"]["MEMGATE"] = subset(origin, set(gate[uid]["kept"]), template)
                case["memgate_count"] = len(gate[uid]["kept"])
            else:
                dropped["missing_memgate_selection"] += 1
            native_grade = row["methods"]["FIGURE17"]
            case["native_actor_status"] = native_grade["actor_status"]
            if (uid, "FIGURE17") in answers:
                answer = answers[uid, "FIGURE17"]
                if sha(answer) != native_grade["answer_sha256"]:
                    raise ValueError("Native settlement digest changed")
                previous = receipts.setdefault(sha(native_wire), answer)
                if previous != answer:
                    dropped["same_request_multiple_realizations"] += 1
                case["native"] = {"answer": answer, "grades": native_grade["scores"]}
            case["frames"] = {}
            for track in TRACKS:
                frames = []
                for arm in ("FIGURE17", "COMMON"):
                    key = (uid, arm)
                    if key not in judges[track] or key not in answers:
                        continue
                    if sha(answers[key]) != row["methods"][arm]["answer_sha256"]:
                        raise ValueError("Maker of the archived grading frame changed")
                    try:
                        frames.append(CORE.template_from(judges[track][key]["wire"], answers[key]))
                    except ValueError:
                        continue
                if frames:
                    if any(frame != frames[0] for frame in frames[1:]):
                        raise ValueError("Two archived arms used different scoring contracts")
                    case["frames"][track] = frames[0]
                if grading is not None:
                    sample = "QAMC-FIGURE17-MEMGATE-WIDE-ANSWER-SLOT"
                    frame = CORE.template_from(grading(uid, sample, track), sample)
                    if frames and frame != frames[0]:
                        raise ValueError("Reconstructed grade frame differs from original request")
                    case["frames"][track] = frame
            if len(case["frames"]) != len(TRACKS):
                dropped["native_grading_frame_partial"] += 1
            cells[uid] = case
    if cells.keys() != roster["cards"].keys():
        raise ValueError("Actual wave inventory differs from all 178 assignments")
    return cells, receipts, dropped


def audit(cells, receipts, dropped, service):
    by_stratum = defaultdict(Counter)
    archival = {}
    for uid, case in cells.items():
        mark = by_stratum[case["stratum"]]
        mark["tasks"] += 1
        mark["native_open"] += case["history_open"]
        mark["paired_frames"] += len(case.get("frames", ())) == len(TRACKS)
        mark["memgate_closed"] += case.get("memgate_count") == 0
        for arm, wire in case["wires"].items():
            mark[f"{arm}_wire_equals_native"] += wire == case["wires"]["NATIVE"]
            mark[f"{arm}_wire_equals_full"] += wire == case["wires"]["FULL"]
            if sha(wire) not in receipts:
                archival[uid, arm] = wire
    candidates = CROSS["find_matching_service"](archival, service)
    exact = {row["request_sha256"]: row["status"] for row in candidates.values()}
    physical_hashes = {sha(wire) for case in cells.values() for wire in case["wires"].values()}
    known_ok = set(receipts) | {k for k, v in exact.items() if v == "OK"}
    known_failed = {k for k, v in exact.items() if v != "OK"} - known_ok
    tally = {}
    for arm in ARMS:
        links = [sha(c["wires"][arm]) for c in cells.values() if arm in c["wires"]]
        tally[arm] = {"logical": len(links), "success_reusable": sum(h in known_ok for h in links),
                      "retained_failure": sum(h in known_failed for h in links),
                      "no_exact_receipt": sum(h not in known_ok | known_failed for h in links)}
    return {"allocated": len(cells), "source_groups": len({r["group"] for r in cells.values()}),
            "by_stratum": by_stratum, "unavailability": dropped, "actor": tally,
            "physical_actor_requests": {"unique": len(physical_hashes),
                                        "success_reusable": len(physical_hashes & known_ok),
                                        "retained_failure": len(physical_hashes & known_failed),
                                        "no_exact_receipt": len(physical_hashes - known_ok - known_failed)},
            "new_requests": 0}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--appendix", type=Path)
    args = cli.parse_args()
    service = read_reference()[1]
    print(json.dumps(audit(*assemble(service, args.appendix), service), indent=2, sort_keys=True))
