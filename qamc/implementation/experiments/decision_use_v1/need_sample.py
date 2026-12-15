"""Fixed, nested source-pool samples for the single-record advice specialist.

Choose the prefix size before generating responses. The group number records
selection order. Only the question and the record are model-visible.
"""
from argparse import ArgumentParser
from collections import Counter
import json
from pathlib import Path
from runpy import run_path

import intent_sample
from intent_sample import roster

NAME = "need-confirm-1"
N = 120
PRIOR_DIGEST = "56f84c14981b3e6b6b8cee60b1a52cb40fca5fc9797b69caf458fb893d7fc134"
HERE = Path(__file__).resolve().parent
BASE = HERE.parents[1] / "reports/qamc_contextual_match_v2_20261112"
SPECIALIST = BASE / "b2_diet_query_specialist_replay_v1"
# Load only the frozen input predicates, without the API client or writer.
route = run_path(str(BASE / "integrated_candidate_v1/integrated_routing.py"))["route"]
uses_specialist = run_path(str(SPECIALIST / "task_dispatch.py"))["uses_specialist"]
correspondence = run_path(str(SPECIALIST / "correspondence_predicate.py"))["correspondence"]
withdraw = run_path(str(SPECIALIST / "shared_scope_replay.py"))["withdraw"]


def rank(*items):
    return roster.digest([NAME, *items])


def prior_ids(archive):
    ids = list(roster.SMOKE + roster.PREVIOUS)
    for manifest in ("paired_switch_v1/MANIFEST.json", "paired_confirm_v1/sample.json"):
        ids.extend(json.loads((HERE.parent / manifest).read_bytes())["ids"])
    ids.extend(i for i, _ in intent_sample.sample(archive)[1])
    if len(ids) != 111 or len(set(ids)) != 111 or roster.digest(ids) != PRIOR_DIGEST:
        raise ValueError("Changed prior question set")
    return ids


def draw(pool, formal, prior, n):
    previous = [pool[i] for i in prior]
    questions = roster.NearIndex({roster.norm(r["question"]) for r in formal + previous})
    used = {roster.norm(t) for r in formal for t in roster.public(r)}
    used.update(roster.norm(t) for r in previous for t in roster.records(r))
    records = roster.NearIndex(used)
    cases, selected = {}, []
    for i in sorted(range(len(pool)), key=lambda i: rank("question", i)):
        row = pool[i]
        q = row["question"]
        task = dict(query=q, current_context="", facts=[])
        query = roster.norm(q)
        if (not query or route(task) != "advice" or not uses_specialist(task)
                or correspondence(q) or questions.matches(query)):
            continue
        for text in sorted(roster.records(row), key=lambda t: rank("record", i, t)):
            norm = roster.norm(text)
            if not norm or withdraw(q, [text], True) or records.matches(norm):
                continue
            # Resolve the reference only after accepting the model-visible pair.
            matches = [(r, j) for r in roster.TYPES for j, t in enumerate(row[r]) if t == text]
            if len(matches) != 1:
                raise ValueError(f"Ambiguous record in source question {i}")
            role, j = matches[0]
            key = rank("key", i, text)[:16]
            if key in cases:
                raise ValueError("Duplicate case key")
            cases[key] = (len(selected), role, q, text)
            selected.append((i, role, j))
            questions.add(query)
            records.add(norm)
            break
        if len(selected) == n:
            break
    if n is not None and len(selected) != n:
        raise ValueError(f"Requested {n} questions, only {len(selected)} eligible")
    return dict(sorted(cases.items())), selected


def sample(archive, n=N):
    """Return the specified prefix, or the entire eligible roster for n=None."""
    if n is not None and (type(n) is not int or n <= 0):
        raise ValueError("Expected a positive integer sample size or None")
    pool, formal = roster.load(archive)
    if roster.digest([pool, formal]) != roster.SOURCE_DIGEST:
        raise ValueError("Changed RPEval release")
    return draw(pool, formal, prior_ids(archive), n)


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    size = p.add_mutually_exclusive_group()
    size.add_argument("-n", type=int, default=N)
    size.add_argument("--all", action="store_true")
    args = p.parse_args()
    cases, selected = sample(args.archive, None if args.all else args.n)
    print(json.dumps(dict(n=len(selected), selected=rank(selected), cases=rank(cases),
                          roles=Counter(role for _, role, _ in selected)), sort_keys=True))
