"""Restart both GEPA arms with noncolliding source IDs and exact receipt reuse."""

import argparse
from collections import Counter
from itertools import combinations
import json
from pathlib import Path

import gepa
from gepa.strategies.proposal_sampling import IndependentSampling
from gepa.utils.stop_condition import MaxCandidateProposalsStopper

import evolution_runner as core
import promotion

OLD_RUN, OLD_PRIVATE = core.RUN, core.PRIVATE
RUN = OLD_RUN.with_name("native_contract_evolution_v2")
PRIVATE = RUN / "private"


class RootLoader:
    """The same root always has the same cache key, across all partitions."""

    def __init__(self, cards):
        self.ids = tuple(card["uid"] for card in cards)
        self.known = frozenset(self.ids)
        if len(self.ids) != len(self.known):
            raise ValueError("duplicate source root")

    def all_ids(self):
        return self.ids

    def fetch(self, ids):
        if not self.known.issuperset(ids):
            raise ValueError("unknown source root")
        return list(ids)

    def __len__(self):
        return len(self.ids)


def pin_plan():
    plan = core.READ(OLD_PRIVATE / "FROZEN.json")
    if core.prepare() != plan:
        raise ValueError("original frozen benchmark inputs or scorer changed")
    loaders = {split: RootLoader(cards) for split, cards in plan["splits"].items()}
    if any(a.known & b.known for a, b in combinations(loaders.values(), 2)):
        raise ValueError("optimizer partitions share source IDs")
    identity = {
        "original_plan_sha256": core.sha(plan), "recovery_code_sha256": core.sha(Path(__file__).read_bytes()),
        "cache_keys": "QAMC root IDs, unique across train, frontier and promotion",
        "preserved": "same model, source splits, inputs, objective, proposal budget, optimizer, sampling and both evaluation frames",
        "sizes": {split: len(loader) for split, loader in loaders.items()},
        "prior_rankings_used": False,
    }
    PRIVATE.mkdir(parents=True, exist_ok=True, mode=0o700)
    core.PROBE.freeze(PRIVATE / "CACHE_RECOVERY.json", identity)
    return plan, loaders, identity


def archive_catalog(service):
    """Verify all old physical receipts, including failed calls, before using them."""
    out = {}
    for mode in ("BASE", "TRACE", "SCORE"):
        for path in sorted((OLD_RUN / mode).glob("*/visible/*/record.json")):
            receipt = core.READ(path)
            digest = receipt["request_sha256"]
            if (receipt["reference_config_sha256"] != service
                    or core.sha(core.READ(path.with_name("request.json"))) != digest):
                raise ValueError("old physical receipt cannot bind to request and service")
            status, answer = receipt["status"], None
            if status == "OK":
                answer = core.READ(path.with_name("response.json"))["answer"]
                if not answer:
                    raise ValueError("successful old receipt has no answer")
            elif status == "PENDING_DELIVERY_UNKNOWN":
                status = "OLD_DELIVERY_UNKNOWN"
            record = {"status": status, "answer": answer, "request_sha256": digest,
                      "origin": "EXACT_PRE_CACHE_FIX_RECEIPT"}
            if digest not in out or out[digest]["status"] != "OK":
                out[digest] = record
    return out


class RecoveredExecutor(core.Executor):
    def __init__(self, plan, mode, archive):
        super().__init__(plan, mode)
        self.archive = archive
        self.reuse = Counter()

    def stage(self, tag, wires):
        recovered, new = {}, {}
        for key, wire in wires.items():
            record = self.archive.get(core.sha(wire))
            if record is None:
                new[key] = wire
            else:
                recovered[key] = record
                self.reuse[tag, record["status"]] += 1
        return recovered | super().stage(tag, new)


def seed_cells(plan, executor):
    cells = {}
    for rows in plan["splits"].values():
        for card in rows:
            uid = card["uid"]
            source = OLD_PRIVATE / "BASE" / "cells" / core.SEED_HASH / f"{core.sha(uid)}.json"
            if not source.is_file():
                continue
            row = core.READ(source)
            if row["uid"] != uid:
                raise ValueError("the original seed cell does not bind to its root")
            cells[uid] = row
            target, prior = executor.stored(core.SEED_HASH, uid)
            target.parent.mkdir(exist_ok=True)
            if prior is None:
                core.PROBE.freeze(target, row)
            elif prior != row:
                raise ValueError("corrected seed differs from the archived seed")
    return cells


def optimize(plan, loaders, mode, archive):
    base = RecoveredExecutor(plan, "BASE", archive)
    with core.PROBE.runner_lock(base.journal / "runner.lock"):
        seed = seed_cells(plan, base)
    ex = RecoveredExecutor(plan, mode, archive)
    if any(uid not in seed for split in ("train", "frontier") for uid in loaders[split].all_ids()):
        raise ValueError("complete the common seed before optimization")
    result_path = ex.out / "GEPA_RESULT.json"
    if result_path.is_file():
        return core.READ(result_path)
    with core.PROBE.runner_lock(ex.journal / "runner.lock"):
        result = gepa.optimize({"execution": core.SEED}, trainset=loaders["train"], valset=loaders["frontier"],
                               adapter=core.Adapter(ex, seed), reflection_minibatch_size=6,
                               candidate_selection_strategy="pareto", sampling_strategy=IndependentSampling(3),
                               skip_perfect_score=False, max_metric_calls=core.EVAL_CAP,
                               stop_callbacks=MaxCandidateProposalsStopper(4), run_dir=str(ex.out / "engine"),
                               cache_evaluation=True, display_progress_bar=False, raise_on_exception=True, seed=275)
        report = {"candidates": result.candidates, "frontier_scores": result.val_aggregate_scores,
                  "best_index": result.best_idx, "metrics": result.total_metric_calls,
                  "allocated_proposals": len(list((ex.out / "proposals").glob("*.json"))),
                  "physical_requests_this_process": len(ex.ledger),
                  "prior_receipt_reuse": {f"{k}/{s}": n for (k, s), n in ex.reuse.items()}}
        for candidate in result.candidates[1:]:
            key = core.sha(candidate["execution"])
            if any(ex.stored(key, uid)[1] is None for uid in loaders["frontier"].all_ids()):
                raise ValueError("admitted candidate lacks an exact row for a validation root")
        core.PROBE.freeze(result_path, report)
        return report


def evaluate_winners(plan, archive):
    # The inherited promotion code receives only corrected result files and its usual artifacts.
    promotion.PRIVATE = PRIVATE
    promotion.Executor = lambda bound_plan, mode: RecoveredExecutor(bound_plan, mode, archive)
    promotion.prepare = lambda: plan
    core.PROBE.freeze(PRIVATE / "FROZEN.json", plan)
    return promotion.run()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("freeze", "trace", "score", "promote"))
    args = parser.parse_args()
    plan, loaders, identity = pin_plan()
    if args.action == "freeze":
        result = identity
    else:
        # The legacy worker is gracefully stopped before dispatching either corrected arm.
        archive = archive_catalog(plan["service"])
        core.RUN, core.PRIVATE = RUN, PRIVATE
        result = (evaluate_winners(plan, archive) if args.action == "promote"
                  else optimize(plan, loaders, args.action.upper(), archive))
    print(json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
