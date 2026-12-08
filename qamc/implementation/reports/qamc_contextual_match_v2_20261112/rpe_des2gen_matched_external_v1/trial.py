"""Grade an archived external adaptation on the registered source-balanced roster."""

from collections import Counter, defaultdict
import json
from pathlib import Path
from runpy import run_path
import sys

from qamc.common import sha
from qamc.transport_helpers import read_reference
import qamc_rpeval_formal_multi_run as formal


HERE = Path(__file__).resolve().parent
BASE = HERE.parent
RESEARCH = Path(sys.argv[1]).resolve()
ROOT = RESEARCH / "runs" / BASE.name
RUN = ROOT / HERE.name
PRIVATE = RUN / "private"
ORIGINAL = ROOT / "integrated_fresh_rpeval_v1/private"
ARM = "DES2GEN_FULL"


def read(path):
    return json.loads(path.read_bytes())


def prepare():
    original = run_path(str(BASE / "integrated_fresh_rpeval_v1/trial.py"))
    cards, service = original["enrollment"]()
    tracks = original["TRACKS"]
    old = read(ORIGINAL / "RESULT.json")["rows"]
    binding = read(ORIGINAL / "FROZEN.json")
    assert binding["cases"] == [[uid, sha(card)] for uid, card in cards.items()]
    assert binding["service"] == service == read_reference()[1]
    plan = read(formal.DATA_OUT / "PLAN.json")
    registered = {c["uid"]: c for c in plan["cases"] if c["uid"] in cards}
    assert set(registered) == set(cards)
    assert all(c["independent_confirmation"] is False for c in registered.values())
    rows = {row["uid"]: row for row in read(formal.DATA_OUT / "RESULT_ROWS.json")
            if row["uid"] in cards and row["method"] == ARM}
    assert set(rows) == set(cards)
    wires = {}
    for (uid, card), baseline in zip(cards.items(), old, strict=True):
        assert (baseline["positions"], baseline["stratum"]) == (card["positions"], card["stratum"])
        assert all(isinstance(score, int) for values in baseline["scores"].values() for score in values)
        task = formal.task_for(registered[uid])
        assert task.query == card["task"]["query"]
        assert task.current_context == card["task"]["current_context"]
        assert list(task.fixed_facts) == card["task"]["facts"]
        assert [{"memory_id": memory.memory_id, "text": memory.text} for memory in task.memories] == card["sources"]
        row = rows[uid]
        if row["actor_status"] != "OK":
            continue
        assert row["answer"].strip()
        assert row["actor_request"]["model"] == "qwen3.8-flash"
        assert row["actor_request"]["max_tokens"] == 4096
        for track in tracks:
            wire = original["CORE"].judge_wire_for(card["score_frames"][track], row["answer"])
            wires[track, uid] = dict(wire, model="qwen3.8-flash")
    formal.replay_inherited([row for row in rows.values() if row["actor_status"] == "OK"],
                            list(registered.values()))
    pin = dict(service=service, limits=dict.fromkeys(tracks, len(cards)),
               cases=sha(binding["cases"]), old=sha(old),
               generation={u: [r["actor_status"], r.get("actor_request_sha256")] for u, r in rows.items()},
               exact_grades=[[track, uid, sha(wire)] for (track, uid), wire in wires.items()],
               code={name: sha((HERE / name).read_bytes()) for name in ("trial.py", "PROTOCOL.md", "run.sh")})
    return original, cards, old, wires, pin


def measure(original, cards, old, wires, pin, dispatch_factory):
    dispatch = dispatch_factory(pin)
    outcomes = [dict(stratum=r["stratum"], positions=r["positions"], scores={})
                for r in old]
    for track in original["TRACKS"]:
        jobs = {(uid, ARM): wire for (label, uid), wire in wires.items() if label == track}
        replies = dispatch.stage(track, jobs, score=True)
        for index, (uid, card) in enumerate(cards.items()):
            receipt = replies.get((uid, ARM))
            score = None
            if receipt:
                assert receipt["request_sha256"] == sha(jobs[uid, ARM])
                grade = original["CROSS"]["score"](receipt, card["positions"], track)
                if grade["status"] == "OK":
                    score = (grade["match"] if track == "DetailedJudge" else grade)["matched"]
            outcomes[index]["scores"][track] = [*old[index]["scores"][track], score]
    return dict(rows=outcomes, dispatch=dispatch.stats, new_grades=len(dispatch.ledger),
                status=Counter(r["status"] for r in dispatch.ledger),
                reported_tokens=sum((r.get("usage") or {}).get("total_tokens") or 0 for r in dispatch.ledger),
                unknown_usage=sum((r.get("usage") or {}).get("total_tokens") is None for r in dispatch.ledger),
                retries=sum(r["automatic_retries"] for r in dispatch.ledger))


def main():
    original, cards, old, wires, pin = prepare()
    study = run_path(str(RESEARCH / "reports" / BASE.name / "scoped_constructive_planning_v1/study.py"))
    factory, probe = study["Dispatch"], study["PROBE"]
    factory.__init__.__globals__.update(RUN=RUN, PRIVATE=PRIVATE)
    PRIVATE.mkdir(parents=True, exist_ok=True, mode=0o700)
    with probe.runner_lock(RUN / "runner.lock"):
        probe.freeze(PRIVATE / "FROZEN.json", pin)
        if sys.argv[2] == "prepare":
            reuse = study["OLD"]["CROSSOVER"]["find_matching_service"](wires, pin["service"])
            print(json.dumps(dict(assigned=len(cards), candidates_with_answer=len(wires) // 2,
                                  grades=len(wires), prior_attempts=len(reuse),
                                  to_grade=len(wires) - len(reuse), registration_sha256=sha(pin))))
            return
        path = PRIVATE / "RESULT.json"
        if not path.exists():
            probe.freeze(path, measure(original, cards, old, wires, pin, factory))
        result = read(path)
        result["rows"].sort(key=lambda row: json.dumps(row, sort_keys=True))
        print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
