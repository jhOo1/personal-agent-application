"""Decompose paired development changes by executed writer path and its upstream state."""
from collections import Counter, defaultdict
import json
import os
from pathlib import Path
from runpy import run_path
import sys

HERE = Path(__file__).resolve().parent
if not os.getenv("QAMC_BRANCH_READOUT"):
    shell = HERE.parent / "b2_rpe_released_memadapter_v1/trial.sh"
    marker = 'script="$1/released_comparison.py"'
    if shell.read_text().count(marker) != 1:
        raise ValueError("Original replay environment changed")
    os.environ["QAMC_BRANCH_READOUT"] = str(Path(__file__).resolve())
    os.execvp("bash", ["bash", "-c", shell.read_text().replace(marker, 'script="$QAMC_BRANCH_READOUT"'), str(shell)])

policy = run_path(str(HERE / "replay.py"))
s = policy["s"]
sys.addaudithook(s.offline)
pin, _, cards, rows, routes = policy["materialize"]()
base = s.read(s.BASE / "private/SETTLED.json")
choices = {(u, a): c["action"] for u, a, c in s.read(s.SETTLED)["choices"]}
empty_cases = s.read(policy["empty"].PIN)["cards"]
candidate = "CONSENSUS_EMPTY_NATIVE"
cohorts = defaultdict(list)
for u, card in cards.items():
    action, _ = policy["consensus"].merged(choices[u, "IPE"], choices[u, "MLE"])
    if empty_cases[u]["eligible"]:
        assert action == "KEEP"
        action = "EMPTY_NATIVE"
    cohorts[card["domain"], action].append(u)

report = {}
for (domain, action), us in sorted(cohorts.items()):
    assert len(us) == routes[domain, candidate][action]
    upstream = Counter()
    for u in us:
        trace = base["traces"][u][policy["BASE"]]
        key = (trace["deployment_branch"], bool(trace["proposal_packet"]["history"]),
               bool(trace["writer_packet"]["history"]))
        upstream["/".join([key[0], *("nonempty" if v else "empty" for v in key[1:])])] += 1
        if action == "KEEP":
            assert rows[u, candidate]["answer_sha256"] == rows[u, policy["BASE"]]["answer_sha256"]
    cell = {"assigned": len(us), "base_branch_proposal_history_writer_history": upstream}
    if domain == "RPEval":
        tracks = s.TRACKS[domain]
        paired = [u for u in us if all(s.native(cards[u], rows[u, arm], t) is not None
                  for t in tracks for arm in (candidate, policy["BASE"]))]
        cell["paired_tasks"] = len(paired)
        cell["paired_positions"] = sum(cards[u]["positions"] for u in paired)
        cell["paired_groups"] = len({cards[u]["group"] for u in paired})
        cell["match_on_identical_support"] = {}
        for t in tracks:
            totals = {arm: sum(s.native(cards[u], rows[u, arm], t)["primary"] for u in paired)
                      for arm in (candidate, policy["BASE"])}
            cell["match_on_identical_support"][t] = totals
    if domain == "RPEval" and paired:
        groups = defaultdict(list)
        for u in paired:
            groups[cards[u]["task"]["query"]].append(u)
        strata = {}
        for label in sorted({cards[u]["stratum"] for u in us}):
            members = [u for u in paired if cards[u]["stratum"] == label]
            entry = {"assigned": sum(cards[u]["stratum"] == label for u in us), "paired_tasks": len(members),
                     "positions": sum(cards[u]["positions"] for u in members)}
            for track in tracks:
                entry[track] = sum(s.native(cards[u],rows[u,candidate],track)["primary"] -
                                   s.native(cards[u],rows[u,policy["BASE"]],track)["primary"] for u in members)
            strata[label] = entry
        cell["match_delta_by_author_stratum"] = strata
        sensitivity = {"unique_query_texts": len(groups),
                       "unique_writer_requests": len({rows[u,candidate]["actor_request_sha256"] for u in paired}),
                       "unique_answer_pairs": len({(rows[u,candidate]["answer_sha256"],
                                                    rows[u,policy["BASE"]]["answer_sha256"]) for u in paired})}
        for track in tracks:
            cluster_scores = []
            for members in groups.values():
                delta = sum(s.native(cards[u], rows[u,candidate], track)["primary"] -
                            s.native(cards[u], rows[u,policy["BASE"]], track)["primary"] for u in members)
                cluster_scores.append((delta, sum(cards[u]["positions"] for u in members)))
            total_delta = sum(d for d, _ in cluster_scores)
            total_n = sum(n for _, n in cluster_scores)
            omitted = [(total_delta - d) / (total_n - n) for d, n in cluster_scores if n < total_n]
            sensitivity[track] = {
                "equal_query_mean_delta_proportion": sum(d/n for d,n in cluster_scores) / len(cluster_scores),
                "omit_one_query_delta_proportion_range": [min(omitted),max(omitted)] if omitted else None,
                "query_directions": Counter("win" if d > 0 else "loss" if d < 0 else "tie" for d,n in cluster_scores)}
        cell["query_sensitivity"] = sensitivity
    if domain == "RPEval" and action == "EMPTY_NATIVE":
        plain = "CONSENSUS_EMPTY_PLAIN"
        arms = (candidate, plain, policy["BASE"])
        parts = {}
        for selected in (False, True):
            subgroup = [u for u in us if bool(base["traces"][u][policy["BASE"]]["proposal_packet"]["history"]) == selected]
            group = {"assigned": len(subgroup)}
            common = [u for u in subgroup if all(s.native(cards[u], rows[u, a], t) is not None
                      for a in arms for t in tracks)]
            group.update(tasks=len(common), positions=sum(cards[u]["positions"] for u in common))
            for track in tracks:
                group[track] = {a: sum(s.native(cards[u], rows[u, a], track)["primary"] for u in common) for a in arms}
            parts["proposal_had_sources" if selected else "proposal_was_empty"] = group
        cell["empty_writer_controls"] = parts
    report.setdefault(domain, {})[action] = cell

print(json.dumps(report, indent=2, sort_keys=True))
