"""Retrospective placement of a fixed number of withdrawals on archived answer pairs."""
from collections import Counter, defaultdict
from fractions import Fraction
from math import comb
from runpy import run_path
from unittest.mock import patch
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
PRIOR = HERE.parent / "b2_admission_consensus_v1"
if not os.getenv("QAMC_PLACEMENT"):
    launcher = HERE.parent / "b2_rpe_released_memadapter_v1/trial.sh"
    marker = 'script="$1/released_comparison.py"'
    assert launcher.read_text().count(marker) == 1
    os.environ["QAMC_PLACEMENT"] = str(Path(__file__).resolve())
    os.execvp("bash", ["bash","-c", launcher.read_text().replace(marker,'script="$QAMC_PLACEMENT"'),str(launcher)])

sys.path.insert(0, str(PRIOR))
import compare as study


def sum_distribution(values, k):
    """Number of k-subsets for each sum, preserving multiplicity of equal scores."""
    counts = [Counter() for _ in range(k + 1)]
    counts[0][0] = 1
    for i,value in enumerate(values):
        for n in range(min(i + 1,k), 0, -1):
            for subtotal,ways in counts[n-1].items():
                counts[n][subtotal + value] += ways
    result = counts[-1]
    assert sum(result.values()) == comb(len(values),k)
    return result


def summarize(items, key):
    blocks = defaultdict(list)
    for i in items:
        blocks[i[key]].append(i)
    mean = Fraction()
    distribution = {0:1}
    for block in blocks.values():
        k = sum(i["withdraw"] for i in block)
        values = [i["delta"] for i in block]
        mean += Fraction(k * sum(values),len(values))
        combined = Counter()
        local = sum_distribution(values,k)
        for x,nx in distribution.items():
            for y,ny in local.items():
                combined[x+y] += nx * ny
        distribution = combined
    assignments = sum(distribution.values())
    assert Fraction(sum(x*n for x,n in distribution.items()),assignments) == mean
    observed = sum(i["delta"] for i in items if i["withdraw"])
    return {"blocks":len(blocks), "possible_assignments":assignments,
            "expected_delta_from_keep":float(mean), "observed_delta_from_keep":observed,
            "observed_minus_expected":float(observed-mean),
            "placements_at_least_observed":sum(n for x,n in distribution.items() if x>=observed),
            "possible_delta_range":[min(distribution),max(distribution)]}


def main():
    s = study.s
    sys.addaudithook(s.offline)
    archive = study.load()
    _, cards, actions, rows, _, _, _, _, done = archive
    policy = run_path(str(HERE / "replay.py"))
    with patch.object(policy["consensus"], "load", return_value=archive):
        _, _, deployed_cards, deployed_rows, _ = policy["materialize"]()
    assert deployed_cards == cards
    called = {u for u, arm, _, _ in done["bindings"][s.RANK] if arm == "IPE"}
    assert called == {u for u, arm, _, _ in done["bindings"][s.RANK] if arm == "MLE"}
    result = {}
    for domain,tracks in s.TRACKS.items():
        enrolled = [u for u,c in cards.items() if c["domain"]==domain]
        reviewed = [u for u in enrolled if u in called]
        # EITHER_CLOSE has an exact closed writer first draw if either reader requested closure.
        observed = [u for u in reviewed if actions[u, study.E]=="CLOSE"]
        both_valid = []
        for u in observed:
            if all(s.native(cards[u],rows[u,arm],t) is not None for arm in (study.G,study.E) for t in tracks):
                both_valid.append(u)
        for u in both_valid:
            actual = deployed_rows[u, "CONSENSUS_EMPTY_NATIVE"]
            expected = rows[u, study.E] if actions[u, study.C] == "CLOSE" else rows[u, study.G]
            for identity in ("actor_request_sha256", "answer_sha256"):
                assert actual[identity] and actual[identity] == expected[identity]
        data = {"assigned":len(enrolled), "reviewed":len(reviewed), "paired_actions_available":len(observed),
                "unavailable_due_to_both_keep":sum(actions[u,study.E]=="KEEP" for u in reviewed),
                "missing_reader":sum(actions[u,study.E]=="MISSING" for u in reviewed),
                "both_answers_scored_all_tracks":len(both_valid),
                "archived_close_without_complete_scores":len(observed)-len(both_valid),
                "withdrawals_in_scored_pairs":sum(actions[u,study.C]=="CLOSE" for u in both_valid),
                "tracks":{}}
        for t in tracks:
            if not both_valid:
                continue
            measures = {}
            for field in (("primary","OPB","UPB","FM") if domain=="RPEval" else ("primary",)):
                items = []
                keep_total = total_positions = 0
                for u in both_valid:
                    keep,close = [s.native(cards[u],rows[u,arm],t) for arm in (study.G,study.E)]
                    if field not in keep or field not in close: continue
                    assert keep["positions"] == close["positions"]
                    expected = rows[u,study.E] if actions[u,study.C]=="CLOSE" else rows[u,study.G]
                    assert rows[u,study.C]["answer_sha256"] == expected["answer_sha256"]
                    items.append({"all":0,"group":cards[u]["group"],"stratum":cards[u]["stratum"],
                                  "delta":close[field]-keep[field],"withdraw":actions[u,study.C]=="CLOSE"})
                    keep_total += keep[field]
                    total_positions += keep["positions"]
                if items:
                    measures[field] = {"tasks":len(items),"positions":total_positions, "keep_total":keep_total,
                                       "withdrawals":sum(i["withdraw"] for i in items),
                                       "by_placement":{k:summarize(items,k) for k in ("all","group","stratum")}}
            data["tracks"][t] = measures
        result[domain] = data
    return result


if __name__ == "__main__":
    print(json.dumps(main(),sort_keys=True,indent=2))
