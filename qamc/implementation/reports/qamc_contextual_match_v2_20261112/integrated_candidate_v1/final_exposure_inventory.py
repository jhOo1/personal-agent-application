"""Locate changed final-writer interventions without resampling old requests."""
from collections import Counter, defaultdict
from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
from runpy import run_path
import sys

HERE = Path(__file__).resolve().parent


def materialize():
    with redirect_stdout(StringIO()):
        replay = run_path(str(HERE / "verify.py"))
    read, sha, root = (replay[key] for key in ("read", "sha", "root"))
    cards = replay["cards"]
    baseline = HERE.parent / "b2_diet_query_specialist_replay_v1"
    prior = {}
    for suffix in ("", "_independent"):
        archive = root / f"qamc_p_fixed_writer_history_v1{suffix}" / "private"
        for manifest in sorted(archive.glob("Writer*_MANIFEST.json")):
            for item in read(manifest)["units"]:
                unit, wire = item["unit"], item["request"]
                key = unit["root_id"], unit["method"]
                assert key not in prior or prior[key] == wire
                prior[key] = wire
    assert len(prior) == 116
    digest = sha([[uid, sha(prior[uid, "KEEP"]), sha(prior[uid, "EMPTY"])]
                  for uid in sorted({uid for uid, _ in prior})])
    assert digest == read(baseline / "FIXED_WRITER_ENROLLMENT.json")["paired_request_digest"]

    from generate import closed_packet
    from serve_specialist import core

    families, histories = {}, {}
    identities = defaultdict(list)
    for uid, c in sorted(cards.items()):
        if c["domain"] == "RPEval":
            family = families.setdefault(sha(c["task"]), len(families) + 1)
            history = histories.setdefault(sha([c["task"], c["sources"]]), len(histories) + 1)
            identities[family, history].append(uid)

    def pair_ids(filename):
        for row in read(baseline / filename)["pairs" if filename.startswith("ALL_PAIR") else "rows"]:
            ignore, = identities[row["task"], row["ignore"]]
            applicable, = identities[row["task"], row["applicable"]]
            yield ignore, applicable

    discovery = {cards[v]["group"] for _, v in pair_ids("GAIN_TRANSFER_RESULTS.json")}
    pairs = list(pair_ids("ALL_PAIR_FIXED_CONTROLS.json"))
    assert len(discovery) == 10 and len(pairs) == 86

    states = defaultdict(Counter)
    affected = {}
    group_counts = defaultdict(lambda: defaultdict(set))
    pair_counts = defaultdict(Counter)
    differences = defaultdict(Counter)
    eligible = {}
    scope_units = defaultdict(set)
    for ignore, uid in pairs:
        c = cards[uid]
        scope = "discovery_sources" if c["group"] in discovery else "other_sources"
        scope_units[scope].add(uid)
        stage, digest = replay["terminal"][uid]
        keep = replay["terminal_wires"][digest]
        assert sha(keep) == digest and cards[ignore]["task"] == c["task"]
        key = scope, uid
        if key in affected:
            pair_counts[scope][affected[key]] += 1
            continue
        state = "other_contract"
        content = keep["messages"][1]["content"]
        if stage == "Writer" and content.startswith("{"):
            packet = json.loads(content)
            assert set(packet) == {"task", "task_expert", "history", "uses"} and packet["task"] == c["task"]
            if not packet["history"]:
                state = "empty"
            else:
                old = prior.get((uid, "KEEP"))
                empty_old = prior.get((uid, "EMPTY"))
                # Render with the same serializer as the deployed request builder.
                assert core.text_request(keep["messages"][0]["content"], packet, cap=keep["max_tokens"]) == keep
                empty = core.text_request(keep["messages"][0]["content"], closed_packet(packet), cap=keep["max_tokens"])
                if old is None:
                    state = "new_both"
                elif keep == old and empty == empty_old:
                    state = "identical_both"
                elif empty == empty_old:
                    state = "new_keep"
                elif keep == old:
                    state = "new_empty"
                else:
                    state = "new_both"
                if old is not None and state != "identical_both":
                    older = json.loads(old["messages"][1]["content"])
                    for field in packet:
                        if packet[field] != older[field]:
                            differences[scope][field] += 1
                    if keep["messages"][0] != old["messages"][0]:
                        differences[scope]["system_message"] += 1
        if scope == "other_sources" and state.startswith("new_"):
            eligible[uid] = dict(keep=keep, empty=empty, state=state, group=c["group"])
        affected[key] = state
        states[scope][state] += 1
        pair_counts[scope][state] += 1
        group_counts[scope][state].add(c["group"])
    assert all(sum(states[k].values()) == len(uids) for k, uids in scope_units.items())
    result = dict(terminal_requests=len(replay["terminal"]), prior_requests=len(prior),
                pair_count=len(pairs), by_source=states, pairs_by_source=pair_counts,
                groups_by_state={scope: {state: len(groups) for state, groups in cells.items()}
                                 for scope, cells in group_counts.items()},
                changed_fields=differences)
    return result, eligible, [(ignore, uid) for ignore, uid in pairs if uid in eligible], replay


if __name__ == "__main__":
    report, eligible, pairs, _ = materialize()
    if sys.argv[2:] == ["--private-plan"]:
        print(json.dumps([report,eligible,pairs]))
    else:
        print(json.dumps(report, indent=2, sort_keys=True))
