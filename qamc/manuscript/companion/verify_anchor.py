"""Recalculate the performance-anchor comparison and Figure 1 from anonymous scores."""
from collections import Counter, defaultdict
import json


def verify(directory):
    def read(name):
        return json.loads((directory / name).read_bytes())

    rows = read("ANCHOR_DEVELOPMENT_ROWS.json")
    league = read("ANCHOR_RPE_OPPONENTS.json")
    pairs = read("ANCHOR_HISTORY_PAIRS.json")
    if len(rows)!=151 or len({r["group"] for r in rows})!=35:
        raise ValueError("Development roster changed")
    common = [r for r in rows if all(None not in scores for scores in r["scores"].values())]
    for label, reference in league.items():
        pool = [r for r in common if label=="all" or r["stratum"]==label]
        scores = {a:[sum(r["scores"][a][i] for r in pool) for i in range(2)] for a in reference["matches"]}
        if reference!=dict(matches=scores, tasks=len(pool), positions=sum(r["positions"] for r in pool)):
            raise ValueError(f"Opponent comparison mismatch for {label}")

    def dual_pass(pair, arm):
        grades=[(v,r["positions"]) for r in pair for v in r["scores"][arm]]
        if any(v is not None and v!=n for v,n in grades):
            return False
        if any(v is None for v,_ in grades):
            raise ValueError("Perfect-pair status is unresolved")
        return True

    for stratum,reference in pairs.items():
        outcomes=Counter()
        group_delta=defaultdict(int)
        for a in rows:
            if a["stratum"]!="all_A":
                continue
            for b in rows:
                if b["stratum"]!=stratum or b["task"]!=a["task"] or b["task_history"]==a["task_history"]:
                    continue
                if a["group"]!=b["group"]:
                    raise ValueError("History pair crosses source groups")
                x,y=(dual_pass((a,b),arm) for arm in ("anchor","empty"))
                outcomes["both" if x and y else "candidate_only" if x else "empty_only" if y else "neither"]+=1
                group_delta[a["group"]]+=int(x)-int(y)
        net=sum(group_delta.values())
        leave=[net-v for v in group_delta.values()]
        if (dict(outcomes),len(group_delta),[min(leave),max(leave)])!=(
            reference["outcomes"],reference["groups"],reference["net_after_omitting_one_group"]):
            raise ValueError(f"Figure 1 outcomes or group sensitivity mismatch for {stratum}")
    from runpy import run_path
    corrected = run_path(str(directory / "verify_qwen_rescore.py"))["verify"](directory)
    print("Verified historical rows and corrected Figure 1;",
          corrected["league_n"], "common tasks and positions",flush=True)

    exchanges = read("GAIN_TRANSFER_RESULTS.json")["rows"]
    verify_exchange(read("QWEN_WRITER_CORRECTION.json")["rows"], exchanges)
    verify_repeat(exchanges, read("REPEAT_TRANSFER_RESULTS.json")["rows"],
                  read("GAIN_REPEAT_RESULTS.json")["rows"])

    full = run_path(str(directory / "all_pair_transfer.py"))["analyze"]()
    if full != read("ALL_PAIR_TRANSFER_BOUNDS.json"):
        raise ValueError("Full-roster transfer bounds differ from recomputed grades")
    directions = run_path(str(directory / "transfer_directions.py"))["compare"]()
    if directions != read("TRANSFER_DIRECTIONS.json"):
        raise ValueError("Paired transfer directions differ from the joint counts")
    for index, side in enumerate(("applicable", "ignore")):
        counts = {state: sum(n for cell, n in directions["forward_reverse"].items()
                             if cell.split("/")[index] == state)
                  for state in ("pass", "fail", "unknown")}
        print(f"Shared-answer test from {side} history:", counts)
    print("Both-direction net bounds:", directions["difference_bounds"])
    print("Equal-source rate difference bounds:", directions["equal_group_rate_difference_bounds"])
    print("Source group directions:", directions["group_direction_counts"])
    print("Full roster of", full["pairs"], "pairs:", dict(full["applicable_KEEP_shared"]))


def verify_exchange(roster, exchanges):
    """Reconstruct eligible pairs from the full roster before reading transfer outcomes."""
    eligible = {}
    for ignore in roster:
        if ignore["stratum"] != "all_A":
            continue
        for applicable in roster:
            if applicable["task"] != ignore["task"] or applicable["stratum"] != "contains_C":
                continue
            pair = (ignore, applicable)
            if not all(score == row["positions"] for row in pair for score in row["scores"]["KEEP"]):
                continue
            if not any(score is not None and score != row["positions"]
                       for row in pair for score in row["scores"]["EMPTY"]):
                continue
            key = (ignore["task"], ignore["task_history"], applicable["task_history"])
            eligible[key] = pair

    expected_keys = {(r["task"], r["ignore"], r["applicable"]) for r in exchanges}
    if len(exchanges) != 15 or len(expected_keys) != len(exchanges) or set(eligible) != expected_keys:
        raise ValueError("Transfer rows do not cover every confirmed gain exactly once")
    counts = Counter()
    passing_groups = set()
    for r in exchanges:
        a, b = eligible[r["task"], r["ignore"], r["applicable"]]
        if (a["group"], b["group"], a["positions"]) != (r["group"], r["group"], r["positions"]):
            raise ValueError("Transfer roster or denominator mismatch")
        crossed = r["crossed_grades"]
        reverse = b["scores"]["empty"]
        for marks, limit in ((crossed, a["positions"]), (reverse, b["positions"])):
            if len(marks) != 2 or any(type(v) is not int or not 0 <= v <= limit for v in marks):
                raise ValueError("Incomplete or invalid answer-exchange grades")
        forward_pass = all(v == a["positions"] for v in crossed)
        reverse_pass = all(v == b["positions"] for v in reverse)
        if (forward_pass, reverse_pass) != (r["transferred"] == "pass", r["reverse"] == "pass"):
            raise ValueError("Transfer verdict differs from the paired grade values")
        counts[forward_pass, reverse_pass] += 1
        if forward_pass:
            passing_groups.add(r["group"])
    if counts != {(True, False): 10, (True, True): 1, (False, False): 4} or len(passing_groups) != 7:
        raise ValueError("Published answer-exchange counts differ")
    print("Reproduced all 15 confirmed gains and both answer-exchange directions across ten source groups")

def verify_repeat(exchanges, crossed, fresh):
    """The cross-grader emits rows in first-draw exchange order, one per pair."""
    def complete(scores, positions):
        if len(scores) != 2 or any(type(v) is not int or not 0 <= v <= positions for v in scores):
            raise ValueError("Missing or invalid second-draw scores")
        return all(v == positions for v in scores)

    own_scores = {}
    by_assignment = defaultdict(list)
    by_group = defaultdict(list)
    if len(exchanges) != len(crossed):
        raise ValueError("Second-draw pair count differs from the enrolled roster")
    for first, second in zip(exchanges, crossed):
        if (first["group"], first["transferred"], first["positions"]) != (
                second["group"], second["first"], second["ignore_n"]):
            raise ValueError("Second-draw exchange row is misaligned")
        assignment = (first["task"], first["applicable"])
        own = (second["applicable_n"], tuple(second["applicable"]))
        if own_scores.setdefault(assignment, own) != own:
            raise ValueError("The same writer draw has different own-history grades")
        applicable_ok = complete(second["applicable"], second["applicable_n"])
        ignore_ok = complete(second["ignore"], second["ignore_n"])
        shared = applicable_ok and ignore_ok
        if second["second"] != ("pass" if shared else "fail"):
            raise ValueError("Second-draw verdict differs from the two histories' grades")
        initial = first["transferred"] == "pass"
        by_assignment[assignment].append((initial, initial and shared))
        by_group[first["group"]].append(initial and shared)

    # The separate writer ledger has no public assignment IDs. Match its score
    # multiset once per applicable assignment, then verify own-history totals.
    if Counter(own_scores.values()) != Counter((r["n"], tuple(r["KEEP"])) for r in fresh):
        raise ValueError("Distinct applicable assignments differ from the fresh writer ledger")
    own_passes = [sum(complete(r[arm], r["n"]) for r in fresh) for arm in ("KEEP", "EMPTY")]
    initial, repeated = (sum(all(pair[i] for pair in rows) for rows in by_assignment.values())
                         for i in (0, 1))
    any_repeat = sum(any(rows) for rows in by_group.values())
    all_repeat = sum(all(rows) for rows in by_group.values())
    if (own_passes, len(by_assignment), initial, repeated, len(by_group), any_repeat, all_repeat) != (
            [7, 0], 12, 9, 6, 10, 5, 4):
        raise ValueError("Repeated-transfer totals differ from the manuscript")
    print(f"Shared answer under every enrolled partner: first {initial}/12, both draws {repeated}/12; "
          f"repeated for any pair in {any_repeat}/10 groups and every pair in {all_repeat}/10")
