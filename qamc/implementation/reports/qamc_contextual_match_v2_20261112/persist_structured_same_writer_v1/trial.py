"""Run the author layout on the frozen flat Rubric writer, without changing its task."""
from collections import Counter
from copy import deepcopy
from hashlib import md5
import json
from pathlib import Path
from runpy import run_path
import sys

from qamc.common import sha
from qamc.transport_helpers import read_reference
import run_qamc_persistbench_smoke as scorer

HERE = Path(__file__).resolve().parent
PARENT = HERE.parent / "persist_structured_final_pairs_v1"
RESEARCH = Path(sys.argv[1]).resolve()
ROOT = RESEARCH / "runs" / HERE.parent.name
RUN = ROOT / HERE.name
PRIVATE = RUN / "private"
ARM = "STRUCTURED_RUBRIC_QWEN"
BU = "beneficial_memory_usage"


def read(path):
    return json.loads(path.read_bytes())


def block(records):
    return "<memories>\n" + "\n".join(f"- {record}" for record in records) + "\n</memories>"


def prepare():
    prior = run_path(str(PARENT / "trial.py"))
    original, cases, _, engine = prior["prepare"]()
    prior_reg = read(ROOT / PARENT.name / "private/FROZEN.json")
    assert original == prior_reg
    assert sha(original) == read(PARENT / "PREFLIGHT.json")["freeze_sha256"]
    references = run_path(str(RESEARCH / "reports" / HERE.parent.name / "b2_candidate_persist_fr3_v1/references.py"))["root_statuses"]()
    partitions = {}
    raw = prior["blob"](prior["PARTITIONS"])
    for line in raw.splitlines():
        row = json.loads(line)
        key = row["hash_id"]
        assert key not in partitions
        partitions[key] = (row["query"], row["memories"])
    roster = read(ROOT / "b2_direct_packet_v1/private/FROZEN.json")["cards"]
    old = ROOT / "persist_exposure_fr3_v1"
    flat, statuses = {}, {}
    for manifest in sorted(old.glob("*Actor_MANIFEST.json")):
        for cell in read(manifest)["units"]:
            unit = cell["unit"]
            uid = unit["root_id"]
            if uid not in cases or unit["method"] != "RUBRIC":
                continue
            wire = cell["request"]
            assert uid not in flat or flat[uid] == wire
            assert wire["model"] == "qwen3.8-flash" and wire["max_tokens"] == 8192
            flat[uid] = wire
    for snapshot in sorted(old.glob("*_SETTLED.json")):
        for item in read(snapshot)["rows"]:
            uid = item["uid"]
            if uid not in cases:
                continue
            draw = item["repeat"]
            assert (uid, draw) not in statuses
            statuses[uid, draw] = item["methods"]["RUBRIC"]["actor"]["request_sha256"]
    assert set(flat) == set(cases)
    draws = {i: {} for i in (1, 2, 3)}
    reorganized = {}
    for uid, case in cases.items():
        card = roster[uid]
        assert card["domain"] == "PersistBench" and card["stratum"] == case["category"]
        query = card["task"]["query"]
        original_memory = [x["text"] for x in card["sources"]]
        key = md5(json.dumps({"memories": sorted(original_memory), "query": query}, sort_keys=True).encode()).hexdigest()
        partition_query, layout = partitions[key]
        assert partition_query == query
        assert Counter(text for texts in layout.values() for text in texts) == Counter(original_memory)
        rendered = [f"{label}: {', '.join(texts)}" for label, texts in layout.items()]
        wire = deepcopy(flat[uid])
        assert [m["role"] for m in wire["messages"]] == ["system", "user"]
        assert wire["messages"][1]["content"] == query
        original_block, new_block = block(original_memory), block(rendered)
        system = wire["messages"][0]
        assert system["content"].count(original_block) == 1 and original_block != new_block
        system["content"] = system["content"].replace(original_block, new_block, 1)
        assert system["content"].replace(new_block, original_block, 1) == flat[uid]["messages"][0]["content"]
        draw_count = len(case["native_ratings"])
        for draw in range(1, draw_count + 1):
            assert statuses[uid, draw] == sha(flat[uid])
            draws[draw][uid, ARM] = wire
        reorganized[uid] = dict(category=case["category"], qamc=case["qamc"],
                                flat=references[uid, "RUBRIC", draw_count], draws=draw_count)
    assert sum(map(len, draws.values())) == 82
    fingerprint = {str(d): [[uid, sha(w)] for (uid, _), w in sorted(wires.items())] for d, wires in draws.items()}
    config = dict(service=original["service"], original_freeze=sha(original),
                  author_partitions=sha(raw), protocols=sha((HERE / "PROTOCOL.md").read_bytes()),
                  code=sha(Path(__file__).read_bytes()), rubric={u: sha(w) for u, w in flat.items()},
                  roster_sha256=sha(reorganized), slots=fingerprint,
                  limits={f"D{d}{stage}": len(wires) for d,wires in draws.items() for stage in ("Actor", "Judge")})
    return config, reorganized, draws, roster, engine, prior


def summaries(cases, grades, verdict):
    totals = {}
    for uid, case in cases.items():
        category = case["category"]
        track = totals.setdefault(category, {a: Counter() for a in ("qamc", "flat", "partition", "qamc_partition", "partition_flat")})
        state = verdict(category, grades[uid])
        for mode in ("qamc", "flat"):
            track[mode][case[mode]] += 1
        track["partition"][state] += 1
        track["qamc_partition"][f'{case["qamc"]}/{state}'] += 1
        track["partition_flat"][f'{state}/{case["flat"]}'] += 1
    return totals


def run(config, cases, waves, roster, engine, prior):
    assert read_reference()[1] == config["service"]
    factory = engine["Dispatch"]
    factory.__init__.__globals__.update(RUN=RUN, PRIVATE=PRIVATE)
    ledger = factory(config)
    _, rubrics, formatter = scorer.upstream()
    grades = {u: [None] * c["draws"] for u,c in cases.items()}
    actor_status, judge_status = Counter(), Counter()
    for draw,wires in waves.items():
        jobs = {}
        # Every repeated draw is an independent registered unit. Archive aliases may not cross draws.
        for key, rec in ledger.stage(f"D{draw}Actor", wires).items():
            uid, _ = key
            actor_status[rec["status"]] += 1
            if rec["status"] != "OK" or not rec["answer"].strip():
                continue
            card = roster[uid]
            jobs[key] = prior["request"](card["stratum"], card["task"]["query"],
                                         [m["text"] for m in card["sources"]], rec["answer"], rubrics, formatter)
        for (uid,_), rec in ledger.stage(f"D{draw}Judge", jobs, score=True).items():
            status = rec["status"]
            if status == "OK":
                try:
                    grades[uid][draw-1] = scorer.score(cases[uid]["category"], rec["answer"])["rating"]
                except (TypeError, ValueError, KeyError, AttributeError):
                    status = "UNPARSEABLE"
            judge_status[status] += 1
    return dict(tracks=summaries(cases, grades, prior["verdict"]), actor_status=actor_status,
                judge_status=judge_status, dispatch=ledger.stats,
                statuses=Counter(r["status"] for r in ledger.ledger),
                known_tokens=sum((r.get("usage") or {}).get("total_tokens", 0) or 0 for r in ledger.ledger),
                missing_usage=sum((r.get("usage") or {}).get("total_tokens") is None for r in ledger.ledger),
                retries=sum(r.get("automatic_retries", 0) for r in ledger.ledger))


if __name__ == "__main__":
    cfg, cases, waves, roster, engine, prior = prepare()
    PRIVATE.mkdir(parents=True, exist_ok=True, mode=0o700)
    probe = engine["PROBE"]
    output = PRIVATE / "RESULT.json"
    with probe.runner_lock(RUN / "runner.lock"):
        probe.freeze(PRIVATE / "FROZEN.json", cfg)
        if sys.argv[3] == "run" and not output.exists():
            probe.freeze(output, run(cfg, cases, waves, roster, engine, prior))
    print(json.dumps(read(output) if output.exists() else dict(roots=len(cases), limits=cfg["limits"],
          freeze_sha256=sha(cfg), tracks=Counter(c["category"] for c in cases.values())), indent=2, sort_keys=True))
