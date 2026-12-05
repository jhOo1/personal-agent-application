"""Count exact repeated model inputs and distinguish reused replies from distinct upstream draws."""
from collections import Counter, defaultdict
from itertools import combinations
import json
from pathlib import Path
import sys
import subprocess

# With private restore, the deployment replay lives alongside the original study.
sys.path.insert(0, str(Path(sys.argv[1]).resolve()))
from deployment_cost import measure
from replay import read, ROOT, HERE
from serve_scheduled import generate
from qamc.common import sha


def audit(shared_pairs=None, empty_matches=None):
    cards = read(ROOT / "b2_direct_packet_v1/private/FROZEN.json")["cards"]
    replies = defaultdict(list)
    def traced(task, sources, callback):
        def capture(stage, wire):
            receipt = callback(stage, wire)
            replies[(stage, sha(wire))].append(sha(receipt))
            return receipt
        return generate(task, sources, capture)

    final = {}
    old = measure(traced, terminal=final)
    assert old["total_calls"] == read(HERE / "SCHEDULED_REPLAY.json")["scheduled"]["total_calls"]
    totals = defaultdict(Counter)
    for (stage, _), values in replies.items():
        row = totals[stage]
        row["calls"] += len(values)
        row["distinct_packets"] += 1
        if len(values) > 1:
            row["repeated_packets"] += 1
            row["repeated_packets_with_different_replies"] += int(len(set(values)) > 1)
    buckets = defaultdict(list)
    for uid, packet in final.items():
        buckets[packet].append(uid)
    terminal = Counter(calls=len(final), distinct_packets=len(buckets))
    launcher = HERE.parent / "b2_fixed_answer_siblings_v1/run.sh"
    command = launcher.read_text().replace('script="$1/compare.py"', 'script="$1/../b2_diet_query_specialist_replay_v1/shared_scope_empty_receipts.py"')
    command = command.replace('-B "$script"', '-B -c "import runpy,sys; runpy.run_path(sys.argv[1])" "$script"')
    empty = json.loads(subprocess.check_output(["bash","-c",command,str(launcher)]))
    if empty_matches is not None:
        empty_matches.update(uid for uid, (digest, answer) in empty.items()
                             if uid in final and digest == final[uid][1] and answer)
    for ids in buckets.values():
        if len(ids) < 2:
            continue
        terminal["repeated_packets"] += 1
        for a, b in combinations(ids, 2):
            terminal["assignment_pairs"] += 1
            if cards[a]["sources"] != cards[b]["sources"]:
                terminal["different_histories"] += 1
            if cards[a]["stratum"] != cards[b]["stratum"]:
                terminal["different_strata"] += 1
                if "all_A" in (cards[a]["stratum"],cards[b]["stratum"]):
                    terminal["ignore_and_applicable"] += 1
                    if all(uid in empty and empty[uid][0] == final[uid][1] and empty[uid][1] for uid in (a,b)):
                        terminal["both_empty_draw_texts_recovered"] += 1
                        identical = empty[a][1] == empty[b][1]
                        terminal["same_archived_empty_text"] += int(identical)
                        if identical and shared_pairs is not None:
                            shared_pairs.append((a,b) if cards[a]["stratum"] == "all_A" else (b,a))
    assert sum(v["calls"] for v in totals.values()) + len(final) == sum(old["total_calls"].values())
    return dict(upstream=totals, terminal=terminal)


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, sort_keys=True))
