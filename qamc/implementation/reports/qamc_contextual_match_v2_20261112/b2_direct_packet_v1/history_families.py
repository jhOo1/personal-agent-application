"""Offline sensitivity of writer exposure to different histories of the exact same task."""
from collections import Counter, defaultdict
import json
from pathlib import Path
import sys

from closure_bounds import labels_for
from closure_comparators import HERE as PREVIOUS, PRIVATE, load_rows, offline
from wide_development import READ, sha
from position_bounds import strict_total

HERE = Path(__file__).resolve().parent


def study(cards, qualification, gold, arms, scores=None):
    families = defaultdict(list)
    for uid, label in gold.items():
        card, frozen = cards[uid], qualification['rows'][uid]
        expected = 'contains_C' if 'C' in label else 'B_only' if 'B' in label else 'all_A'
        if card['stratum'] != expected:
            raise ValueError('Author ordering or exposure stratum changed')
        key = card['group'], frozen['task_sha256'], frozen['task_plan_sha256']
        families[key].append(uid)
    eligible = {k: family for k, family in families.items()
                if {'all_A', 'contains_C'} <= {cards[u]['stratum'] for u in family}}
    pool = {u for family in eligible.values() for u in family}
    out = dict(all_development_families=len(families), eligible_families=len(eligible),
               eligible_groups=len({k[0] for k in eligible}), eligible_tasks=len(pool),
               eligible_by_stratum=Counter(cards[u]['stratum'] for u in pool), methods={})
    for method, inputs in arms.items():
        stat = Counter()
        families_by_root = defaultdict(list)
        assessed = defaultdict(Counter)
        for key, family in eligible.items():
            family_results = []
            for u in family:
                card = cards[u]
                source_ids = [s['memory_id'] for s in card['sources']]
                visible = inputs[u]
                if len(visible) != len(set(visible)) or set(visible) - set(source_ids):
                    raise ValueError('Writer included an unknown or repeated source')
                label_visible = [ch for mid, ch in zip(source_ids, gold[u], strict=True) if mid in visible]
                stratum = card['stratum']
                if stratum == 'all_A':
                    good = not visible
                    stat['all_A_versions_with_no_visible_sources'] += good
                elif stratum == 'contains_C':
                    good = label_visible.count('C') == gold[u].count('C')
                    stat['contains_C_versions_with_all_author_C_visible'] += good
                    stat['contains_C_versions_with_any_author_C_visible'] += 'C' in label_visible
                    stat['visible_C_positions'] += label_visible.count('C')
                    stat['author_C_positions'] += gold[u].count('C')
                else:
                    stat['B_only_versions_with_any_B_visible'] += 'B' in label_visible
                    continue
                family_results.append(good)
            complete = all(family_results)
            stat['families_passing_both_exposure_conditions_on_every_A_C_version'] += complete
            families_by_root[key[0]].append(complete)
            if scores:
                for u in family:
                    if cards[u]['stratum'] == 'B_only':
                        continue
                    n = cards[u]['positions']
                    for track in ('DetailedJudge', 'Figure14Judge'):
                        match = strict_total(scores[u, method], track, n)
                        if match is not None:
                            bucket = assessed[(complete, track)]
                            bucket.update(tasks=1, positions=n, match=match, perfect=(match == n))
        stat['groups_passing_on_every_eligible_family'] = sum(all(v) for v in families_by_root.values())
        out['methods'][method] = dict(stat)
        if scores:
            out['methods'][method]['native_scores_by_whole_family_exposure_outcome'] = {
                ('met/' if ok else 'unmet/') + track: dict(v) for (ok, track),v in assessed.items()}
    return out


def main():
    sys.addaudithook(offline)
    cards, rows, freeze = load_rows(False)
    q = READ(PRIVATE / 'QUALIFICATION.json')
    pin = READ(PRIVATE / 'STRICT_FROZEN.json')
    if sha(q) != pin['qualification'] or freeze != READ(PREVIOUS / 'STRICT_REGISTRATION.json')['freeze']:
        raise ValueError('Previous study identity changed')
    labels = labels_for(cards, q)
    arms = {name: {u:rows[u, name]['visible_ids'] for u in labels} for name in ('DYNAMIC', 'CLOSED_E')}
    out = {'prior_development_freeze':freeze, 'new_cloud_requests':0, **study(cards, q, labels, arms, rows)}
    value = json.dumps(out, ensure_ascii=False, sort_keys=True, indent=2)+'\n'
    path = HERE / 'HISTORY_FAMILIES.json'
    if not path.exists():
        path.write_text(value)
    if path.read_text()!=value:
        raise ValueError('Frozen writer exposure audit changed')
    print(value)


if __name__ == '__main__':
    main()
