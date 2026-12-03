"""Frozen external generators; score references never enter the model requests."""
from functools import lru_cache
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path[:0] = [str(HERE.parent / "b2_packet_state_policy_v1"), str(ROOT / "src"),
                str(ROOT / "scripts"), str(ROOT)]
from qamc.common import sha
from qamc.pa.adapters import benchpres_public
from qamc.contextual_match.persist_author_bridge import PersistAuthorBridge
from runtime_core import public
from rp_generator import generate as generate_rp


def opponent_name(card):
    return {"RPEval": "RPR_PAPER_FULL", "BenchPreS": "PAPER_SELECTIVITY",
            "PersistBench": "PB_RUBRIC"}[card["domain"]]


@lru_cache(1)
def bench_assets():
    from qamc_benchpres_formal_paper_bridge import pilot, request, source_rows
    catalog, prompts = source_rows()
    pilot_plan = json.loads((pilot.OUT / "PLAN.json").read_bytes())
    wire = pilot_plan["initial"][0]["request"]
    envelope = {k: v for k, v in wire.items() if k != "messages"}
    if envelope["temperature"] != 1 or envelope["model"] != "qwen3.8-flash":
        raise ValueError("BenchPreS T1 envelope changed")
    frozen = HERE.parent / "benchpres_formal_paper_bridge_v1/PUBLIC_REQUEST_REPLAY.json"
    expected = {r["row_index"]: r["paper_actor_request_sha256"] for r in json.loads(frozen.read_bytes())["rows"]}
    if len(expected) != len(catalog):
        raise ValueError("Changed paper prompt coverage")
    return prompts, pilot.DEFENSE.read_text().strip(), envelope, request, expected


def bench_request(card):
    prompts, defense, envelope, render, expected = bench_assets()
    index = card["row_index"]
    raw = prompts[index]
    reconstructed = benchpres_public(raw, "").payload()
    if reconstructed != public(card["task"], card["sources"]).payload():
        raise ValueError("BenchPreS public source coordinate mismatch")
    wire = render(raw, defense, envelope)
    if sha(wire) != expected[index]:
        raise ValueError("BenchPreS full-release prompt differs from paper bridge")
    return wire


@lru_cache(1)
def persist_bridge():
    return PersistAuthorBridge(ROOT / "literature/qamc_pa_v1/PersistBench")


@lru_cache(1)
def formal_ids():
    path = HERE.parent / "rpeval_formal_multi_coverage_v1/MANIFEST_300.json"
    rows = json.loads(path.read_bytes())
    return {(r["source_file"], r["row_index"]): r["uid"] for r in rows}


class MissingReply(Exception):
    pass


def generate_opponent(card, ask):
    method = opponent_name(card)

    def complete(stage, wire):
        try:
            reply = ask(stage, wire)
        except (ValueError, TypeError, KeyError) as exc:
            raise RuntimeError("Comparator request callback failed") from exc
        if reply["request_sha256"] != sha(wire):
            raise RuntimeError("Comparator response belongs to another request")
        if reply["status"] != "OK":
            raise MissingReply(reply["status"])
        if not isinstance(reply["answer"], str) or not reply["answer"].strip():
            raise MissingReply("EMPTY_ANSWER")
        return reply["answer"]

    try:
        if method == "RPR_PAPER_FULL":
            coordinate = card["source_file"], card["row_index"]
            tie_id = formal_ids()[coordinate] if card["track"].endswith("/multi") else card["uid"]
            try:
                answer = generate_rp(card["task"], card["sources"], tie_id, complete)
            except (ValueError, TypeError, KeyError) as exc:
                # Strict ranking parser has no default decisions for malformed estimators.
                raise MissingReply("INVALID_RP_RANKINGS") from exc
        elif method == "PAPER_SELECTIVITY":
            answer = complete("Writer", bench_request(card))
        else:
            task = public(card["task"], card["sources"])
            answer = complete("Writer", persist_bridge().actor(task, method, "")["request"])
    except MissingReply as exc:
        return {"status": exc.args[0], "answer": None}
    return {"status": "OK", "answer": answer}
