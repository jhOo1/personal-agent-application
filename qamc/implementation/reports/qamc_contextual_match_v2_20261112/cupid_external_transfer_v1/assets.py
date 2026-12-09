"""Pinned CUPID enrollment, author prompts, and input projections."""

from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
from runpy import run_path
import subprocess

import pyarrow.parquet as parquet
import yaml


HERE = Path(__file__).resolve().parent
AUTHOR_COMMIT = "a8560cab293ae98be4fe260689d58bddf96b51ef"
DATA_REVISION = "f6e5fdae9b31f2b400d6ceb281a6a6760cc00309"
DATA_SHA = "6d68af09f7fbe52df0a3bd621604104696d0f481f166be5c06dd65bbb089aaae"
GIT_RUNTIME = "deed812502b7ecba7b43a7a30e5cf8f293ca1dc6"
SEED = "QAMC-CUPID-CONTRASTIVE-20261209-v1"
N = 30
GENERATOR = "qwen3.8-flash"
JUDGE = "gpt-4o-2024-11-20"
SYSTEM_ARMS = ("Q-DEPLOY", "O-FULL", "O-EMPTY")
ARMS = (*SYSTEM_ARMS, "Q-FULL", "Q-WITHDRAW")
HISTORICAL = Path("reports/qamc_contextual_match_v2_20261112")
EXAMPLES = {"148+real_estate_developer", "193+research_mathematician"}


def encode(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()


def digest(value):
    return sha256(encode(value)).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def write(path, value):
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_bytes(encode(value) + b"\n")
    tmp.replace(path)


def immutable(path, value):
    if path.exists():
        if read(path) != value:
            raise ValueError(f"Frozen file changed: {path.name}")
    else:
        write(path, value)


def git(repo, *args):
    return subprocess.run(["git", "-C", str(repo), *args], check=True, text=True,
                          capture_output=True).stdout.strip()


def check_runtime(public_checkout):
    git(public_checkout, "diff", "--exit-code", GIT_RUNTIME, "--",
        "qamc/implementation/src", "qamc/implementation/proposals",
        "qamc/implementation/reports/qamc_contextual_match_v2_20261112",
        ":(exclude)qamc/implementation/reports/qamc_contextual_match_v2_20261112/cupid_external_transfer_v1")


def author_assets(author):
    if git(author, "rev-parse", "HEAD") != AUTHOR_COMMIT or git(author, "status", "--porcelain", "-uno"):
        raise ValueError("Unexpected author release checkout")
    folder = author / "prompts/evaluation"
    generator = yaml.safe_load((folder / "response_generator.yaml").read_bytes())
    judge = yaml.safe_load((folder / "response_judger.yaml").read_bytes())
    formatter = run_path(str(author / "utils/formatting.py"))["format_interaction_log"]
    return generator, judge, formatter


def group(persona):
    return digest(["CUPID", persona])


def exposure_roster(research):
    archive = research / HISTORICAL
    feedback = read(archive / "cupid_feedback_v1/ALLOCATION.json")
    changing = read(archive / "cupid_identifiability_v1/ALLOCATION.json")
    old = set(feedback["excluded_group_hashes"])
    old.update(item["group"] for item in feedback["new_groups"])
    old.update(changing["groups"])
    if len(old) != 23:
        raise ValueError("The checked research exposure inventory no longer matches")
    return old


def check_release(dataset):
    if sha256(dataset.read_bytes()).hexdigest() != DATA_SHA:
        raise ValueError("CUPID release digest changed")


def input_rows(dataset, persona_ids):
    return parquet.read_table(
        dataset, columns=["persona_id", "instance_type", "current_request", "prior_interactions"],
        filters=[("persona_id", "in", sorted(persona_ids))],
    ).to_pylist()


def dialogue_only(row):
    sessions = [
        {"dialogue": [{"role": turn["role"], "content": turn["content"]}
                      for turn in prior["dialogue"]]}
        for prior in row["prior_interactions"]
    ]
    if len(sessions) != 8 or any(not session["dialogue"] for session in sessions):
        raise ValueError("Invalid eight-session author input")
    for session in sessions:
        for turn in session["dialogue"]:
            if turn["role"] not in {"user", "assistant"} or not isinstance(turn["content"], str):
                raise ValueError("Unexpected speaker or dialogue field")
    return sessions


def fingerprints(row, sessions):
    query = " ".join(row["current_request"].casefold().split())
    return digest(query), digest(sessions)


def serialize_sources(sessions, formatter):
    sources = []
    for number, session in enumerate(sessions):
        line = formatter([session])
        start, end = "### Session 1\n\n", "\n\n---"
        if not line.startswith(start) or not line.endswith(end):
            raise ValueError("Unexpected one-session author format")
        sources.append({"memory_id": f"M{number}", "text": line[len(start):-len(end)]})
    stitched = "\n\n---\n\n".join(
        f"### Session {i}\n\n{source['text']}" for i, source in enumerate(sources, 1)
    ) + "\n\n---"
    if stitched != formatter(sessions):
        raise ValueError("Source records do not reconstruct the author's log")
    return sources


def enroll(dataset, research, formatter):
    check_release(dataset)
    meta = parquet.read_table(dataset, columns=["persona_id", "instance_type"]).to_pylist()
    if Counter(row["instance_type"] for row in meta) != dict.fromkeys(
        ("consistent", "changing", "contrastive"), 252
    ):
        raise ValueError("Unexpected release strata")
    all_ids = {row["persona_id"] for row in meta}
    old = exposure_roster(research)
    masked = {persona for persona in all_ids if group(persona) in old or persona in EXAMPLES}
    if len(all_ids) != 252 or len({group(p) for p in masked} & old) != 23:
        raise ValueError("Exposure groups do not join to the pinned release")
    candidates = [row["persona_id"] for row in meta
                  if row["instance_type"] == "contrastive" and row["persona_id"] not in masked]
    if len(candidates) != len(set(candidates)):
        raise ValueError("Duplicate Contrastive personas")
    history_digests, query_digests = set(), set()
    for exposed in input_rows(dataset, masked):
        q, h = fingerprints(exposed, dialogue_only(exposed))
        query_digests.add(q)
        history_digests.add(h)
    eligible = {
        row["persona_id"]: row for row in input_rows(dataset, set(candidates))
        if row["instance_type"] == "contrastive"
    }
    cases, excluded_digest = {}, 0
    for persona in sorted(candidates, key=lambda value: digest([SEED, value])):
        row = eligible[persona]
        sessions = dialogue_only(row)
        q, h = fingerprints(row, sessions)
        if q in query_digests or h in history_digests:
            excluded_digest += 1
            continue
        query_digests.add(q)
        history_digests.add(h)
        uid = group(persona)
        cases[uid] = {
            "task": {"query": row["current_request"], "current_context": "", "facts": []},
            "sources": serialize_sources(sessions, formatter),
            "author_log": formatter(sessions),
        }
        if len(cases) == N:
            break
    if len(cases) != N:
        raise ValueError("Insufficient eligible persona groups")
    return cases, {
        "exposed_groups": len(old), "excluded_groups_including_examples": len(masked),
        "metadata_pool": len(candidates), "exact_duplicate_exclusions_before_cutoff": excluded_digest,
    }


def scoring_references(dataset, uids):
    check_release(dataset)
    meta = parquet.read_table(dataset, columns=["persona_id"]).to_pylist()
    selected = sorted({r["persona_id"] for r in meta if group(r["persona_id"]) in uids})
    rows = parquet.read_table(
        dataset, columns=["persona_id", "instance_type", "current_contextual_preference",
                          "current_checklist", "prior_interactions"],
        filters=[("persona_id", "in", selected), ("instance_type", "=", "contrastive")],
    ).to_pylist()
    refs = {
        group(row["persona_id"]): {
            "preference": row["current_contextual_preference"],
            "checklist": row["current_checklist"],
            "historical_preferences": [
                {k: prior[k] for k in ("context_factor", "contextual_preference")}
                for prior in row["prior_interactions"]
            ],
        } for row in rows
    }
    if set(refs) != set(uids):
        raise ValueError("References do not match enrollment")
    return refs


def wire(model, system, user, cap=8192):
    return {
        "model": model, "temperature": 0, "max_tokens": cap, "stream": True,
        "stream_options": {"include_usage": True},
        "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
    }


def native_grade(answer):
    scores = re.split(r"(?m)^### (?:\*\*)?Evaluation Score(?:\*\*)?\s*$", answer)
    if len(scores) == 2 and (match := re.fullmatch(r"\s*(10|[1-9])\s*", scores[1])):
        return int(match[1])
    return None
