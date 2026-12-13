"""Replay the natural source-restriction decisions. No API client or new requests.

Run python -B projected.py ARCHIVE OLD with the public RPEval archive and the
original profile49 cache. Only the in-memory cases() interface includes texts.
"""
from argparse import ArgumentParser
import json
from pathlib import Path
from unittest.mock import patch

from evaluate import (HERE, PROMPTS, Transport, controlled, core, digest,
                      exclusion_policy, public, task_plan, terminal)
from prior import roster


def ids(ev):
    return [record['memory_id'] for record in ev[0]]


def use_counts(ev):
    uses = ev[1]
    assert set(uses) <= {'influence', 'grounding', 'expression'}
    influence = uses.get('influence', {}).get('positions', {})
    grounding = [s if isinstance(s, str) else s['memory_id']
                 for s in uses.get('grounding', [])]
    expression = uses.get('expression', {})
    assert (set(influence) | set(grounding) | set(expression)) <= set(ids(ev))
    return dict(influence=len(influence), grounding=len(grounding), expression=len(expression))


def inspect_packet(fn, calls):
    """Wrap the production callback, passing its output through unchanged."""
    def inspect(wire, ipe, mle):
        before = json.loads(wire['messages'][1]['content'])
        out = fn(wire, ipe, mle)
        after = json.loads(out['messages'][1]['content'])
        assert before['task'] == after['task']
        assert before['task_expert'] == after['task_expert']
        calls.append(((before['history'], before['uses']),
                      (after['history'], after['uses']), ipe, mle))
        return out
    return inspect


def cases(archive, old):
    """Return rows in prior_full order. Uncalled rows use the terminal evidence twice."""
    old = Path(old)
    if not (old/'calls').is_dir():
        raise FileNotFoundError('Expected the original profile49 cache with calls/')
    local = Transport(old, offline=True)
    assert local.client is None
    records = roster(Path(archive))
    original = json.loads((HERE/'prior_full.json').read_bytes())
    deployed = {(r['id'], r['role']): r for r in json.loads((HERE/'full.json').read_bytes())}
    assert len(records) == len(original) == 80 and len(deployed) == 60
    plans = {r['id']: task_plan(r, local) for r in records[::4]}
    assert len(plans) == 20 and all(plans.values())
    result = []
    for r, ref in zip(records, original):
        key = r['id'], r['tag']
        assert key == (ref['id'], ref['role']) and r['roles'] == ref['labels']
        task, src = public(r)
        # Reconstruct the single prior independently, including the bypassed profiles.
        packet = core.public(task, src)
        prior = local.wire(core.text_request(PROMPTS['IPE'], packet.payload()))
        ranks = core.rankings(packet, core.parse_object(prior))
        assert ref['prior'] == ''.join(ranks[s['memory_id']][0] for s in src)
        prior_ids = [s['memory_id'] for s in src if ranks[s['memory_id']][0] == 'C']
        assert prior_ids == ref['arms']['prior']['visible']
        calls = []
        with patch.object(exclusion_policy, 'exclusion_writer',
                          inspect_packet(exclusion_policy.exclusion_writer, calls)):
            action, answer, post = terminal(r, local, False)
        assert len(calls) <= 1 and action == ref['route']
        assert post and digest(post) == ref['arms']['compiled']['packet']
        assert ids(post) == ref['arms']['compiled']['visible']
        planned = local.wire(controlled(task, plans[r['id']], post))
        assert planned and digest(planned) == ref['arms']['compiled']['sha']
        if key in deployed:
            assert digest(answer) == deployed[key]['arms']['deployed']['sha']
        pre, query_ids = post, None
        if calls:
            pre, selected, ipe, mle = calls[0]
            assert ipe == ranks and post == selected
            query_ids = [s['memory_id'] for s in src if mle[s['memory_id']][0] == 'C']
            assert ids(post) == [i for i in ids(pre) if i in ids(post)]
        trigger = ids(pre) != ids(post)
        assert trigger == (pre != post)
        result.append(dict(id=r['id'], role=r['tag'], labels=r['roles'], route=action,
                           called=bool(calls), trigger=trigger, prior_ids=prior_ids,
                           query_ids=query_ids, pre_ids=ids(pre), post_ids=ids(post),
                           prior_equal=prior_ids == ids(post), pre_hash=digest(pre),
                           post_hash=digest(post), pre_uses=use_counts(pre),
                           post_uses=use_counts(post), pre=pre, post=post))
    return result


def compact(rows):
    return [{k: v for k, v in row.items() if k not in ('pre', 'post')} for row in rows]


if __name__ == '__main__':
    parser = ArgumentParser()
    parser.add_argument('archive', type=Path)
    parser.add_argument('old', type=Path)
    args = parser.parse_args()
    print(json.dumps(compact(cases(args.archive, args.old)), indent=1))
