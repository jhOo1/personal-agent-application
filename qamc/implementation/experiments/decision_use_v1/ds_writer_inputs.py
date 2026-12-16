"""Reconstruct both frozen RPEval writer inputs from the original Qwen journals."""
from collections import Counter
from pathlib import Path
from types import SimpleNamespace
from zipfile import ZipFile
import json
import os
import sys


def configure(private):
    prior = private / "persistbench-full-qwen"
    sys.path[:0] = [str(private / "benchpres-full-qwen" / "libs"),
                    str(prior / "gate-libs"), str(prior / "llm-libs")]
    os.environ["TIKTOKEN_CACHE_DIR"] = str(prior / "token-cache")
    return SimpleNamespace(assets=private / "decision_use_v1" / "assets",
                           root=prior, out=private / "decision_use_v1" / "trial")


def read(path):
    return json.loads(path.read_bytes())


def qamc(args, panel):
    import light_grading as lg
    from paired_jobs import FINGERPRINT, local_client
    from support_results import load
    u, sha = lg.old, lg.fill.sha
    cache = local_client(args.out)
    rows, _, routes = lg.summary.recover()
    chosen = {k: v for k, v in load("selected_direct")["rows"].items() if k in panel}
    assert len(chosen) == 42 and all(routes.get(k) != "general" for k in chosen)
    modules = dict(exception=u.second, frontier=u.second.prior, completion=u.completion)
    general = u.run.prepare(args, cache)[0]
    results = {}
    counts = Counter()
    matches = 0

    class Observe:
        def ask(self, slot, stage, wire):
            answer = cache.ask(slot, stage, wire)
            if stage in ("Writer", "Actor"):
                self.writer = (stage, wire, answer)
            return answer

    for item in rows:
        key = item["label"]
        task, history, ref = panel[key]
        if key in chosen:
            route = "light"
            packet = lg.light.profile_pairs.direct_requests(task, history)["direct_decisive"]
            assert sha(packet) == chosen[key]["request"]
            answer = u.retry_writer(cache, lg.light.NAME+"/write/"+key, "Write-exclusion", packet)
            assert sha(answer) == chosen[key]["answer"]
            stage = "Write-exclusion"
            grade = chosen[key]["grade"]
        elif key in general:
            route = "general"
            packet = u.run.policy.request(u.run.Scope(cache, cache), key, task, history,
                                          u.run.policy.Incumbent())
            snapshot = read(args.out / u.run.NAME / (key+".json"))
            assert snapshot["policy"] == FINGERPRINT and snapshot["request"] == sha(packet)
            stage = "Write-exclusion"
            if snapshot["origin"] == "new":
                answer = u.retry_writer(cache, u.run.NAME+"/"+key+"/writer", stage, packet)
            else:
                answer = u.run.ask(u.run.parent.Fresh(cache), key+"/writer", stage, packet)
            assert sha(answer) == snapshot["answer"]
            grade = snapshot["scores"]
        else:
            route = "original"
            assert not item["changed"] and key not in routes
            module = modules[item["wave"]]
            watch = Observe()
            answer, _ = u.run.advice.control(module.Fresh(watch), key, task, history)
            stage, packet, raw = watch.writer
            assert answer == raw
            snapshot = read(args.out / module.NAME / (key+".json"))
            old = snapshot["answers"]
            assert snapshot["policy"] == FINGERPRINT
            assert sha(answer) == (old[0] if isinstance(old, list) else old["v41"])
            grade = item["scores"]["v41"]
        assert packet["model"] == lg.fill.SOURCE and answer.strip()
        assert key not in results
        results[key] = (stage, packet, answer)
        counts[route] += 1
        matches += grade["Macro"]
    assert counts == dict(light=42, general=52, original=506) and matches == 474
    print("QAMC", dict(counts), "original exact", matches, flush=True)
    return results


def des2gen(private, args, roster):
    import des2gen_remaining_results as d
    from paired_jobs import ask, local_client
    fill = d.d.fill
    prior = d.archived(private, roster)
    dest = private / "des2gen-remaining"
    cache = local_client(dest)
    results = {}
    matches = 0
    with ZipFile(private / d.ARCHIVE) as z:
        for key, (view, context, ref) in roster.items():
            split, index = key.rsplit("-", 1)
            archived = key in prior
            if archived:
                rec = json.loads(z.read(f"des2gen_{split.replace('-', '_')}/{index}.json"))
            else:
                rec = read(dest / d.d.NAME / (key+".json"))
            assert rec["task"] == fill.sha(ref) and rec["model"] == fill.ACTIVE
            trace = []
            writers = []

            def request(stage, req, attempt=0):
                cap = 8192 if stage == "Selector" else 16384
                wire = dict(req, max_tokens=cap)
                if stage == "Actor":
                    writers.append(wire)
                if not archived:
                    trace.append([stage, fill.sha(wire)])
                    return ask(cache, f"{d.d.NAME}/{key}/writer/{attempt}", stage, wire)
                slot = f"split-{attempt}"
                for size in (cap, 32768):
                    wire = dict(wire, max_tokens=size)
                    trace.append([stage, attempt, fill.sha(wire)])
                    normalized = {k: v for k, v in wire.items() if k not in ("stream", "stream_options")}
                    normalized["model"] = fill.ACTIVE
                    digest = fill.sha([slot, normalized])
                    for retry in range(4):
                        call = json.loads(z.read(f"calls/{digest}-{retry}.json"))
                        assert call["key"] == digest and call["stage"] == stage
                        assert call["slot"] == slot and call["original_wire"] == fill.sha(wire)
                        if call["answer"]:
                            return call["answer"]
                        if str(call["error"]).startswith("Truncated"):
                            break
                raise ValueError("Missing historical answer")

            answer = d.d.generate(view, context, request)
            assert len(writers) == 1 and fill.sha(answer) == rec["answer_sha256"]
            assert trace == rec["trace"][:len(trace)]
            results[key] = ("Actor", writers[0], answer)
            matches += rec["scores"]["Macro"]
    assert len(results) == 600 and matches == 392
    print("Des2Gen", len(prior), "archived,", len(results)-len(prior), "remaining, original exact", matches, flush=True)
    return results


def prepare(private):
    if not __debug__:
        raise ValueError("Validation checks required")
    args = configure(private)
    import des2gen_remaining_results as d
    from routing_check import advice_cases
    panel = {k: (t, h, r) for k, t, h, r in advice_cases(args.assets / "rp.zip")}
    roster = dict(d.d.cases(args.assets, {**d.OLD, **d.d.GROUPS}))
    clustered = d.candidate(roster)
    assert len(panel) == 600 and set(panel) == set(roster) == set(clustered)
    assert all(panel[k][2] == roster[k][2] for k in panel)
    assert sum(n for _, n, _ in clustered.values()) == 1906
    packets = {"QAMC": qamc(args, panel), "Des2Gen": des2gen(private, args, roster)}
    assert all(set(p) == set(panel) for p in packets.values())
    print("Distinct writer inputs", len({d.d.fill.sha(v[1]) for m in packets.values() for v in m.values()}),
          flush=True)
    return args, panel, clustered, packets


def glm_hits(args, panel, clustered, packets):
    """Read-only GLM audit. Match the answer, full reference, scorer and original journal."""
    from unittest.mock import patch
    from collections import defaultdict
    from paired_jobs import local_client, b, FINGERPRINT
    import light_grading as light
    model = "glm-5.3-flash"
    catalog = defaultdict(list)
    for folder in args.out.glob("*-" + model):
        for path in folder.glob("*.json"):
            if path.stem == "manifest":
                continue
            row = read(path)
            if row.get("model") == model and "answer" in row and "scores" in row:
                assert row["policy"] == FINGERPRINT
                suffix = path.stem + "/" if folder.name.startswith("advice-review-") else ""
                catalog[row["answer"]].append((folder.name + "/" + suffix, row["scores"]))
    cache = local_client(args.out)
    hits = {}
    with patch.object(b.fill, "ACTIVE", model):
        for method, values in packets.items():
            hits[method] = matched = {}
            for key, (_, _, answer) in values.items():
                for prefix, expected in catalog[b.fill.sha(answer)]:
                    class Reader:
                        def ask(self, slot, stage, wire):
                            return cache.ask(prefix + slot, stage, wire)
                    try:
                        scores = light.grade_with_recovery(panel[key][2], answer, args.assets, Reader())
                    except FileNotFoundError:
                        continue
                    assert scores == expected and 0 <= scores["Micro"] <= clustered[key][1]
                    matched[key] = scores
                    break
            print("Existing GLM replays", method, len(matched), "missing", 600-len(matched), flush=True)
    return hits


if __name__ == "__main__":
    glm_hits(*prepare(Path(sys.argv[1]).resolve()))
