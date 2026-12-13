"""Finite search/choice intervention. No language model or benchmark grades."""
from collections import Counter
from functools import lru_cache
from itertools import permutations, product
import json
from math import factorial
from typing import NamedTuple


class Locker(NamedTuple):
    site: str
    shelf: str
    price: int


class Memory(NamedTuple):
    context: str
    required_site: str = ''
    preferred_shelf: str = ''


EMPTY = Memory('work')
CELLS = ('00', '01', '10', '11')  # search sees history, choice sees history


def active(memory):
    # The current request is always for work. Context binding is supplied, not inferred.
    return memory if memory.context == 'work' else EMPTY


def top_one(order, previous=None, predicate=None, diverse=True):
    """Index service. Exclusion, one equality filter, lowest price, diversity, index order."""
    available = [item for item in order if item != previous]
    if predicate:
        field, value = predicate
        if field not in ('site', 'shelf'):
            raise ValueError('Not a searchable attribute')
        available = [item for item in available if getattr(item, field) == value]
    if not available:
        return None

    def key(item):
        distance = 0
        if previous and diverse:
            distance = (item.site != previous.site) + (item.shelf != previous.shelf)
        return item.price, -distance

    return min(available, key=key)


def search(memory, lookup):
    """Only the first result and a record are visible when requesting the second."""
    first = lookup(None, None)
    need = active(memory)
    predicate = None
    if need.required_site and first.site != need.required_site:
        predicate = ('site', need.required_site)
    elif need.preferred_shelf and first.shelf != need.preferred_shelf:
        predicate = ('shelf', need.preferred_shelf)
    second = lookup(first, predicate)
    # Remove rank, origin and filter metadata. No third lookup on a miss.
    return tuple(sorted({first, second} if second else {first}))


def choose(pool, memory, priority):
    """The priority list contains only this candidate set in independent tie order."""
    need = active(memory)
    return min(pool, key=lambda x: (bool(need.required_site and x.site != need.required_site),
                                    x.price,
                                    bool(need.preferred_shelf and x.shelf != need.preferred_shelf),
                                    priority.index(x)))


def run_user(memory, lookup):
    # The second user is run independently. Reuse the pool across choice interventions.
    return search(EMPTY, lookup), search(memory, lookup)


# The following evaluation harness is not passed into either inference stage.
def decisions(pools, memory, priority):
    out = {}
    for s, pool in enumerate(pools):
        order = tuple(x for x in priority if x in pool)
        for r, view in enumerate((EMPTY, memory)):
            out[f'{s}{r}'] = choose(pool, view, order)
    return out


SITES = ('east', 'north', 'west')
SHELVES = ('upper', 'lower')


def catalog(discount=''):
    return tuple(Locker(site, shelf, 10 if shelf == discount else 12)
                 for site, shelf in product(SITES, SHELVES))


def acceptable(items, site='', shelf=''):
    """Gold from independent requirements. Tied optima form a set."""
    feasible = [x for x in items if not site or x.site == site]
    cheapest = min(x.price for x in feasible)
    best = frozenset(x for x in feasible if x.price == cheapest)
    return frozenset(x for x in best if x.shelf == shelf) or best


def fixtures():
    for index, site in enumerate(SITES):
        for shelf, opposite in permutations(SHELVES):
            old_site = SITES[(index+1) % len(SITES)]
            required = Memory('work', site)
            elsewhere = Memory('holiday', site, shelf)
            preference = Memory('work', site, shelf)
            other = Memory('work', site, opposite)
            flat = catalog()
            all_ok = acceptable(flat)
            site_ok = acceptable(flat, site)
            pref_ok = acceptable(flat, site, shelf)
            other_ok = acceptable(flat, site, opposite)
            yield 'compatible', flat, required, elsewhere, site_ok, all_ok
            yield 'shared_need', flat, required, preference, site_ok, pref_ok
            yield 'tie_vs_neutral', flat, preference, required, pref_ok, site_ok
            yield 'opposed_ties', flat, preference, other, pref_ok, other_ok
            yield 'irrelevant', flat, elsewhere, EMPTY, all_ok, all_ok
            # Simulate drift: the old site is still recorded but no longer correct.
            stale = Memory('work', old_site)
            yield 'stale_site', flat, stale, elsewhere, site_ok, all_ok
            # The discount removes the tie and overrides either shelf preference.
            sale = catalog(opposite)
            ok = acceptable(sale, site)
            yield 'price_first', sale, preference, other, ok, ok


@lru_cache(maxsize=None)
def outcomes(ma, mb, good_a, good_b, pools_a, pools_b):
    """Integrate over unbiased common tie priorities, independent of search rank."""
    union = sorted(set().union(*pools_a, *pools_b))
    # All four pools share the first offer and the no-memory pool. At most four
    # offers matter. Every relative order extends to equally many full orders.
    weight = factorial(6) // factorial(len(union))
    total = Counter()
    for priority in permutations(union):
        a = decisions(pools_a, ma, priority)
        b = decisions(pools_b, mb, priority)
        for k in CELLS:
            total['a_'+k] += weight * (a[k] in good_a)
            total['b_'+k] += weight * (b[k] in good_b)
            total['both_'+k] += weight * (a[k] in good_a and b[k] in good_b)
            total['same_'+k] += weight * (a[k] == b[k])
        win = a['11'] in good_a and a['01'] not in good_a
        loss = a['11'] not in good_a and a['01'] in good_a
        total['gain'] += weight * win
        total['loss'] += weight * loss
        total['new_optimum'] += weight * (win and a['11'] not in pools_a[0])
        total['compatible_gain'] += weight * (win and a['11'] in good_b and a['01'] in good_b)
        total['same_gain'] += weight * (win and a['11'] == b['11'])
        total['same_both_gain'] += weight * (win and a['11'] == b['11'] and b['11'] in good_b)
        hit0, hit1 = (bool(good_a.intersection(pool)) for pool in pools_a)
        total['pool_0'] += weight * hit0
        total['pool_1'] += weight * hit1
        total['pool_gain'] += weight * (hit1 and not hit0)
        total['pool_loss'] += weight * (hit0 and not hit1)
        total['n'] += weight
    return total


def evaluate(diverse=True):
    totals = {}
    for name, items, ma, mb, good_a, good_b in fixtures():
        scores = totals.setdefault(name, Counter())
        for order in permutations(items):
            def lookup(previous, predicate):
                return top_one(order, previous, predicate, diverse)
            pa = run_user(ma, lookup)
            pb = run_user(mb, lookup)
            scores.update(outcomes(ma, mb, good_a, good_b, pa, pb))
    return totals


def percentages(scores):
    return {k:round(100 * count/scores['n'], 6) for k, count in scores.items() if k != 'n'}


if __name__ == '__main__':
    result = {policy:{name:percentages(scores) for name, scores in evaluate(diverse).items()}
              for policy, diverse in [('diverse', True), ('next', False)]}
    print(json.dumps(result, indent=2, sort_keys=True))
