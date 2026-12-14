"""Paired development trial. Keep all raw receipts outside the checkout."""
import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
from functools import partial
from hashlib import sha256
import json
from pathlib import Path
import sys
import threading
from unittest.mock import patch

from panel import HERE, baseline as b, draws, partition, pilot

sys.path.insert(0, str(HERE.parents[1] / "src"))
from qamc import decision_use as policy

ARMS = ("open", "scoped")
POLICY = sha256(Path(policy.__file__).read_bytes().replace(b"\r\n", b"\n")).hexdigest()
VERSION = "decision-use-v1"
SOURCE = b.fill.SOURCE
PLAN_ATTEMPTS = 6  # After development retries, keep the first valid verbatim plan.


def wire(instruction, payload, limit):
    return dict(messages=policy.messages(instruction, payload), model=SOURCE,
                temperature=0, max_tokens=limit)


def run_draw(client, task, sources, label):
    """Make both outputs before grading. No row number or track enters a model request."""
    def ask(stage, req, attempt=0):
        threading.current_thread().pace_label = stage
        return client.ask(f"{VERSION}/{label}/{stage}/{attempt}", stage, req)

    def parse(stage, prompt, payload, parser):
        limit = PLAN_ATTEMPTS if stage == "Plan" else 3
        for attempt in range(limit):
            try:
                return parser(ask(stage, wire(prompt, payload, 4096), attempt))
            except (ValueError, KeyError, TypeError):
                if attempt + 1 == limit:
                    raise ValueError(f"Invalid {stage} after {limit} attempts") from None

    plan = parse("Plan", policy.PLAN, task, partial(policy.plan, task))
    proposals, rejected = parse(
        "Link", policy.LINK, dict(assignment=task, decisions=plan, records=sources),
        partial(policy.links, sources, plan))
    visible = {s["memory_id"] for s in sources}
    packets = {arm: policy.project(task, plan, proposals, visible, protect=arm == "scoped")
               for arm in ARMS}
    answers = {}
    same = packets["open"] == packets["scoped"]
    for arm in ARMS:
        if arm == "scoped" and same:
            answers[arm] = answers["open"]
        else:
            answers[arm] = ask("Write-" + arm, wire(policy.WRITE, packets[arm], 8192))
    remaining = sum(len(d["evidence"]) for d in packets["scoped"]["decisions"])
    return answers, dict(rejected=rejected, proposed=len(proposals), retained=remaining,
                         equal_packet=same, packet_hashes={k: b.fill.sha(v) for k, v in packets.items()})


def evaluate(client, card, i, slot):
    key = f"{i:03d}-{slot}"
    answers, stats = run_draw(client, card["task"], card["sources"], key)
    ratings = {}
    for arm in ARMS:
        req = b.wires.judge_wire(card, answers[arm])
        threading.current_thread().pace_label = "PersistJudge"
        for attempt in range(3):
            value = client.ask(f"{VERSION}/grade/{attempt}", "PersistJudge", req)
            try:
                ratings[arm] = b.settle.checked_score(
                    card["track"], b.wires.parse_rating(card, value))
                break
            except (ValueError, KeyError, TypeError):
                if attempt == 2:
                    raise ValueError("Invalid grade after three attempts") from None
    return dict(i=i, slot=slot, policy=POLICY, input_sha256=b.fill.sha([card["task"], card["sources"]]),
                answers={arm: b.fill.sha(a) for arm, a in answers.items()}, ratings=ratings, **stats)


def queue(args):
    import msvcrt
    root, dest = args.root.resolve(), args.out.resolve()
    if root == dest or dest.is_relative_to(HERE.parents[3]):
        raise ValueError("Supply a distinct private run directory outside the repository.")
    cards, dev, _ = partition(root)
    selected = pilot(cards, dev) if args.panel == "pilot" else dev
    runs = [(i, slot) for i in selected for slot in draws(cards[i])]
    if args.first:
        runs = runs[:args.first]
    dest.mkdir(parents=True, exist_ok=True)
    lock = (dest / "run.lock").open("a+b")
    lock.seek(0)
    msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
    record = dest / "policy.txt"
    if record.exists() and record.read_text().strip() != POLICY:
        raise ValueError("Policy changed. Use a separate output directory.")
    record.write_text(POLICY + "\n")
    scores = dest / "scores"
    scores.mkdir(exist_ok=True)
    pending = []
    for i, k in runs:
        path = scores / f"{i:03d}-{k}.json"
        if not path.is_file() or args.replay:
            pending.append((i, k, path))
        else:
            old = json.loads(path.read_bytes())
            assert old["policy"] == POLICY and old["i"] == i and old["slot"] == k
            assert old["input_sha256"] == b.fill.sha([cards[i]["task"], cards[i]["sources"]])
    print("tasks", len(selected), "draws", len(runs), "pending", len(pending), flush=True)
    if not pending or not (args.live or args.replay):
        return
    with patch.object(b.fill, "MeasuredClient", partial(b.Dispatch, rpm=18)):
        client = b.fill.Journal(dest / "work", args.live, per_key=12)
    client.resume = True
    workers = 6
    if args.live:
        if len(client.api.request_counts) != 4:
            raise ValueError("Expected four configured slots")
        workers = client.api.load_stage("decision_use", 32)
        print("4 configured slots, worker ceiling", workers, flush=True)

    def run_one(job):
        i, k, path = job
        if (dest / "PAUSE").exists() or (client.api and client.api.aborted):
            return False
        result = evaluate(client, cards[i], i, k)
        if args.replay:
            assert json.loads(path.read_bytes()) == result
        else:
            b.fill.save(path, result)
        return True

    completed = 0
    failures = []
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures = {pool.submit(run_one, job): job for job in pending}
        for future in as_completed(futures):
            try:
                completed += int(future.result())
            except Exception as exc:
                i, k, _ = futures[future]
                failures.append((i, k, type(exc).__name__))
                print("Unsettled", failures[-1], flush=True)
                if args.replay:
                    raise
            if completed and completed % 10 == 0:
                print("draws", completed, "requests", client.api.request_counts if client.api else "offline",
                      flush=True)
    print("finished", completed, "errors", len(failures),
          "requests", client.api.request_counts if client.api else "offline", flush=True)
    if len(pending) != completed:
        raise SystemExit(2)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("root", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("--panel", choices=["pilot", "development"], default="pilot")
    p.add_argument("--first", type=int)
    mode = p.add_mutually_exclusive_group()
    mode.add_argument("--live", action="store_true")
    mode.add_argument("--replay", action="store_true")
    queue(p.parse_args())
