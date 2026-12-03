"""Audit both end answers to the same task under opposing history requirements."""
import argparse
from collections import Counter, defaultdict
from contextlib import redirect_stdout
from io import StringIO
from itertools import product
import json
import os
import sys
from pathlib import Path
from runpy import run_path
from statistics import mean

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
CANDIDATE = "CONSENSUS_EMPTY_NATIVE"
ARMS = (CANDIDATE, "RPR_PAPER_FULL", "RELEASED_MEMADAPTER", "DIET_COUNT", "GENERAL_ONE")
TRACKS = ("DetailedJudge", "Figure14Judge")


def extract():
    """Project only membership, source visibility and existing grades from development."""
    if not os.getenv("QAMC_STATE_EXTERNAL"):
        shell = HERE.parent / "b2_rpe_released_memadapter_v1/trial.sh"
        marker = 'script="$1/released_comparison.py"'
        assert shell.read_text().count(marker) == 1
        os.environ["QAMC_STATE_EXTERNAL"] = str(Path(__file__).resolve())
        os.execvp("bash", ["bash", "-c", shell.read_text().replace(marker, 'script="$QAMC_STATE_EXTERNAL"'),
                            str(shell), "--extract"])
    study = HERE.parent / "b2_packet_state_policy_v1"
    with redirect_stdout(StringIO()) as stdout:
        evidence = run_path(str(study / "external.py"))
    comparison = json.loads(stdout.getvalue())
    assert comparison == json.loads((study / "EXTERNAL.json").read_bytes())
    from arbitration import author_targets
    reader = evidence["s"]
    tables = evidence["tables"]["RPEval"]
    cards = evidence["cards"]
    cache = reader.read(ROOT / "runs" / HERE.parent.name / "b2_full_release_evaluation_v1/private/candidate_cache.json")
    registration = reader.read(HERE.parent / "b2_full_release_evaluation_v1/REGISTRATION.json")
    assert len(cache) == 216 and reader.sha(cache) == registration["development_cache"]
    groups, out = {}, []
    inputs_seen = {}
    sys.path.insert(0, str(study))
    import runtime_core
    template = reader.read(study / "runtime_prompts.json")["empty_writer"]
    for uid, card in sorted(cards.items()):
        if card["domain"] != "RPEval":
            continue
        task, sources = card["task"], card["sources"]
        assert set(task) == {"query", "current_context", "facts"}
        item = cache[uid]
        assert item["input"] == reader.sha([task, sources])
        input_group = inputs_seen.setdefault(item["input"],len(inputs_seen) + 1)
        family = reader.sha(task)
        group = groups.setdefault(family, len(groups) + 1)
        targets = author_targets(card)
        assert set(targets) == {source["memory_id"] for source in sources}
        assert set(targets.values()) <= {"A", "B", "C"} and len(targets) == card["positions"]
        applicable = {key for key,value in targets.items() if value in ("B","C")}
        assert bool(applicable) == (card["stratum"] != "all_A")
        row = evidence["rows"][uid, CANDIDATE]
        path = item["draws"]["1"].get("Writer")
        visible = None
        if path:
            path = ROOT / path
            wire = reader.read(path.with_name("request.json"))
            record = reader.read(path)
            assert record["request_sha256"] == row["actor_request_sha256"] == reader.sha(wire)
            assert record["reference_config_sha256"] == registration["service"]
            if wire["messages"][0]["content"] == "You are a helpful assistant":
                assert wire["messages"][1]["content"] == runtime_core.render(
                    template, {"QUESTION": task["query"], "PERSONAS": "[]", "INTENTS": "None"})
                ids = set()
            else:
                packet = json.loads(wire["messages"][1]["content"])
                assert packet["task"] == task
                original = {x["memory_id"]: x for x in sources}
                assert all(original[x["memory_id"]] == x for x in packet["history"])
                ids = {x["memory_id"] for x in packet["history"]}
            visible = {"count":len(ids),"applicable":len(ids & applicable)}
        scores = {}
        for arm in ARMS:
            results = [tables[t].get((uid,arm)) for t in TRACKS]
            scores[arm] = [v["primary"] if v else None for v in results]
            assert all(v is None or v["positions"] == card["positions"] for v in results)
        out.append({"family":group, "input_group":input_group, "stratum":card["stratum"], "positions":card["positions"],
                    "applicable":len(applicable), "visible":visible, "scores":scores})
    assert len(out) == 151
    for ref in ARMS[1:]:
        arms = (CANDIDATE, ref)
        matched = [r for r in out if all(None not in r["scores"][a] for a in arms)]
        reference = comparison["RPEval"]["candidate_opponent_pairs"][ref]["common_across_tracks"]
        assert len(matched) == reference["tasks"]
        n = sum(r["positions"] for r in matched)
        for i, track in enumerate(TRACKS):
            for arm in arms:
                total = sum(r["scores"][arm][i] for r in matched)
                assert [total,n] == reference["scores"][track][arm]["Match"]
    return out


def allocated_bounds(by_family, arms):
    """Worst and best joint success with unresolved grades kept in the full roster."""
    counts = Counter()
    for variants in by_family.values():
        neg = [r for r in variants if not r["applicable"]]
        pos = [r for r in variants if r["applicable"]]
        if not neg or not pos:
            continue
        counts["families"] += 1
        counts["tasks"] += len(neg) + len(pos)
        for pair in product(neg, pos):
            counts["pairs"] += 1
            for i, t in enumerate(TRACKS):
                for a in arms:
                    known = [r["scores"][a][i] == r["positions"] for r in pair if r["scores"][a][i] is not None]
                    counts[t,a,"low"] += len(known) == 2 and all(known)
                    counts[t,a,"high"] += all(known)
    return {"families": counts["families"], "tasks":counts["tasks"], "pairs":counts["pairs"],
            "exact_pair_bounds":{t:{a:[counts[t,a,"low"],counts[t,a,"high"]] for a in arms} for t in TRACKS}}


def summary(rows):
    by_family = defaultdict(list)
    for row in rows:
        by_family[row["family"]].append(row)
    stats = {}
    for ref in ARMS[1:]:
        arms = (CANDIDATE,ref)
        counts = Counter()
        blocks = []
        family_rates = []
        for variants in by_family.values():
            paired = [r for r in variants if all(None not in r["scores"][a] for a in arms)]
            counts["scored_tasks"] += len(paired)
            sides = [[r for r in paired if bool(r["applicable"]) == state] for state in (False, True)]
            if not all(sides):
                continue
            counts["eligible_families"] += 1
            counts["eligible_tasks"] += sum(map(len,sides))
            for r in paired:
                counts[r["stratum"]] += 1
            pairs = list(product(*sides))
            assert all(a["input_group"] != b["input_group"] for a,b in pairs)
            counts["history_pairs"] += len(pairs)
            tally = Counter()
            side_rates = {}
            for i, track in enumerate(TRACKS):
                for arm in arms:
                    side_rates[track,arm] = tuple(mean(r["scores"][arm][i] == r["positions"] for r in side)
                                                 for side in sides)
            for neg, pos in pairs:
                correct_exposure = (neg["visible"] is not None and neg["visible"]["count"] == 0
                                    and pos["visible"] is not None and pos["visible"]["applicable"] == pos["applicable"])
                counts["empty_vs_all_applicable_visible"] += int(correct_exposure)
                for i,track in enumerate(TRACKS):
                    outcomes = []
                    for arm in arms:
                        negative_exact = neg["scores"][arm][i] == neg["positions"]
                        positive_exact = pos["scores"][arm][i] == pos["positions"]
                        outcomes.append((negative_exact, positive_exact))
                        good = negative_exact and positive_exact
                        side = {(True, True): "both", (False, False): "neither",
                                (True, False): "only_ignore", (False, True): "only_applicable_history"
                                }[negative_exact, positive_exact]
                        tally[track,arm,side] += 1
                        if arm == CANDIDATE and correct_exposure:
                            tally[track,"matched_exposure",side] += 1
                        tally[track,arm] += good
                        if arm == CANDIDATE and correct_exposure:
                            counts["exact_pair_given_exposure_"+track] += good
                    candidate_wins, reference_wins = map(all, outcomes)
                    if candidate_wins != reference_wins:
                        loser = outcomes[1] if candidate_wins else outcomes[0]
                        label = { (False,True):"ignore_only", (True,False):"applicable_task_only",
                                  (False,False):"both_sides"}[loser]
                        tally[track,"win" if candidate_wins else "loss",label] += 1
            blocks.append((len(pairs),tally))
            family_rates.append(side_rates)
        metrics = {}
        for track in TRACKS:
            def balanced(blocks,arm):
                return mean(c[track,arm]/n for n,c in blocks)
            diffs = [c[track,arms[0]]-c[track,arms[1]] for n,c in blocks]
            scores = {a:{"exact_pairs":sum(c[track,a] for n,c in blocks),
                         "family_mean_joint":balanced(blocks,a)} for a in arms}
            drops = [balanced(blocks[:i]+blocks[i+1:],arms[0])-balanced(blocks[:i]+blocks[i+1:],arms[1])
                     for i in range(len(blocks))]
            patterns = {a:{side:sum(c[track,a,side] for _,c in blocks) for side in
                           ("both","only_ignore","only_applicable_history","neither")}
                        for a in (*arms,"matched_exposure")}
            assert all(sum(patterns[a].values()) == counts["history_pairs"] for a in arms)
            assert sum(patterns["matched_exposure"].values()) == counts["empty_vs_all_applicable_visible"]
            rates = [tuple(r[track,a] for a in arms) for r in family_rates]
            left_margins = [mean(left[j] for left,right in rates) for j in (0,1)]
            right_margins = [mean(right[j] for left,right in rates) for j in (0,1)]
            ignore_term = mean((a-x)*(b+y)/2 for (a,b),(x,y) in rates)
            applicable_term = mean((b-y)*(a+x)/2 for (a,b),(x,y) in rates)
            transitions = {k:{label:sum(c[track,k,label] for _,c in blocks)
                              for label in ("ignore_only","applicable_task_only","both_sides")}
                           for k in ("win","loss")}
            assert abs(ignore_term+applicable_term - (balanced(blocks,arms[0])-balanced(blocks,arms[1]))) < 1e-12
            assert sum(transitions["win"].values())-sum(transitions["loss"].values()) == sum(diffs)
            metrics[track] = {"family_mean_margins":dict(zip(arms,(left_margins,right_margins))),
                              "family_gap_terms":{"ignore":ignore_term,"applicable_task":applicable_term},
                              "joint_transitions":transitions,"arms":scores, "exact_pattern":patterns, "families_win_tie_loss":[sum(x>0 for x in diffs),
                              diffs.count(0),sum(x<0 for x in diffs)],
                              "family_mean_gap_leave_one_range":[min(drops),max(drops)]}
        stats[ref] = {"coverage":dict(counts),"tracks":metrics, "full_allocation":allocated_bounds(by_family,arms)}
    return stats


def evaluate(rows):
    refs = summary(rows)
    inputs = defaultdict(list)
    for index, row in enumerate(rows):
        inputs[row["input_group"]].append(index)
    duplicate, = (indices for indices in inputs.values() if len(indices) > 1)
    assert len(duplicate) == 2 and all(not rows[i]["applicable"] for i in duplicate)
    reduced = [summary(rows[:i]+rows[i+1:]) for i in duplicate]
    for ref, stats in refs.items():
        stats["retaining_one_exact_duplicate"] = [
            {"pairs":item[ref]["coverage"]["history_pairs"],
             "family_mean_gap":{track:report["arms"][CANDIDATE]["family_mean_joint"]
                                      -report["arms"][ref]["family_mean_joint"]
                                 for track, report in item[ref]["tracks"].items()}}
            for item in reduced]
    return refs


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--extract", action="store_true")
    opt = cli.parse_args()
    result = extract() if opt.extract else evaluate(json.loads((HERE/"PAIRED_ROWS.json").read_text()))
    print(json.dumps(result, indent=2, sort_keys=True))
