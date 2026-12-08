"""Run only the additional released MemAdapter arm on the exposed roster."""

from collections import Counter
import inspect
import json
from pathlib import Path
import re
from runpy import run_path
import sys

from qamc.common import sha
from qamc.contextual_match.memadapter_bridge import MemAdapterBridge
from qamc.pa.core import Memory, PublicTask
from qamc.transport_helpers import read_reference


HERE = Path(__file__).resolve().parent
BASE = HERE.parent
RESEARCH = Path(sys.argv[1]).resolve()
RUN = RESEARCH / "runs" / BASE.name / HERE.name
PRIVATE = RUN / "private"
ORIGINAL = RUN.parent / "integrated_fresh_rpeval_v1/private"
STAGES = ("Stage1", "Stage2", "Stage3")
ARM = "MEMADAPTER"


def read(path):
    return json.loads(path.read_bytes())


def prepare():
    original = run_path(str(BASE / "integrated_fresh_rpeval_v1/trial.py"))
    cards, service = original["enrollment"]()
    binding = read(ORIGINAL / "FROZEN.json")
    archived = read(ORIGINAL / "RESULT.json")
    assert binding["cases"] == [[uid, sha(card)] for uid, card in cards.items()]
    assert service == binding["service"] == read_reference()[1]
    bridge = MemAdapterBridge(RESEARCH / "literature/qamc_contextual_match_20261111/MemAdapter")
    tracks = original["TRACKS"]
    public, rows = {}, {}
    for (uid, card), old in zip(cards.items(), archived["rows"], strict=True):
        assert (old["positions"], old["stratum"]) == (card["positions"], card["stratum"])
        assert set(old["scores"]) == set(tracks) and all(
            len(scores) == 2 and all(isinstance(score, int) and 0 <= score <= card["positions"]
                                     for score in scores) for scores in old["scores"].values())
        message = card["score_frames"]["DetailedJudge"]["messages"][1]["content"]
        labels, = re.findall(r"严格符合用户intent[:：]\s*([ABC]+)", message)
        assert len(labels) == card["positions"]
        task = card["task"]
        public[uid] = PublicTask("", task["query"], tuple(
            Memory(s["memory_id"], s["text"]) for s in card["sources"]),
            task["current_context"], tuple(task["facts"]))
        rows[uid] = {**old, "roles": {role: labels.count(role) for role in "ABC"}}
    published = read(BASE / "integrated_fresh_rpeval_v1/RESULT.json")
    sort_rows = lambda records: sorted((json.dumps(row, sort_keys=True) for row in records))
    assert sort_rows(archived["rows"]) == sort_rows(
        {key: row[key] for key in ("stratum", "positions", "scores")} for row in published["rows"])
    pin = dict(service=service, limits=dict.fromkeys((*STAGES, *tracks), len(cards)),
               predecessor=sha(binding), previous_grades=sha(archived["rows"]),
               assets=bridge.manifest(), generation_max_tokens=8192,
               code={name: sha((HERE / name).read_bytes()) for name in
                     ("PROTOCOL.md", "run.sh", "trial.py", "../integrated_fresh_rpeval_v1/trial.py")},
               bridge_sha256=sha(Path(inspect.getfile(MemAdapterBridge)).read_bytes()),
               start=sha([[uid, sha(bridge.request(task, "Stage1"))] for uid, task in public.items()]))
    return original, cards, public, rows, bridge, pin


def run(original, cards, tasks, rows, bridge, pin):
    dispatch_path = RESEARCH / "reports" / BASE.name / "scoped_constructive_planning_v1/study.py"
    dispatch_factory = run_path(str(dispatch_path))["Dispatch"]
    dispatch_factory.__init__.__globals__.update(RUN=RUN, PRIVATE=PRIVATE)
    dispatch = dispatch_factory(pin)
    active = dict.fromkeys(tasks)
    actors = {}
    status = {}
    for stage in STAGES:
        requests = {(uid, ARM): dict(bridge.request(tasks[uid], stage, previous), max_tokens=8192)
                    for uid, previous in active.items()}
        replies = dispatch.stage(stage, requests)
        active = {}
        for (uid, arm), receipt in replies.items():
            assert arm == ARM and receipt["request_sha256"] == sha(requests[uid, arm])
            if receipt["status"] != "OK":
                status[uid] = f"{stage}:{receipt['status']}"
            elif stage == "Stage3":
                answer = receipt["answer"].strip()
                status[uid] = "OK" if answer else "EMPTY_ANSWER"
                if answer:
                    actors[uid, ARM] = {"status": "OK", "answer": answer}
            else:
                try:
                    active[uid] = bridge.parse(tasks[uid], stage, receipt["answer"])
                except (ValueError, TypeError, KeyError, AttributeError):
                    status[uid] = f"{stage}:INVALID_CONTRACT"
    assert set(status) == set(cards)
    for track in original["TRACKS"]:
        requests = {key: dict(original["CORE"].judge_wire_for(cards[key[0]]["score_frames"][track],
                                                               value["answer"]), model="qwen3.8-flash")
                    for key, value in actors.items()}
        replies = dispatch.stage(track, requests, score=True)
        for uid, card in cards.items():
            receipt = replies.get((uid, ARM))
            count = None
            if receipt is not None:
                result = original["CROSS"]["score"](receipt, card["positions"], track)
                if result["status"] == "OK":
                    count = (result["match"] if track == "DetailedJudge" else result)["matched"]
            rows[uid]["scores"][track].append(count)

    cost = {}
    for step in (*STAGES, *original["TRACKS"]):
        receipts = [read(path) for path in (RUN / step / "visible").glob("*/record.json")]
        assert all(item["automatic_retries"] == 0 for item in receipts)
        cost[step] = dict(calls=len(receipts), statuses=Counter(item["status"] for item in receipts),
                          unknown_usage=sum(not item.get("usage") for item in receipts),
                          tokens=sum((item.get("usage") or {}).get("total_tokens", 0) for item in receipts))
    assert sum(cell["calls"] for cell in cost.values()) == len(dispatch.ledger)
    return dict(arms=["QAMC", "RP", ARM], count=35, positions=177,
                rows=sorted(rows.values(), key=lambda row: json.dumps(row, sort_keys=True)),
                generation_status=Counter(status.values()), costs=cost, dispatch=dispatch.stats)


def main():
    if sys.argv[2] == "read":
        print(json.dumps(read(PRIVATE / "RESULT.json"), indent=2, sort_keys=True))
        return
    original, cards, tasks, rows, bridge, pin = prepare()
    probe = original["PROBE"]
    PRIVATE.mkdir(parents=True, exist_ok=True, mode=0o700)
    with probe.runner_lock(RUN / "runner.lock"):
        probe.freeze(PRIVATE / "FROZEN.json", pin)
        if sys.argv[2] == "prepare":
            print(json.dumps(dict(assigned=len(cards), positions=sum(c["positions"] for c in cards.values()),
                                  served_model="qwen3.8-flash", author_commit=pin["assets"]["author_commit"],
                                  generation_max_tokens=8192, dispatch_limits=pin["limits"],
                                  registration_sha256=sha(pin)), indent=2))
            return
        path = PRIVATE / "RESULT.json"
        if not path.exists():
            probe.freeze(path, run(original, cards, tasks, rows, bridge, pin))


if __name__ == "__main__":
    main()
