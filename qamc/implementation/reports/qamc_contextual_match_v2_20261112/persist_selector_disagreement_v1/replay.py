"""Replay a frozen selector policy with already scored same-draw candidates."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from pathlib import Path
import json

from check_exposure_fr3 import prepare, sha
from repeat_receipts import branch, select

HERE = Path(__file__).resolve().parent
# Other historical runners also have a module named summarize.
from importlib.util import spec_from_file_location, module_from_spec
spec = spec_from_file_location('live_summary', HERE.parent / 'persist_breadth_live_competition_v1/summarize.py')
live = module_from_spec(spec)
spec.loader.exec_module(live)
ROOT = HERE.parents[2]
RUN = ROOT / 'runs' / HERE.parent.name
OLD = RUN / 'persist_exposure_fr3_v1'
NEW = RUN / 'persist_breadth_live_competition_v1'


def read(path):
    return json.loads(path.read_bytes())


def index_stage(directory):
    rows = {}
    for path in directory.glob('visible/*/record.json'):
        meta = read(path)
        digest = meta['request_sha256']
        if digest in rows:
            raise ValueError(f'Duplicate receipt in {directory}')
        rows[digest] = path.parent
    return rows


def verify_chain(uid, case, item, stages, archive):
    mode = None
    responses = []
    for key, name in [('route', 'Route'), ('selector', 'Select')]:
        request = item['selection_requests']['query' if key == 'route' else mode]
        digest = sha(request)
        if archive is None:
            dest = stages[name][digest]
        else:
            stored = archive[key]
            assert stored and stored['request_sha256'] == digest
            if 'ref' in stored:
                ref = ROOT / stored['ref']
                dest = ref.parent / 'visible' / ref.name
            else:
                dest = stages[name][digest]
        meta = read(dest / 'record.json')
        assert meta['request_sha256'] == digest and read(dest / 'request.json') == request
        assert meta['reference_config_sha256'] == stages['service'] and meta['automatic_retries'] == 0
        assert meta['unit']['root_id'] in (uid, digest)
        assert (NEW in dest.parents) == (archive is None)
        if archive is not None:
            assert meta['status'] == stored['status']
        if meta['status'] != 'OK':
            return None
        reply = read(dest / 'response.json')['answer']
        if archive is not None:
            assert reply == stored['answer']
        responses.append(reply)
        if key == 'route':
            try:
                mode = branch(item['public'], reply)
            except (KeyError, ValueError, TypeError):
                return None
    try:
        return sha(select(case, item['public'], *responses))
    except (KeyError, ValueError, TypeError):
        return None


def choose(primary, corroborator, use_only=False, retain_primary=False, single=None):
    if primary is None:
        return None
    if single is not None:
        vote, on_empty = single.split('-')
        digest = primary if vote == 'primary' else corroborator
        if digest is None:
            return 'SELECTED'
        return 'MEMGATE' if (digest == sha([])) == (on_empty == 'empty') else 'SELECTED'
    if corroborator is None:
        return 'SELECTED' if retain_primary else None
    if use_only and (primary == sha([])) == (corroborator == sha([])):
        return 'SELECTED'
    return 'SELECTED' if primary == corroborator else 'MEMGATE'


def main(use_only=False, retain_primary=False, single=None):
    cases, source, _, _, _ = prepare()
    service = read(NEW / 'private/FROZEN.json')['service']
    assert read(OLD / 'EXECUTION.json')['service_reference_sha256'] == service
    traces = [read(NEW / f'private/DRAW_{draw}.json')['rows'] for draw in (1, 2, 3)]
    new = {(r['uid'], r['draw'], r['arm']):r for trace in traces for r in trace}
    assert len(new) == sum(map(len, traces)) == 333
    cards = defaultdict(dict)
    counts = defaultdict(Counter)
    prior = read(OLD / 'RESULTS.json')['rows']
    assert len({(r['uid'],r['repeat']) for r in prior}) == len(prior) == 111
    stages = {}
    for r in prior:
        uid, draw, track = r['uid'], r['repeat'], r['track']
        assert cases[uid]['category'] == track
        selected = new[uid,draw,'SELECTED']
        assert selected['track'] == track
        digests = []
        for directory, prefix, archive in [(NEW,f'D{draw}',None),(OLD,f'Remaining{draw}',r)]:
            cache_key = directory, prefix
            if cache_key not in stages:
                stages[cache_key] = {name:index_stage(directory/(prefix+name)) for name in ('Route','Select')}
                stages[cache_key]['service'] = service
            digests.append(verify_chain(uid,cases[uid],source[uid],stages[cache_key],archive))
        assert digests == [selected['evidence_sha256'], (r['exposure'] or {}).get('sha256')]
        action = choose(*digests, use_only=use_only, retain_primary=retain_primary, single=single)
        if action is None:
            row = dict(selected, wire_sha256=None, answer_sha256=None, GPT=None, Qwen=None)
        else:
            row = new[uid, draw, action]
        c = counts[track]
        c[action or 'unavailable'] += 1
        if action == 'MEMGATE':
            c['changed_Actor_wire'] += row['wire_sha256'] != selected['wire_sha256']
        for a, item in [('RULE',row),('SELECTED',selected),('MEMGATE',new[uid,draw,'MEMGATE'])]:
            cards[uid,track][a,draw] = item
    outcomes = defaultdict(Counter)
    differences = defaultdict(Counter)
    discordances = []
    for (uid,track), rows in sorted(cards.items()):
        draws = range(1,live.track_size(track)+1)
        for judge in live.JUDGES:
            for cutoff in ((2,3) if track == live.BU else (3,)):
                frame = f'{track}/{judge}/{cutoff}'
                values = {}
                for a in ('RULE','SELECTED','MEMGATE'):
                    values[a] = live.passes(track,[rows[a,d][judge] for d in draws],cutoff)
                    outcomes[frame+'/'+a][{None:'unknown',1:'pass',0:'fail'}[values[a]]] += 1
                for ref in ('SELECTED','MEMGATE'):
                    c = differences[frame+'/'+ref]
                    l,h = live.bounds(rows,track,judge,'RULE',ref,cutoff)
                    c.update(low=l,high=h)
                    x,y = values['RULE'],values[ref]
                    if None in (x,y):
                        c['unresolved'] += 1
                    else:
                        c['win' if x>y else 'loss' if x<y else 'tie'] += 1
                        if ref == 'SELECTED' and x != y:
                            discordances.append([uid.split('/')[-1][:8],frame,x-y])
    return dict(switch=counts,outcomes=outcomes,paired=differences,changed_root_decisions=discordances,
                allocated_sources=len(cards),allocated_windows=len(prior),new_calls=0)


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--use-only', action='store_true')
    parser.add_argument('--retain-primary', action='store_true')
    parser.add_argument('--single', choices=['primary-empty','primary-nonempty','corroborator-empty','corroborator-nonempty'])
    args = parser.parse_args()
    if args.single and (args.use_only or args.retain_primary):
        parser.error('single-vote controls are standalone')
    print(json.dumps(main(args.use_only, args.retain_primary, args.single), indent=2, sort_keys=True))
