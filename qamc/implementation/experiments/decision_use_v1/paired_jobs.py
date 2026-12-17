"""Shared, resumable comparison jobs. Store private receipts once per exact wire and slot."""
from concurrent.futures import ThreadPoolExecutor, as_completed
from functools import partial
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch
import json
import re
import threading

from run import VERSION, POLICY, HERE, PLAN_ATTEMPTS, wire, b, policy as base
from qamc import beneficiary_binding as binding

BIND = "decision-binding-1"
FINGERPRINT = b.fill.sha([POLICY, sha256(Path(binding.__file__).read_bytes().replace(
    b"\r\n", b"\n")).hexdigest()])


def ask(client, key, stage, req):
    threading.current_thread().pace_label = stage
    try:
        return client.ask(key, stage, req)
    except b.fill.Interrupted as exc:
        if not str(exc).startswith("Truncated") or req["max_tokens"] >= 32768:
            raise
    # Preserve the original generation cap for the first retry of a writer.
    # Only truncated requests qualify for increased completion space.
    if stage in ("Write-bound", "Write-scoped", "Write-open", "Writer"):
        try:
            return client.ask(key + "/truncated", stage, req)
        except b.fill.Interrupted as exc:
            if not str(exc).startswith("Truncated"):
                raise
    for size in (16384, 32768):
        if size <= req["max_tokens"]:
            continue
        try:
            return client.ask(key, stage, dict(req, max_tokens=size))
        except b.fill.Interrupted as exc:
            if not str(exc).startswith("Truncated") or size == 32768:
                raise


def copy_owner_case(task, text):
    """On strict parse failure only, restore a unique literal span's capitalization."""
    data = base.array(text)
    query = task["query"]
    for item in data:
        if not isinstance(item, dict) or not isinstance(item.get("owner"), str):
            raise ValueError("Invalid owner field")
        owner = item["owner"]
        if owner == "$user" or owner in query:
            continue
        matches = list(re.finditer(re.escape(owner), query, flags=re.ASCII | re.IGNORECASE))
        if len(matches) != 1:
            raise ValueError("No unique owner span")
        item["owner"] = matches[0].group()
    return binding.slots(task, json.dumps(data, ensure_ascii=False))


def intact_links(text):
    """Recover only complete, flat JSON objects inside a damaged link array."""
    raw = text.strip()
    if not (raw.startswith("[") and raw.endswith("]")):
        raise ValueError("Missing outer array")
    items = re.split(r"(?<=\})\s*,\s*(?=\{)", raw[1:-1])
    output = []
    for item in items:
        try:
            link = json.loads(item)
        except json.JSONDecodeError:
            link = None
        output.append(link if isinstance(link, dict) else None)
    if not any(output):
        raise ValueError("No intact links")
    # Null placeholders count as rejections in the standard source validator.
    return json.dumps(output, ensure_ascii=False)


def validated(client, prefix, stage, req, parse):
    limit = PLAN_ATTEMPTS if stage == "Plan" else 3
    for attempt in range(limit):
        value = ask(client, f"{prefix}/{attempt}", stage, req)
        try:
            return parse(value)
        except (ValueError, KeyError, TypeError):
            if attempt + 1 == limit:
                if stage == "Aspects":
                    # Same assignment and final raw output, no new model call.
                    return copy_owner_case(json.loads(req["messages"][1]["content"]), value)
                if stage == "Link":
                    return parse(intact_links(value))
                raise ValueError(f"Invalid {stage} after {limit} attempts") from None


def encode(client, label, task, sources):
    """Replay the original plan and proposals exactly when a development cache exists."""
    plan = validated(client, f"{VERSION}/{label}/Plan", "Plan", wire(base.PLAN, task, 4096),
                     partial(base.plan, task))
    proposals, _ = validated(client, f"{VERSION}/{label}/Link", "Link",
                             wire(base.LINK, dict(assignment=task, decisions=plan, records=sources),
                                  4096), partial(base.links, sources, plan))
    visible = {s["memory_id"] for s in sources}
    packets = {k: base.project(task, plan, proposals, visible, protect=k == "scoped")
               for k in ("open", "scoped")}
    return plan, proposals, visible, packets


def restrict(client, label, task, sources, *, replay_base=None):
    # The aspect plan is a function of the public assignment alone. Share it
    # across repeated generations and histories for exactly that assignment.
    aspects = validated(client, f"{BIND}/aspects", "Aspects",
                        wire(binding.SLOTS, task, 4096), partial(binding.slots, task))
    plan, proposals, visible, packets = encode(replay_base or client, label, task, sources)
    links = binding.candidates(plan, proposals, aspects)
    if links:
        content = dict(assignment=task, aspects=aspects, links=links)
        pairs, rejected = validated(client, f"{BIND}/{label}/Match", "Match",
                                    wire(binding.MATCH, content, 4096),
                                    partial(binding.bind, links, aspects))
    else:
        pairs, rejected = [], 0
    packets["bound"] = binding.project(task, plan, proposals, visible, pairs)

    def size(name):
        return sum(len(d["evidence"]) for d in packets[name]["decisions"])

    assert size("bound") <= len(links) <= size("scoped")
    return packets, dict(aspects=len(aspects), admitted=size("scoped"), compatible=len(links),
                         bound=size("bound"), rejected=rejected,
                         same=packets["scoped"] == packets["bound"],
                         packet_hashes={k: b.fill.sha(v) for k, v in packets.items()})


def write(client, label, packets, name):
    # v1 cached its scoped answer under the open key for identical inputs.
    if name == "bound" and packets["bound"] == packets["scoped"]:
        name = "scoped"
    if name == "scoped" and packets["scoped"] == packets["open"]:
        name = "open"
    stage = "Write-" + name
    version = BIND if name == "bound" else VERSION
    return ask(client, f"{version}/{label}/{stage}/0", stage, wire(base.WRITE, packets[name], 8192))


def local_client(dest):
    client = b.fill.Journal(dest / "work", False)
    client.resume = True
    return client


def run_jobs(args, name, jobs, execute):
    """Jobs map case ids to input fingerprints. Scores are written only after both arms finish."""
    import msvcrt
    dest = args.out.resolve()
    if dest == args.root.resolve() or dest.is_relative_to(HERE.parents[3]):
        raise ValueError("Supply a private run directory separate from the repository and input.")
    if not jobs:
        raise ValueError("No planned cases")
    if not (args.live or args.replay):
        print(name, len(jobs), "verified jobs, dry run")
        return
    dest.mkdir(exist_ok=True, parents=True)
    with (dest / "run.lock").open("a+b") as lock:
        lock.seek(0)
        msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        folder = dest / name
        folder.mkdir(exist_ok=True)
        fingerprint = dict(policy=FINGERPRINT, jobs=jobs)
        record = folder / "manifest.json"
        if record.exists():
            if json.loads(record.read_bytes()) != fingerprint:
                raise ValueError("Changed policy or inputs. Use a new run folder.")
        elif args.replay:
            raise FileNotFoundError(record)
        elif args.live:
            b.fill.save(record, fingerprint)
        pending = []
        for label in jobs:
            path = folder / (label + ".json")
            if path.is_file() and not args.replay:
                row = json.loads(path.read_bytes())
                assert row["policy"] == FINGERPRINT and row["input"] == jobs[label]
            else:
                pending.append((label, path))
        print(name, "assigned", len(jobs), "pending", len(pending), flush=True)
        if not pending:
            return
        with patch.object(b.fill, "MeasuredClient", partial(b.Dispatch, rpm=18)):
            client = b.fill.Journal(dest / "work", args.live, per_key=12)
        client.resume = True
        if args.live and len(client.api.request_counts) != getattr(args, "expected_slots", 4):
            raise ValueError("Unexpected number of configured slots")
        workers = client.api.load_stage(name, 32) if args.live else 6

        def work(item):
            label, path = item
            if (dest / "PAUSE").exists() or (client.api and client.api.aborted):
                return False
            row = dict(policy=FINGERPRINT, input=jobs[label], **execute(client, label))
            if args.replay:
                assert json.loads(path.read_bytes()) == row, label
            else:
                b.fill.save(path, row)
            return True

        done = 0
        with ThreadPoolExecutor(max_workers=workers) as pool:
            futures = {pool.submit(work, item): item[0] for item in pending}
            for future in as_completed(futures):
                try:
                    ok = future.result()
                except Exception as error:
                    print("Unsettled", futures[future], type(error).__name__, flush=True)
                    if args.replay:
                        raise
                    continue
                done += int(ok)
                if ok and done % 25 == 0:
                    print(name, done, client.api.request_counts if args.live else "offline", flush=True)
        print("completed", done, "of", len(pending), flush=True)
        if done != len(pending):
            raise SystemExit(2)


def options(p):
    p.add_argument("root", type=Path)
    p.add_argument("out", type=Path)
    mode = p.add_mutually_exclusive_group()
    mode.add_argument("--live", action="store_true")
    mode.add_argument("--replay", action="store_true")
    return p
