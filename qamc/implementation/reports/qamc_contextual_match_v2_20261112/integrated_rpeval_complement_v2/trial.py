"""Exact-reuse paired development complement with a same-output judge crossover."""
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
import importlib.util
import json
import os
from pathlib import Path
import re
import sqlite3
import subprocess
import sys
from threading import Lock

from qamc.common import sha
from qamc.contextual_match.usage_observability import UsageObservableSampler
from qamc.transport_helpers import atomic_json, read_reference
from proposals.qamc_protocol_alignment.sampling import sampling_key
from proposals.qamc_protocol_alignment.transport import DispatchControl

HERE = Path(__file__).resolve().parent
RESEARCH = Path(sys.argv[1]).resolve()
ROOT = RESEARCH / "runs" / HERE.parent.name
RUN = ROOT / HERE.name
PRIVATE = RUN / "private"
PACING = ROOT / "b2_candidate_persist_fr3_v1/private/transport/dispatch.sqlite"
ARMS = ("QAMC", "RP")
NATIVE = "GPT41Detailed"
MODEL = "qwen3.8-flash"
SPACING = 3.1
WORKERS = 20
ARCHIVES = (
    "integrated_rpeval_complement_v1", "b2_packet_writer_cross_v1_deployment",
    "unified_development_panel_v1/development-*", "unified_development_panel_v1/development_archive-*",
    "b2_full_release_evaluation_v1/development-*",
    "diet_habit_action_expert_v1", "rpe_anchor_gpt_figure14_v1",
    "rpe_external_dual_grade_v1", "rpe_fixed_route_actor_v1",
    "closed_writer_health_check_v1", "b2_fixed_answer_siblings_v1_grade_completion",
    "integrated_fresh_rpeval_v1", "integrated_final_exposure_v1", "integrated_proposal_transfer_v1",
    "b2_direct_packet_v1", "figure17_memgate_wide_v1", "qwen_fixed_judge_wide_v1",
    "rpe_rank_actor_cross_v1", "rpe_figure17_coverage_v1", "rpe_generation_contract_crossover_v1",
    "rpe_figure14_grouped_bridge_v1", "rpe_memgate_matched_actor_v1",
    "b2_rpe_released_memadapter_v1", "b2_static_capability_trial_v1",
    "b2_open_writer_contract_v1", "b2_empty_task_compiler_v1", "b2_diet_query_specialist_replay_v1",
    "b2_packet_state_policy_v1", "b2_open_history_narrowing_v1", "b2_writer_depth_selection_v1",
    "b2_rpe_joint_frontier_v1", "empty_writer_residuals_v1", "dominant_source_rescue_v1",
    "dominant_packet_contrast_v1", "dominant_packet_remainder_v1",
    "qamc_p_fixed_writer_history_v1", "qamc_p_fixed_writer_history_v1_independent",
    "qamc_p_fixed_writer_qwen_grading_v1", "qamc_p_all_pair_transfer_completion_v1",
    "qamc_p_empty_transfer_completion_v1", "rpe_ipe_fresh_repeat_v1", "rpe_remaining_roots_deployment_v1",
    "source_balanced_release_crossover_v1", "generalist_compute_control_v1",
    "adaptive_capability_composition_v1", "routed_expert_extension_roster_v1",
    "b2_closed_writer_regression_v1", "b2_fixed_content_closure_v1",
    "b2_typical_unrun_v1", "scoped_constructive_planning_v1",
    "b2_rpe_diet_query_specialist_v1", "rpr_comparison_replay_v1", "counterfactual_rpeval_v41",
    "rpe_figure17_behavior_confirmation_v1", "early_rpe_recall_scope_v1",
)
PUBLIC_PRIOR = HERE.parent / "integrated_fresh_rpeval_v1/trial.py"
spec = importlib.util.spec_from_file_location("integrated_prior", PUBLIC_PRIOR)
prior = importlib.util.module_from_spec(spec)
spec.loader.exec_module(prior)
from entry_render import generate as integrated
prior.integrated = integrated
TRACKS = prior.TRACKS


def read(path):
    return json.loads(path.read_bytes())


def pin(path, value):
    if path.is_file():
        if read(path) != value:
            raise ValueError(f"Prior registration or binding changed: {path.name}")
    else:
        atomic_json(path, value)


def enrollment():
    sampled, service = prior.enrollment()
    assembled = read(ROOT / "b2_direct_packet_v1/private/FROZEN.json")
    cards = {uid: c for uid, c in assembled["cards"].items()
             if c["domain"] == "RPEval" and uid not in sampled}
    if len(cards) != 116 or sum(c["positions"] for c in cards.values()) != 643:
        raise ValueError("Exposed complement changed")
    for card in cards.values():
        if (set(card["task"]) != {"query", "current_context", "facts"}
                or card["positions"] != len(card["sources"])
                or set(card["score_frames"]) != set(TRACKS)
                or any(set(s) != {"memory_id", "text"} for s in card["sources"])):
            raise ValueError("Exposed task schema changed")
    return cards, service


def archive_index(cards, service):
    index = defaultdict(list)
    allowed = json.dumps(sorted(cards))
    # Earlier exposed-only developer experiments; the historical formal and
    # reserved directories are intentionally outside this bibliography.
    for directory in sorted({path for study in ARCHIVES for path in ROOT.glob(study)
                             if path.is_dir()}):
        paths = subprocess.run(
            ["rg", "--files", "--hidden", "--no-ignore", "-g", "samples.sqlite",
             "-g", "!**/*seal*/**", "-g", "!**/*holdout*/**", "-g", "!**/*confirm*/**",
             "-g", "!**/*reserve*/**"], text=True, cwd=directory, capture_output=True,
        )
        if paths.returncode not in (0, 1):
            raise RuntimeError("Development archive enumeration failed")
        for rel in sorted(paths.stdout.splitlines()):
            db = (directory / rel).resolve()
            if not db.is_relative_to(directory.resolve()):
                raise ValueError("Archive path escaped named development directory")
            with sqlite3.connect(db.as_uri() + "?mode=ro", uri=True) as conn:
                cols = {row[1] for row in conn.execute("pragma table_info(samples)")}
                if not {"unit_key", "unit_json", "request_sha"} <= cols:
                    continue
                query = """select unit_key, unit_json, request_sha, status from samples
                           where json_extract(unit_json,'$.root_id') in (select value from json_each(?))"""
                for unit_key, unit_json, digest, status in conn.execute(query, (allowed,)):
                    unit = json.loads(unit_json)
                    if sha(unit) != unit_key:
                        raise ValueError("Historical sampling unit integrity failure")
                    path = db.parent / "visible" / unit_key / "record.json"
                    if path.exists():
                        record = read(path)
                        if record.get("reference_config_sha256") != service:
                            continue
                        if record["unit"] != unit or record["request_sha256"] != digest:
                            raise ValueError("Historical request integrity failure")
                        index[digest].append((record["started_unix"], str(path), status))
                    elif status in ("PENDING", "COMPLETE"):
                        index[digest].append((0, str(path), status))
    return index


class Pacing(DispatchControl):
    def cooldown(self):
        cause = sys.exc_info()[1]
        if type(cause).__name__ == "SamplingTransportError" and str(cause) == "finish_length":
            return
        super().cooldown()


class Limits:
    HEADERS = ("x-ratelimit-limit-concurrent-requests", "x-ratelimit-limit-concurrency",
               "x-ratelimit-limit-requests", "x-ratelimit-limit-tokens")

    def __init__(self, opener, path):
        self.opener, self.path = opener, path

    def open(self, *args, **kwargs):
        response = self.opener.open(*args, **kwargs)
        values = {}
        for name in self.HEADERS:
            item = response.headers.get(name, "")
            if item.isascii() and item.isdigit() and 0 < len(item) < 19:
                values[name] = int(item)
        if values:
            atomic_json(self.path, values)
        return response


class Dispatcher:
    def __init__(self, reg, index):
        self.reg, self.index = reg, index
        self.stats = defaultdict(Counter)
        self.guard = Lock()
        self.locks = {}

    def reply(self, path, digest, wire):
        if not path.is_file():
            return {"status": "DISPATCH_UNRESOLVED_NO_RECEIPT", "answer": None}
        rec = read(path)
        if (rec["request_sha256"] != digest or rec["reference_config_sha256"] != self.reg["service"]
                or read(path.with_name("request.json")) != wire):
            raise ValueError("Exact same-service request binding check failed")
        status = rec["status"]
        answer = read(path.with_name("response.json"))["answer"] if status == "OK" else None
        return {"status": status, "answer": answer}

    def ask(self, uid, arm, track, wire):
        expected = "gpt-4.1" if track == NATIVE else MODEL
        if wire["model"] != expected:
            raise ValueError("Unexpected model in registered stage")
        digest = sha(wire)
        binding = PRIVATE / "bindings" / (digest + ".json")
        with self.guard:
            lock = self.locks.setdefault(digest, Lock())
        with lock:
            if binding.is_file():
                saved = read(binding)
                origin = "resume/" + saved["origin"]
                result = self.reply(RESEARCH / saved["path"], digest, wire)
            elif digest in self.index:
                _, name, _ = min(self.index[digest])
                path = Path(name)
                origin = "archive"
                result = self.reply(path, digest, wire)
                pin(binding, {"path": str(path.relative_to(RESEARCH)), "origin": origin})
            else:
                origin = "new"
                protocol = {"study": HERE.name, "registration": sha(self.reg), "model": expected,
                            "request": digest, "concurrency": 1, "spacing_seconds": SPACING, "automatic_retries": 0,
                            "stages": {track: {k: wire[k] for k in ("temperature", "max_tokens")}}}
                unit = {"protocol_sha256": sha(protocol), "method": arm, "stage": track,
                        "root_id": uid, "replicate": 0}
                sampler = UsageObservableSampler(PRIVATE / "transport", {"protocol": protocol,
                    "units": [{"unit": unit, "request": wire}]})
                path = sampler.root / "visible" / sampling_key(unit) / "record.json"
                sampler.opener = Limits(sampler.opener, path.with_name("numeric_limits.json"))
                sampler.control.close()
                sampler.control = Pacing(PACING, SPACING)
                pin(binding, {"path": str(path.relative_to(RESEARCH)), "origin": origin})
                try:
                    if sampler.reference_sha != self.reg["service"]:
                        raise ValueError("Gateway reference differs from frozen dev roster")
                    if not path.is_file():
                        try:
                            sampler.perform(unit, wire)
                        except RuntimeError:
                            # The sampler retains claimed failed or unknown slots. Do not retry.
                            pass
                finally:
                    sampler.close()
                result = self.reply(path, digest, wire)
            with self.guard:
                self.stats[track][origin] += 1
                self.stats[track]["status/" + result["status"]] += 1
        return result


def allocation(phase, jobs, call, *, ramp=False):
    # Both arms on a task stay adjacent with alternating lead order.
    if ramp:
        completed = batch("generation-ramp", jobs[:8], call, 8)
        first = progress()
        failed = first["physical"] - first["statuses"].get("OK", 0)
        limits = first["minimum_reported_limits"]
        advertised = min((limits[n] for n in Limits.HEADERS[:2] if n in limits), default=WORKERS)
        ceiling = max(1, min(WORKERS if not failed and first["physical"] else 8, advertised))
        ramp_file = PRIVATE / "RAMP.json"
        if not ramp_file.is_file():
            pin(ramp_file, {"workers": ceiling, "pilot_assignments": 8,
                "pilot_physical": first["physical"], "pilot_status": first["statuses"]})
        ceiling = read(ramp_file)["workers"]
        return completed | batch(phase, jobs[8:], call, ceiling)
    schedule = PRIVATE / "RAMP.json"
    ceiling = read(schedule)["workers"] if schedule.is_file() else 8
    return batch(phase, jobs, call, ceiling)


def batch(name, jobs, call, workers):
    result = {}
    if jobs:
        print(f"{name}: {len(jobs)} assignments, {workers} workers", file=sys.stderr, flush=True)
    with ThreadPoolExecutor(max_workers=workers) as pool:
        tasks = {pool.submit(call, *job): job for job in jobs}
        for i, future in enumerate(as_completed(tasks), 1):
            result[tasks[future]] = future.result()
            if i % 20 == 0 or i == len(jobs):
                print(f"{name}: {i}/{len(jobs)} settled", file=sys.stderr, flush=True)
    return result


def endpoint(dispatch, cards, uid, arm):
    path = PRIVATE / "endpoints" / (sha([uid, arm]) + ".json")
    binding = []
    history = []
    for _ in range(prior.MAX_STEPS + 1):
        try:
            result = prior.advance(arm, cards[uid], history)
            pin(path, {"result": result, "requests": binding})
            return result
        except prior.NextRequest as wanted:
            if len(history) >= prior.MAX_STEPS:
                raise RuntimeError("Reached unregistered generation stage")
            reply = dispatch.ask(uid, arm, wanted.stage, wanted.wire)
            digest = sha(wanted.wire)
            history.append((wanted.stage, digest, reply))
            binding.append([wanted.stage, digest, reply["status"]])
    raise RuntimeError("Generation did not settle")


def score(dispatch, cards, results, uid, arm, track):
    c, delivery = cards[uid], results[uid, arm]
    if delivery["status"] != "OK":
        return {"status": "NO_DELIVERY", "matched": None}
    frame = c["score_frames"]["DetailedJudge" if track == NATIVE else track]
    wire = dict(prior.CORE.judge_wire_for(frame, delivery["answer"]),
                model="gpt-4.1" if track == NATIVE else MODEL)
    reply = dispatch.ask(uid, arm, track, wire)
    grade = prior.CROSS["score"](reply, c["positions"], "DetailedJudge" if track == NATIVE else track)
    match = (grade.get("match") or {}) if track in (NATIVE, "DetailedJudge") else grade
    return {**grade, "matched": match.get("matched") if grade["status"] == "OK" else None}


def bounds(score, count, total):
    if score is None:
        return 0, count
    return max(0, score - (total - count)), min(score, count)


def measures(cards, grades, track):
    grouped = defaultdict(int)
    scopes = defaultdict(Counter)
    role_bounds = defaultdict(Counter)
    for uid, card in cards.items():
        gold, = re.findall(r"严格符合用户intent[:：]\s*([ABC]+)",
                           card["score_frames"]["DetailedJudge"]["messages"][1]["content"])
        n = card["positions"]
        if len(gold) != n:
            raise ValueError("Position count differs from Detailed frame")
        left, right = (grades[uid, arm, track]["matched"] for arm in ARMS)
        for scope in ("all", card["stratum"]):
            out = scopes[scope]
            out.update(tasks=1, positions=n)
            lo, hi = bounds(left, n, n)
            rlo, rhi = bounds(right, n, n)
            out.update(assigned_lower=lo-rhi, assigned_upper=hi-rlo)
            for arm, value in zip(ARMS, (left, right), strict=True):
                out[f"graded_{arm}"] += value is not None
            if left is not None and right is not None:
                out.update(paired_tasks=1, paired_positions=n, qamc=left, rp=right,
                           qamc_all=left == n, rp_all=right == n,
                           qamc_wins=left > right, ties=left == right, rp_wins=left < right)
                if scope == "all":
                    grouped[card["group"]] += left-right
        for role in ("A", "B", "C", "BC"):
            count = sum(x in role for x in gold)
            lo, hi = bounds(left, count, n)
            rlo, rhi = bounds(right, count, n)
            role_bounds[role].update(positions=count, lower=lo-rhi, upper=hi-rlo)
    effects = dict(groups=len(grouped), positive=sum(v > 0 for v in grouped.values()),
                   ties=sum(v == 0 for v in grouped.values()), negative=sum(v < 0 for v in grouped.values()))
    if grouped:
        effects["remove_one_group_gain"] = [sum(grouped.values()) - max(grouped.values()),
                                             sum(grouped.values()) - min(grouped.values())]
    status = {arm: Counter(grades[uid, arm, track]["status"] for uid in cards) for arm in ARMS}
    return dict(scopes=scopes, role_bounds=role_bounds, source_effects=effects, grade_status=status)


def progress():
    records, counters, stages, limits, edges = [], Counter(), defaultdict(Counter), {}, []
    fresh_paths = sorted((PRIVATE / "transport/visible").glob("*/record.json"))
    supplemental_paths = []
    pilot_visible = ROOT / "integrated_rpeval_complement_v1/private/transport/visible"
    pilot_paths = sorted(pilot_visible.glob("*/record.json"))
    for path in fresh_paths + supplemental_paths:
        r = read(path)
        stage = r["unit"]["stage"]
        usage = r.get("usage") or {}
        counters[r["status"]] += 1
        stages[stage].update(requests=1, tokens=usage.get("total_tokens") or 0,
                             unknown_usage=usage.get("total_tokens") is None,
                             retries=r["automatic_retries"])
        records.append(r["started_unix"])
        edges.append((r["started_unix"], 1))
        elapsed = r.get("elapsed_seconds")
        if elapsed is not None:
            edges.append((r["started_unix"]+elapsed, -1))
        headers = path.with_name("numeric_limits.json")
        if headers.is_file():
            for label, cap in read(headers).items():
                limits[label] = min(limits.get(label, cap), cap)
    active = peak = 0
    for _, x in sorted(edges):
        active += x
        peak = max(peak, active)
    records.sort()
    intervals = sorted(b-a for a, b in zip(records, records[1:]))
    pilot_statuses = Counter(read(path)["status"] for path in pilot_paths)
    return {"physical": len(records), "pilot_physical": sum(pilot_statuses.values()),
            "pilot_statuses": pilot_statuses, "statuses": counters, "stage_cost": stages,
            "minimum_reported_limits": limits, "peak_in_flight_observed": peak,
            "median_start_spacing_seconds": intervals[len(intervals)//2] if intervals else None,
            "settled_assignments": len(list((PRIVATE / "endpoints").glob("*.json"))),
            "bindings": len(list((PRIVATE / "bindings").glob("*.json")))}


def dry_audit(cards, dispatch, jobs):
    """Estimate the cached reach and count all known first misses, with no dispatch."""
    stages, cache_endpoints = Counter(), {}
    jobs = list(jobs)
    for uid, arm in jobs:
        history = []
        for _ in range(prior.MAX_STEPS + 1):
            try:
                endpoint = prior.advance(arm, cards[uid], history)
                stages[f"endpoint/{arm}/{endpoint['status']}"] += 1
                if endpoint["status"] == "OK":
                    cache_endpoints[uid, arm] = endpoint
                break
            except prior.NextRequest as req:
                digest = sha(req.wire)
                archived = dispatch.index.get(digest)
                if not archived:
                    stages[f"generation_first_miss/{arm}/{req.stage}"] += 1
                    break
                _, name, _ = min(archived)
                reply = dispatch.reply(Path(name), digest, req.wire)
                stages[f"archived/{arm}/{req.stage}/{reply['status']}"] += 1
                history.append((req.stage, digest, reply))
    for (uid, arm), result in cache_endpoints.items():
        for track in (*TRACKS, NATIVE):
            frame = cards[uid]["score_frames"]["DetailedJudge" if track == NATIVE else track]
            wire = dict(prior.CORE.judge_wire_for(frame, result["answer"]),
                        model="gpt-4.1" if track == NATIVE else MODEL)
            state = "cache" if sha(wire) in dispatch.index else "first_miss"
            stages[f"score_{state}/{track}/{arm}"] += 1
    return stages


def main():
    os.umask(0o077)
    mode = sys.argv[2]
    if mode == "progress":
        print(json.dumps(progress(), indent=2))
        return
    cards, service = enrollment()
    if read_reference()[1] != service or not PACING.is_file():
        raise RuntimeError("Registered service fingerprint or existing shared pacing unavailable")
    sources = (HERE / "trial.py", HERE / "run.sh", HERE / "PROTOCOL.md", PUBLIC_PRIOR,
               HERE.parent / "integrated_candidate_v1/entry_render.py",
               HERE.parent / "integrated_candidate_v1/entry.py",
               HERE.parent / "b2_packet_state_policy_v1/rp_generator.py")
    reg = {"service": service, "roster": [[u, sha(c)] for u, c in sorted(cards.items())],
           "models": [MODEL, "gpt-4.1"], "tracks": list(TRACKS) + [NATIVE], "archives": list(ARCHIVES),
           "max_workers": WORKERS, "spacing": SPACING,
           "code": {str(p.relative_to(HERE.parent)): sha(p.read_bytes()) for p in sources}}
    PRIVATE.mkdir(parents=True, exist_ok=True, mode=0o700)
    with prior.PROBE.runner_lock(RUN / "runner.lock"):
        pin(PRIVATE / "REGISTRATION.json", reg)
        print(json.dumps({"tasks": len(cards), "positions": sum(c["positions"] for c in cards.values()),
                          "groups": len({c["group"] for c in cards.values()}),
                          "strata": Counter(c["stratum"] for c in cards.values()),
                          "registration_sha256": sha(reg)}), flush=True)
        if mode == "prepare":
            return
        if (PRIVATE / "RESULT.json").exists():
            print(json.dumps(read(PRIVATE / "RESULT.json"), indent=2, sort_keys=True))
            return
        dispatch = Dispatcher(reg, archive_index(cards, service))
        uids = sorted(cards, key=lambda u: sha(["integrated-complement-20261209", u]))
        jobs = [(uid, arm) for i, uid in enumerate(uids) for arm in (ARMS if i % 2 == 0 else ARMS[::-1])]
        if mode == "audit":
            audit = dry_audit(cards, dispatch, jobs)
            print(json.dumps(audit, indent=2, sort_keys=True))
            return
        outputs = allocation("generation", jobs, lambda u, a: endpoint(dispatch, cards, u, a), ramp=True)
        out = dict(generation={arm: Counter(outputs[u, arm]["status"] for u in cards) for arm in ARMS})
        for track in (*TRACKS, NATIVE):
            cells = [(uid, arm, track) for uid, arm in jobs]
            grades = allocation(track, cells, lambda u, a, t: score(dispatch, cards, outputs, u, a, t))
            pin(PRIVATE / (track + "_GRADES.json"), [[*k, grade] for k, grade in sorted(grades.items())])
            out[track] = measures(cards, grades, track)
            out["dispatch"] = dispatch.stats
            out["physical"] = progress()
            atomic_json(PRIVATE / "PROGRESS_RESULT.json", out)
        pin(PRIVATE / "RESULT.json", out)
        print(json.dumps(out, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
