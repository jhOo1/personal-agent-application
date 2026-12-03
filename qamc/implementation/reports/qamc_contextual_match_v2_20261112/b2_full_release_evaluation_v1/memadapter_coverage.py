"""Bind the prior MemAdapter trial to exact RPEval release rows. No model client is invoked."""
from collections import Counter, defaultdict
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
LEGACY = HERE.parent / "b2_rpe_released_memadapter_v1"
if __name__ == "__main__" and not os.getenv("QAMC_RELEASE_MEMADAPTER_REPLAY"):
    launcher = LEGACY / "trial.sh"
    marker = 'script="$1/released_comparison.py"'
    body = launcher.read_text()
    if body.count(marker) != 1:
        raise RuntimeError("Archive launcher changed")
    os.environ["QAMC_RELEASE_MEMADAPTER_REPLAY"] = "1"
    os.environ["QAMC_RELEASE_MEMADAPTER_SCRIPT"] = str(Path(__file__).resolve())
    os.execvp("bash", ["bash", "-c", body.replace(marker, 'script="$QAMC_RELEASE_MEMADAPTER_SCRIPT"'),
                       str(launcher), *sys.argv[1:]])

from closure_comparators import offline
sys.addaudithook(offline)
import released_comparison as rel
from inference_cost import RecordedStages
from receipts import receipt
from full_grading import grading_jobs, score_grades
from release_inputs import iter_release_cards

read, sha, require = rel.READ, rel.sha, rel.require
PRIVATE = rel.ROOT / HERE.name / "private"


def summarize():
    pin = read(rel.PIN)
    settled = read(rel.SETTLED)
    gen, grade = read(HERE / "REGISTRATION.json"), read(HERE / "EVALUATION_PIN.json")
    require(sha(pin) == settled["freeze"] == read(rel.REG)["freeze"], "Archive registration changed")
    require(pin["service"] == gen["service"] and grade["candidate"] == sha(gen), "Service or release registration mismatch")
    adapter = rel.MemAdapterBridge(rel.LIB)
    require(pin["author_commit"] == rel.AUTHOR_COMMIT and
            {k: sha(v) for k, v in adapter.blobs.items()} == pin["blobs"], "Author implementation mismatch")
    stages = RecordedStages(rel.RUN, settled)
    old = {r["uid"]: r for r in settled["rows"]}
    cards = list(iter_release_cards("rpeval"))
    mapped = [c["development_uid"] for c in cards if c["development_uid"]]
    require(len(cards) == 600 and len(set(mapped)) == len(mapped) and set(mapped) == old.keys() == pin["cards"].keys(),
            "Cannot establish one-to-one archive coordinates")
    summary = defaultdict(Counter)
    physical = set()
    stage_count = Counter()
    index = {}
    for card in cards:
        uid, donor = card["uid"], card["development_uid"]
        n = len(card["sources"])
        candidate, external = {}, {}
        if donor:
            require(pin["cards"][donor]["public"] == sha([card["task"], card["sources"]]), "Changed actor-visible input")
            task = rel.PublicTask("", card["query"], tuple(rel.Memory(s["memory_id"], s["text"]) for s in card["sources"]))
            refs = {}
            def replay(stage, wire):
                path = stages.get(stage, donor, rel.ARM, sha(wire))
                value = receipt(str(path), wire, pin["service"])
                refs[stage] = str(path.relative_to(rel.REPO))
                physical.add(path)
                stage_count[stage] += 1
                return value
            prior, answer, status = None, None, None
            for i, stage in enumerate(rel.NAMES[:3], 1):
                tag = f"Stage{i}"
                wire = rel.build_wire(adapter, task, tag, prior)
                reply = replay(stage, wire)
                status = reply["status"]
                if status != "OK":
                    break
                if i < 3:
                    try:
                        prior = adapter.parse(task, tag, reply["answer"])
                    except (ValueError, TypeError, KeyError, AttributeError):
                        status = f"INVALID_STAGE{i}_CONTRACT"
                        break
                else:
                    answer = reply["answer"].strip() or None
                    if not answer:
                        status = "EMPTY_AUTHOR_DELIVERY"
            row = old[donor]
            require((status, answer) == (row["actor_status"], row["answer"]), "Different author delivery")
            if answer is not None:
                replies = {stage: replay(stage, w) for stage, w in grading_jobs(card, answer).items()}
                external = score_grades(card, replies, answer)
                for stage, reply in replies.items():
                    require(rel.ext.RPE_HELP["CROSS"]["score"](reply, n, stage) == row["scores"][stage],
                            "Archive score does not reproduce")
            method = gen["method"]
            key = sha([method, uid, 1]) + ".json"
            score, delivery = (read(PRIVATE / name / key) for name in ("scores", "deliveries"))
            require((score["uid"], score["draw"], score["method"], score["registration"], score["pin"],
                     score["delivery_sha256"]) == (uid, 1, method, sha(gen), sha(grade), sha(delivery)),
                    "Candidate is not the frozen release assignment")
            require(all(v["origin"] == "historical" for obj in (score, delivery) for v in obj["stages"].values()),
                    "Unexpected new observation in the historical slice")
            candidate = score["scores"] or {}
            index[uid] = {"source_coordinate": [card["source_file"], card["row_index"]],
                          "development_uid": donor, "stages": refs, "delivery_status": status}
        for track in (rel.TRACKS if card["track"].endswith("/multi") else rel.TRACKS[:1]):
            a = candidate.get(track, {}).get("matched")
            b = external.get(track, {}).get("matched")
            for group in ("all", card["track"]):
                out = summary[group, track]
                out["assigned_rows"] += 1
                out["assigned_positions"] += n
                out["archived_assignments"] += int(bool(donor))
                if a is not None and b is not None:
                    out["paired_rows"] += 1
                    out["paired_positions"] += n
                    out["candidate_match"] += a
                    out["memadapter_match"] += b
                out["full_difference_lower"] += (a if a is not None else 0) - (b if b is not None else n)
                out["full_difference_upper"] += (a if a is not None else n) - (b if b is not None else 0)
    return index, {"release_rows": len(cards), "archived_assignments": len(index),
                   "author_commit": pin["author_commit"], "archive_pin": sha(pin), "release_pin": sha(gen),
                   "private_index_sha256": sha(index), "verified_logical_stages": dict(stage_count),
                   "distinct_archived_receipts": len(physical), "new_model_calls": 0,
                   "coverage": {"/".join(k): dict(v) for k, v in sorted(summary.items())}}


if __name__ == "__main__":
    if sys.argv[1:] not in ([], ["--write"]):
        sys.exit("Usage: memadapter_coverage.py [--write]")
    os.umask(0o077)
    index, result = summarize()
    private_path = PRIVATE / "supplemental_memadapter_receipts.json"
    public_path = HERE / "MEMADAPTER_COVERAGE.json"
    for path, value in ((private_path, index), (public_path, result)):
        if sys.argv[1:] == ["--write"] and not path.exists():
            with path.open("x") as stream:
                json.dump(value, stream, sort_keys=True, ensure_ascii=False, indent=2)
                stream.write("\n")
        require(read(path) == value, "Saved coverage differs")
    print(json.dumps(result["coverage"]["all/DetailedJudge"]))
