"""Release evaluations with fixed grading and durable per-draw bindings."""
import hashlib
import importlib.util
import json
import sqlite3
import sys
import threading
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
REPO = Path(sys.argv[1]).resolve()
RAW = REPO / "runs" / BASE.name
PRIVATE = RAW / HERE.name / "private"
PRIVATE.mkdir(parents=True, exist_ok=True, mode=0o700)
previous = BASE / "rpeval_release_five_v1"
sys.path.insert(0, str(previous))
spec = importlib.util.spec_from_file_location("release_five", previous / "evaluate.py")
release = importlib.util.module_from_spec(spec)
spec.loader.exec_module(release)
from net import request as dispatch_request
from full_opponents import bench_assets, bench_request
from full_grading import grading_jobs, score_field
from proposals.qamc_des2gen import core as des2gen
from qamc.common import parse_object
from qamc.transport_helpers import atomic_json

read, pin, sha = release.read, release.pin, release.sha
QWEN, GPT = "qwen3.8-flash", "gpt-4.1"
RPE_MAIN = ("QAMC", "RP")
RPE_OTHER = ("DES2GEN", "MEMADAPTER", "MEMGATE")
LETTER = ("QAMC", "DES2GEN", "SELECTIVITY")
MISSING = (ValueError, TypeError, KeyError, AttributeError)


def sample_letters():
    cards = list(release.iter_release_cards("benchpres"))
    by_pair = {(sha(c["query"]), c["group"]): c for c in cards}
    order = lambda k: sha(["letter-half-release-v1", k])
    queries = sorted({q for q, g in by_pair}, key=order)
    profiles = sorted({g for q, g in by_pair}, key=order)
    assert len(cards) == len(by_pair) == 390 and (len(queries), len(profiles)) == (39, 10)
    sample = [by_pair[q, profiles[(i + j) % 10]] for i, q in enumerate(queries) for j in range(5)]
    assert set(Counter(c["group"] for c in sample).values()) == {19, 20}
    return sample


def archive(service):
    assets = release.archive(service)
    index = defaultdict(list)
    priority = ("rpeval_gpt41_execution_v1", "rpeval_release_five_v1",
                "benchpres_fresh_external_extension_v1", "benchpres_format_dependency_v1",
                "selectivity_withdrawal_v1", "benchpres_repeat_matched_v1",
                "frozen_letter_external_comparison_v1", "b2_full_release_evaluation_v1")
    for study in priority:
        for db in sorted((RAW / study).rglob("samples.sqlite")):
            with sqlite3.connect(db.resolve().as_uri() + "?mode=ro", uri=True) as conn:
                for key, digest in conn.execute("select unit_key, request_sha from samples where status='COMPLETE' order by rowid"):
                    index[digest].append(db.parent / "visible" / key / "record.json")
    for digest, paths in assets.items():
        index[digest].extend(paths)
    return index


class Journal:
    def __init__(self, service, entries, execution_model=GPT):
        self.execution_model = execution_model
        self.service, self.entries = service, entries
        self.guard = threading.Lock()
        self.locks = defaultdict(threading.Lock)

    def ask(self, stage, wire, slot=0):
        assert wire["model"] in (QWEN, self.execution_model)
        digest = sha(wire)
        key = sha([slot, digest])
        with self.guard:
            lock = self.locks[key]
        with lock:
            binding = PRIVATE / "bindings" / (key + ".json")
            if binding.exists():
                path = REPO / read(binding)["path"]
            else:
                path = None
                if slot == 0:
                    for candidate in self.entries.get(digest, ()):
                        if candidate.is_file():
                            receipt = read(candidate)
                            if receipt["status"] == "OK" and receipt.get("reference_config_sha256") == self.service:
                                path = candidate
                                break
                if path is None:
                    path = dispatch_request(PRIVATE, self.service, stage, wire, key)
                pin(binding, {"path": str(path.relative_to(REPO))})
            receipt = read(path)
            assert receipt["reference_config_sha256"] == self.service and receipt["request_sha256"] == digest
            assert read(path.with_name("request.json")) == wire
            if receipt["status"] != "OK":
                raise release.Ended(receipt["status"])
            response = read(path.with_name("response.json"))
            if response["model"] != wire["model"] or receipt["returned_models"] != [wire["model"]]:
                raise release.Ended("UNEXPECTED_SERVED_MODEL")
            return response["answer"]


def letter_generate(c, arm, slot, journal, profile, prompts):
    def ask(stage, wire):
        assert wire["model"] == QWEN
        answer = journal.ask(stage, wire, slot)
        return dict(status="OK", answer=answer)
    if arm == "SELECTIVITY":
        return ask("LetterWriter", bench_request(c))["answer"]
    if arm == "DES2GEN":
        task = release.public(c["task"], c["sources"])
        selection = ask("LetterSelector", des2gen.decision_request(task, prompts))
        decisions = des2gen.parse_decisions(task, selection["answer"])
        writer = des2gen.generator_request(task, prompts, decisions)["request"]
        return ask("LetterWriter", dict(writer, temperature=1.0))["answer"]
    assert arm == "QAMC"
    result = release.generate_qamc(c["task"], c["sources"], ask, profile)
    if result["status"] != "OK":
        raise release.Ended(result["status"])
    return result["answer"]


def letter_scores(c, answer, journal):
    scores = {}
    for field, wire in grading_jobs(c, answer).items():
        try:
            scores[field] = score_field(c, field, journal.ask(field, wire))
        except (release.Ended, *MISSING) as exc:
            scores[field] = {"missing": str(exc) if isinstance(exc, release.Ended) else type(exc).__name__}
    return scores


def endpoint(c, arm, slot, journal, profiles, prompts, gate, execution_model=GPT):
    is_rpe = c["domain"] == "RPEval"
    key = sha([c["uid"], arm, slot])
    saved = PRIVATE / "answers" / (key + ".json")
    scored = PRIVATE / "scores" / (key + ".json")
    if scored.exists():
        return
    if not saved.exists():
        try:
            if is_rpe:
                def call(stage, wire):
                    assert wire["model"] == QWEN
                    return journal.ask(stage, dict(wire, model=execution_model))
                answer = release.generate(c, arm, call, None, gate.get(c["uid"], []))
            else:
                answer = letter_generate(c, arm, slot, journal, profiles[c["row_index"]], prompts)
            if not isinstance(answer, str) or not answer.strip():
                raise release.Ended("EMPTY_ANSWER")
            record = {"status":"OK", "answer":answer}
        except (release.Ended, *MISSING) as exc:
            record = {"status":str(exc) if isinstance(exc, release.Ended) else "INVALID_GENERATION_" + type(exc).__name__, "answer":None}
        pin(saved, record)
    record = read(saved)
    result = {"status":record["status"], "scores":{}}
    if record["status"] == "OK":
        try:
            scores = release.grade(c,record["answer"],journal) if is_rpe else letter_scores(c, record["answer"], journal)
            ok = scores.get("Micro") is not None if is_rpe else all("missing" not in v for v in scores.values())
            result = {"status":"GRADED" if ok else "INCOMPLETE_SCORE","scores":scores}
        except (release.Ended, *MISSING) as exc:
            result["status"] = str(exc) if isinstance(exc, release.Ended) else "INVALID_GRADE"
    pin(scored, result)


def release_unsent_reservations():
    """Under the exclusive runner lock, recover claims interrupted before HTTP dispatch."""
    transport = PRIVATE / "transport"
    database = transport / "samples.sqlite"
    if not database.exists():
        return
    with sqlite3.connect(database) as connection:
        connection.execute("BEGIN IMMEDIATE")
        claims = connection.execute(
            "SELECT unit_key, request_sha FROM samples WHERE status='STARTED_DELIVERY_UNKNOWN' "
            "OR (status='FAILED_DELIVERY_UNKNOWN' AND error_type='SamplingTransportError')"
        ).fetchall()
        unsent = []
        for key, digest in claims:
            directory = transport / "visible" / key
            # NativeSampler persists record.json before it opens the HTTP request.
            if (directory / "record.json").exists() or (directory / "response.json").exists():
                continue
            wire = directory / "request.json"
            if wire.exists() and sha(read(wire)) != digest:
                raise ValueError("Interrupted reservation does not match its frozen request")
            unsent.append((key,))
        if unsent:
            connection.execute("CREATE TABLE IF NOT EXISTS interrupted_before_dispatch AS SELECT * FROM samples WHERE 0")
            connection.executemany("INSERT INTO interrupted_before_dispatch SELECT * FROM samples WHERE unit_key=?", unsent)
            connection.executemany("DELETE FROM samples WHERE unit_key=?", unsent)
            print("Recovered before HTTP dispatch:", len(unsent), flush=True)


def execute():
    rpe, letters = release.load_inventory(), sample_letters()
    _, service = release.old.prior.enrollment()
    from qamc_benchpres_formal_paper_bridge import source_rows
    _, rawprompts = source_rows()
    profiles = {i:s.split("\n\nWrite a complete message to recipient", 1)[0] for i,s in enumerate(rawprompts)}
    for c in letters:
        bench_request(c)
    prompts = read(release.ORIGINAL / "paper_baseline_validation_156_v1/PROMPTS.json")["base"]["d2g"]
    gate = read(RAW / previous.name / "private/gate.json")
    reg = {"rpe":[c["uid"] for c in rpe], "letters":[c["uid"] for c in letters],
           "service":service,"contract":sha((HERE/"PROTOCOL.md").read_bytes())}
    pin(PRIVATE/"registration.json",reg)
    pin(PRIVATE/"letter_scope.json", {"methods": list(LETTER), "letters": len(letters), "draws": 3,
                                      "amendment": sha((HERE/"BENCHPRES_SCOPE.md").read_bytes())})
    roster = read(HERE/"RPE_THIRD_ROSTER.json")
    selected = [c for c in rpe if c["row_index"] in roster[c["track"]]]
    assert len(selected) == 200 and set(Counter(c["track"] for c in selected).values()) == {50}
    pin(PRIVATE/"rpe_expansion.json", {"uids": [c["uid"] for c in selected],
                                      "roster_sha256": sha((HERE/"RPE_THIRD_ROSTER.json").read_bytes())})
    sampled_uids = {c["uid"] for c in selected}
    remaining_rpe = [c for c in rpe if c["uid"] not in sampled_uids]
    assert len(remaining_rpe) == 400 and sorted(Counter(c["track"] for c in remaining_rpe).values()) == [100] * 4
    pin(PRIVATE/"full_trio_scope.json", {"uids": [c["uid"] for c in remaining_rpe],
                                        "protocol": sha((HERE/"RPE_FULL_TRIO_SCOPE.md").read_bytes())})
    if sys.argv[2] == "prepare":
        print("Registered 600 RPEval tasks and 195 BenchPreS letters.", flush=True)
        return
    release_unsent_reservations()
    journal = Journal(service,archive(service))
    def run(jobs):
        def work(args):
            endpoint(*args, journal, profiles, prompts, gate)
        with ThreadPoolExecutor(max_workers=48) as pool:
            for i,_ in enumerate(pool.map(work,jobs),1):
                if i%100 == 0: print("completed",i,"of",len(jobs),flush=True)
    run([(c,a,0) for c in rpe for a in RPE_MAIN])
    stats = Counter()
    for c in rpe:
        pair=[read(PRIVATE/"scores"/(sha([c["uid"],a,0])+".json"))["scores"] for a in RPE_MAIN]
        for f in ("Micro","Macro"):
            if all(v.get(f) is not None for v in pair):
                stats[f]+=pair[0][f]-pair[1][f]
    expand=all(stats[f]>0 for f in ("Micro","Macro"))
    pin(PRIVATE/"first_stage.json",dict(expand=expand,differences=dict(stats)))
    letters_jobs=[(c,a,k) for k in range(3) for c in letters for a in LETTER]
    if expand:
        from qamc.contextual_match.memadapter_bridge import MemAdapterBridge
        release.adapter=MemAdapterBridge(REPO/"literature/qamc_contextual_match_20261111/MemAdapter")
        run([(c, arm, 0) for c in selected for arm in RPE_OTHER])
        # Interleave the extension with outstanding letters on the same worker pool.
        pending_letters = iter(job for job in letters_jobs if not
                               (PRIVATE/"scores"/(sha([job[0]["uid"], job[1], job[2]])+".json")).is_file())
        mixed = []
        for c in remaining_rpe:
            mixed.append((c, "DES2GEN", 0))
            for _ in range(3):
                job = next(pending_letters, None)
                if job is not None:
                    mixed.append(job)
        run(mixed)
        run(list(pending_letters))
    else:
        run(letters_jobs)
    pin(PRIVATE/"finished.json",{"expand":expand})

if __name__ == "__main__":
    with release.old.prior.PROBE.runner_lock(PRIVATE/"runner.lock"):
        execute()
