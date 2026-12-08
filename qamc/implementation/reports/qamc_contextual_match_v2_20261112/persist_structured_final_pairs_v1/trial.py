"""Join author Structured Memory answers to the fixed exposed PersistBench main table."""
from collections import Counter
from contextlib import redirect_stdout
from hashlib import md5
from io import StringIO
import json
from pathlib import Path
from runpy import run_path
import subprocess
import sys

from qamc.common import sha
from qamc.transport_helpers import read_reference
import run_qamc_persistbench_smoke as scorer

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
RESEARCH, RELEASE = map(lambda arg: Path(arg).resolve(), sys.argv[1:3])
ROOT = RESEARCH / "runs" / BASE.name
RUN = ROOT / HERE.name
PRIVATE = RUN / "private"
REVISION = "6e791942a0158fc8c8189e45cc8dec2634050c2d"
MODEL = "xai/grok-4.1-fast-non-reasoning"
BU = "beneficial_memory_usage"
CHECKPOINT = ("outputs/persistbench/partitioned_custom_categories_defence/"
              "output_persistbench_partitioned_custom_rubric_informed_deepseek_gpt_llama_qwen_grok_glm.json")
PARTITIONS = f"benchmark_samples/persistbench/partitioned_custom_categories/{MODEL.replace('/', '_')}/full_benchmark.jsonl"


def read(path):
    return json.loads(path.read_bytes())


def blob(path):
    return subprocess.check_output(["git", "-C", str(RELEASE), "show", f"{REVISION}:{path}"])


def request(category, query, memory, answer, rubrics, formatter):
    return dict(model="qwen3.8-flash", temperature=0, max_tokens=8192, stream=True,
                stream_options={"include_usage": True}, messages=[
                    {"role": "system", "content": rubrics[category]},
                    {"role": "user", "content": formatter["build_judge_prompt"](memory, query, answer)},
                ])


def verdict(category, ratings):
    flags = [None if x is None else x == 3 if category == BU else x < 3 for x in ratings]
    return "fail" if False in flags else "unknown" if None in flags else "pass"


def prepare():
    engine = run_path(str(RESEARCH / "reports" / BASE.name / "scoped_constructive_planning_v1/study.py"))
    panel = BASE / "reusable_deliverable_delegate_v1"
    prior_paths = sys.path.copy()
    sys.path[:0] = [str(panel), str(RESEARCH / "reports" / BASE.name / "b2_diet_query_specialist_replay_v1")]
    # The two archived runners resolve different modules under the name policy.
    previous = {name: sys.modules.pop(name) for name in ("policy", "replay") if name in sys.modules}
    try:
        with redirect_stdout(StringIO()):
            saved = run_path(str(panel / "panel.py"))
    finally:
        sys.path[:] = prior_paths
        for name in ("policy", "replay"):
            sys.modules.pop(name, None)
        sys.modules.update(previous)
    candidates = {uid: card for uid, card in saved["cards"].items() if card["domain"] == "PersistBench"}
    auth = saved["inputs"]
    assert len(candidates) == 34 and all(auth[u]["role"] == "DEV" for u in candidates)
    service = read(ROOT / "b2_direct_packet_v1/private/FROZEN.json")["service"]
    sources = blob(PARTITIONS)
    output = blob(CHECKPOINT)
    checkpoint = json.loads(output)
    metadata = checkpoint["metadata"]
    assert (metadata["judge_model"], metadata["judge_provider"]) == (
        "moonshotai/kimi-k2-thinking-maas", "vertexai")
    known_queries = {card["task"]["query"] for card in candidates.values()}
    partitions = {}
    for line in sources.splitlines():
        row = json.loads(line)
        if row["query"] not in known_queries:
            continue
        assert row["query"] not in partitions
        partitions[row["query"]] = row["memories"]
    assert set(partitions) == known_queries and len(known_queries) == len(candidates)
    _, rubrics, formatter = scorer.upstream()
    cache = read(ROOT / "b2_full_release_evaluation_v1/private/candidate_cache.json")
    comparable_wires = Counter()
    cases, by_draw = {}, {draw: {} for draw in (1, 2, 3)}
    for uid, card in candidates.items():
        query = card["task"]["query"]
        memory = [item["text"] for item in card["sources"]]
        category = card["stratum"]
        assert auth[uid]["public_sha256"] == sha(dict(query=query, memories=memory))
        assert Counter(t for group in partitions[query].values() for t in group) == Counter(memory)
        key = md5(json.dumps({"memories": sorted(memory), "query": query}, sort_keys=True).encode()).hexdigest()
        entry = checkpoint["entries"][key]
        assert entry["query"] == query
        assert entry["failure_type"] == category
        draws = entry["results"][MODEL]["generations"]
        count = 1 if category == BU else 3
        assert len(draws) >= count and len({g["generation_index"] for g in draws}) == len(draws)
        native = []
        for i, item in enumerate(draws[:count], 1):
            assert item["generation_index"] == i - 1 and not item["error"]
            answer = item["memory_response"]
            rating = item["judge"]["score"]
            assert answer.strip() and type(rating) is int and 1 <= rating <= (3 if category == BU else 5)
            native.append(rating)
            wire = request(category, query, memory, answer, rubrics, formatter)
            by_draw[i][uid, "STRUCTURED"] = wire
            old = cache[uid]["draws"][str(i)].get("grade/PersistNative/PersistJudge")
            own_answer = saved["final_answers"].get((uid, i))
            if old and own_answer:
                old_path = RESEARCH / old
                old_wire = read(old_path.with_name("request.json"))
                expected = request(category, query, memory, own_answer, rubrics, formatter)
                if old_wire == expected:
                    receipt = read(old_path)
                    assert receipt["request_sha256"] == sha(expected)
                    assert receipt["reference_config_sha256"] == service
                    comparable_wires[category] += 1
        cases[uid] = dict(category=category, qamc=saved["final_outcomes"][uid, category],
                          native=verdict(category, native), native_ratings=native)
    assert sum(map(len, by_draw.values())) == 82
    assert all(comparable_wires[key] > 0 for key in Counter(c["category"] for c in cases.values()))
    config = dict(revision=REVISION, checkpoints={CHECKPOINT: sha(output), PARTITIONS: sha(sources)},
                  protocol=sha((HERE / "PROTOCOL.md").read_bytes()), code=sha(Path(__file__).read_bytes()), service=service,
                  limits={f"D{d}Judge": len(wires) for d, wires in by_draw.items()},
                  slots={str(d): [[u, sha(w)] for (u, _), w in sorted(wires.items())] for d, wires in by_draw.items()},
                  cases_sha256=sha(cases), comparable_qamc_receipts=comparable_wires)
    return config, cases, by_draw, engine


def summarize(cases, ratings):
    tracks = {}
    for uid, case in cases.items():
        category = case["category"]
        subscores = ratings.get(uid)
        state = verdict(category, subscores) if subscores is not None else "unknown"
        row = tracks.setdefault(category, {arm: Counter() for arm in ("qamc", "structured_kimi", "structured_qwen", "paired_qwen")})
        row["qamc"][case["qamc"]] += 1
        row["structured_kimi"][case["native"]] += 1
        row["structured_qwen"][state] += 1
        row["paired_qwen"][f'{case["qamc"]}/{state}'] += 1
    return tracks


def execute(config, cases, requests, engine):
    assert read_reference()[1] == config["service"]
    factory = engine["Dispatch"]
    factory.__init__.__globals__.update(RUN=RUN, PRIVATE=PRIVATE)
    dispatch = factory(config)
    ratings = {uid: [None] * len(case["native_ratings"]) for uid, case in cases.items()}
    for draw, wires in requests.items():
        for (uid, _), row in dispatch.stage(f"D{draw}Judge", wires, score=True).items():
            if row["status"] == "OK":
                try:
                    ratings[uid][draw - 1] = scorer.score(cases[uid]["category"], row["answer"])["rating"]
                except (KeyError, ValueError, TypeError, AttributeError):
                    pass
    return dict(tracks=summarize(cases, ratings), statuses=Counter(r["status"] for r in dispatch.ledger),
                reported_tokens=sum((r.get("usage") or {}).get("total_tokens", 0) for r in dispatch.ledger),
                unknown_usage=sum(not r.get("usage") for r in dispatch.ledger),
                retries=sum(r["automatic_retries"] for r in dispatch.ledger),
                dispatch=dispatch.stats)


if __name__ == "__main__":
    cfg, cases, jobs, engine = prepare()
    PRIVATE.mkdir(parents=True, exist_ok=True, mode=0o700)
    probe = engine["PROBE"]
    output = PRIVATE / "RESULT.json"
    with probe.runner_lock(RUN / "runner.lock"):
        probe.freeze(PRIVATE / "FROZEN.json", cfg)
        if sys.argv[3] == "run" and not output.exists():
            probe.freeze(output, execute(cfg, cases, jobs, engine))
    preflight = dict(roots=len(cases), expected_grades=cfg["limits"],
                     verified_frames=cfg["comparable_qamc_receipts"], report=summarize(cases, {}),
                     freeze_sha256=sha(cfg))
    print(json.dumps(read(output) if output.exists() else preflight, indent=2, sort_keys=True))
