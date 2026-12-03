"""Compare two fixed writers against the same deployed policy on identical histories."""
from collections import Counter
from fractions import Fraction


def compare_controls(pairs, cards, answers, wires, marks, jobs, tracks, qamc):
    empty = 'FIGURE17_EMPTY'
    planned = 'CLOSED_E'
    arms = (empty, planned, qamc)

    def equal_writer(pair, arm):
        u, v = pair
        return ((u, arm) in answers and (v, arm) in answers and
                answers[u, arm] == answers[v, arm] and wires[u, arm] == wires[v, arm])

    def observed(uid, arm, track):
        value = marks.get((uid, arm, track))
        if value is None:
            return None
        matched, total = value
        if total != cards[uid]['positions'] or not 0 <= matched <= total:
            raise ValueError('Invalid position count')
        return matched == total

    def interval(pair, arm):
        outcomes = [observed(u, arm, t) for u in pair for t in tracks]
        return int(all(x is True for x in outcomes)), int(False not in outcomes)

    def stats(cohort):
        rows = sorted({u for p in cohort for u in p})
        groups = Counter(cards[p[0]]['group'] for p in cohort)
        counts = {}
        for a in arms:
            successes = [p for p in cohort if interval(p, a)[0]]
            positions = {t: [sum(marks[u, a, t][0] for u in rows),
                             sum(cards[u]['positions'] for u in rows)] for t in tracks}
            group_mean = sum(Fraction(1, groups[cards[p[0]]['group']]) for p in successes) / max(1, len(groups))
            counts[a] = {'joint': len(successes), 'position_match_unique_rows': positions,
                         'group_mean_joint': float(group_mean) if groups else None}
        return {'pairs': len(cohort), 'rows': len(rows), 'groups': len(groups), 'methods': counts}

    eligible = [p for p in pairs if all(equal_writer(p, a) for a in (empty, planned))]
    matched = [p for p in eligible if all(observed(u,a,t) is not None
                                         for u in p for a in arms for t in tracks)]
    common = {'overall': stats(matched)}
    for label in sorted({cards[p[1]]['stratum'] for p in pairs}):
        common[label] = stats([p for p in matched if cards[p[1]]['stratum'] == label])

    if any(not equal_writer(p, empty) for p in pairs):
        raise ValueError('A Figure 17 fixed answer was not established on both histories')
    bounds = {a: [sum(interval(p, a)[i] for p in pairs) for i in (0,1)] for a in (empty, qamc)}
    unresolved = [p for p in pairs if interval(p, empty) == (0, 1)]
    all_missing = {(u,t) for p in pairs for u in p for t in tracks if observed(u,empty,t) is None}
    needed = {(u,t) for p in unresolved for u in p for t in tracks if observed(u,empty,t) is None}
    def distinct_requests(keys):
        import json
        return len({json.dumps(jobs[u,empty,t],sort_keys=True,ensure_ascii=False) for u,t in keys})
    return {'original_pairs': len(pairs), 'eligible_both_fixed_writers': len(eligible),
            'common': common, 'joint_pass_count_bounds': bounds,
            'conservative_qamc_minus_empty': [bounds[qamc][0]-bounds[empty][1],
                                              bounds[qamc][1]-bounds[empty][0]],
            'unresolved_empty_pairs': len(unresolved),
            'missing_empty_row_tracks': len(all_missing),
            'missing_distinct_wires': distinct_requests(all_missing),
            'unresolved_empty_distinct_wires': distinct_requests(needed),
            'new_model_calls': 0}
