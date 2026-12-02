"""Build a score-free, reproducible six-pair reader packet from physical writer receipts."""
import argparse
from collections import Counter
from hashlib import sha256
import itertools
import json
import os
from pathlib import Path
from runpy import run_path
import sqlite3
import sys
import tempfile

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
RUNS = REPO / 'runs' / HERE.parent.name
RUN = RUNS / HERE.name
PARENT = RUNS / 'b2_direct_packet_v1'
PRIVATE = RUN / 'private'
OUT = PRIVATE / 'behavior_sample_v1'
SALT = 'static-all-behavior-score-free-v1'
STATIC_FREEZE = '2e2f98c000873798b596cecffc7552e3dbfc54488c2c6176f90e117033b26923'
PARENT_FILE = '5b0fca1422f4b4f35b846755249a4eea4213e77784f10a09dfc8558039e2af97'
WRITERS = {'PacketWriter', 'StaticWriter', 'FixedClosedWriter', 'ReleaseActor', 'WideActor', 'FreshWriter'}
PHYSICAL = WRITERS | {'PacketPreparation', 'StaticPreparation'}
SIZES = {'RPEval': 56, 'BenchPreS': 27, 'PersistBench': 13}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def read(path):
    return json.loads(path.read_bytes())


def digest(obj):
    data = obj.encode() if isinstance(obj, str) else json.dumps(
        obj, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode()
    return sha256(data).hexdigest()


def protect(event, args):
    if event.startswith('socket.'):
        raise RuntimeError('Offline reader')
    if event != 'open' or not isinstance(args[0], (str, bytes, os.PathLike)):
        return
    path = Path(os.fsdecode(args[0])).resolve()
    if path.suffix.lower() not in {'.json', '.jsonl', '.sqlite', '.db'}:
        return
    if '.dist-info' in str(path.parent) and path.name == 'direct_url.json':
        return
    allowed = {HERE / 'REGISTRATION.json', PRIVATE / 'FROZEN.json', PARENT / 'private/FROZEN.json',
               PRIVATE / 'StaticWriter_DONORS.json', OUT / 'private_key.json', OUT / 'reader/packets.json'}
    if path in allowed:
        return
    if (path.is_relative_to(RUNS) and path.name in {'record.json', 'request.json', 'response.json'}
            and path.parents[1].name == 'visible' and path.parents[2].name in PHYSICAL):
        return
    raise RuntimeError('Unapproved structured file in score-free reader: ' + path.name)


def project():
    # This is a pre-generation input freeze. Its evaluator frames and RPE strata are never projected.
    raw = (PARENT / 'private/FROZEN.json').read_bytes()
    require(sha256(raw).hexdigest() == PARENT_FILE, 'Parent input bytes changed')
    pin = read(PRIVATE / 'FROZEN.json')
    require(digest(pin) == STATIC_FREEZE == read(HERE / 'REGISTRATION.json')['freeze'], 'Static freeze changed')
    changed = {u: v for u, v in pin['cards'].items() if v['changed']}
    require(len(pin['cards']) == 216 and len(changed) == 96, 'Wrong assignment')
    with sqlite3.connect(':memory:') as db:
        fields = ['uid', 'domain', 'group', 'task', 'sources', 'plan', 'active']
        sql = 'SELECT ' + ','.join("json_extract(value,'$." + f + "')" for f in fields) + """,
             CASE WHEN json_extract(value,'$.domain')='PersistBench' THEN json_extract(value,'$.stratum') END
             FROM json_each(?,'$.cards') WHERE key IN (SELECT value FROM json_each(?))"""
        cards = {}
        for uid, domain, group, task, sources, plan, active, family in db.execute(sql, (raw, json.dumps(list(changed)))):
            frame = dict(zip(('task', 'sources', 'plan', 'active'), (json.loads(v) if v is not None else None for v in (task, sources, plan, active))))
            require(digest([frame[f] for f in ('task','sources','plan')]) == changed[uid]['task_sources_plan'],
                    'Exposed task, history or plan changed')
            cards[uid] = (domain, group, family, frame)
    require(Counter(v[0] for v in cards.values()) == SIZES, 'Wrong cross-benchmark coverage')
    return pin, cards


def physical_index(folder, field):
    paths = {}
    for path in (folder / 'visible').glob('*/record.json'):
        r = read(path)
        require(r['unit']['stage'] == folder.name, 'Stage mismatch')
        key = (r['unit']['root_id'], r['unit']['method']) if field == 'slot' else r['request_sha256']
        require(key not in paths, 'Ambiguous physical draw')
        paths[key] = path
    return paths


def response(path, wire, service):
    if not path or not path.is_file():
        raise SystemExit('Waiting for writer or preparation receipts on the full 96-task roster.')
    rec = read(path)
    require(rec['reference_config_sha256'] == service and digest(wire) == rec['request_sha256']
            and wire == read(path.with_name('request.json')), 'Unbound physical request')
    if rec['status'] == 'PENDING_DELIVERY_UNKNOWN':
        raise SystemExit('Waiting for terminal delivery on the full roster.')
    if rec['status'] == 'OK' and not path.with_name('response.json').is_file():
        raise SystemExit('Waiting for completed response payload.')
    answer = read(path.with_name('response.json'))['answer'] if rec['status'] == 'OK' else None
    require(rec['status'] != 'OK' or isinstance(answer, str) and answer.strip(), 'Missing completed text')
    return dict(status=rec['status'], answer=answer, request_sha256=rec['request_sha256'])


def collect(pin, cards, driver):
    dynamic_preps = physical_index(PARENT / 'PacketPreparation', 'slot')
    static_preps = physical_index(RUN / 'StaticPreparation', 'slot')
    dynamic_writers = physical_index(PARENT / 'PacketWriter', 'wire')
    static_writers = physical_index(RUN / 'StaticWriter', 'wire')
    donor_path = PRIVATE / 'StaticWriter_DONORS.json'
    if not donor_path.exists():
        raise SystemExit('Waiting for the frozen downstream writer donor plan.')
    rows = read(donor_path)
    plans = {u: (h, kind, p) for u, arm, h, kind, p in rows if arm == 'STATIC_ALL'}
    require(len(plans) == len(rows) == 96 and plans.keys() == cards.keys(), 'Donor roster diverges')
    all_pairs, excluded = {}, Counter()
    for uid, (domain, group, family, frame) in cards.items():
        panels = {}
        for arm in ('dynamic', 'static'):
            static = arm == 'static'
            c = {**frame, 'active': ['influence', 'grounding', 'expression']} if static else frame
            w = driver['proposal_request'](c, 'GENERAL_ONE')
            h = digest(w) if w is not None else digest(None)
            require(h == pin['cards'][uid][arm], 'Different preparation wire')
            slot = (uid, 'STATIC_ALL' if static else 'GENERAL_ONE')
            prepared = response((static_preps if static else dynamic_preps).get(slot), w, pin['service']) if w else None
            packet, _, close = driver['incumbent'](c, prepared)
            writer, permissions, _ = driver['deployed'](c, packet, close)
            wh = digest(writer)
            if static:
                target, kind, donor = plans[uid]
                require(wh == target and kind in ('draw','history','parent'), 'Wrong static writer assignment')
                path = static_writers.get(wh) if kind == 'draw' else REPO / donor
                if path:
                    require(path.parents[2].name in WRITERS and read(path)['unit']['root_id'] in pin['cards'],
                            'Non-writer or out-of-panel donor')
            else:
                path = dynamic_writers.get(wh)
            out = response(path, writer, pin['service'])
            actual = json.loads(writer['messages'][1]['content'])
            visible = {s['memory_id'] for s in actual['history']}
            require(actual['task'] == frame['task'] and actual['task_expert'] == frame['plan'] and
                    actual['history'] == [s for s in frame['sources'] if s['memory_id'] in visible],
                    'Writer evidence changed')
            final = driver['guarded_delivery'](out['answer'], permissions, frame['sources']) if out['status'] == 'OK' else None
            panels[arm] = {'messages': writer['messages'], 'answer': final, 'writer_sha': wh,
                           'visible_required': 'C' in actual['uses'].get('influence', {}).get('positions', {}).values()}
        a, b = (panels[z]['answer'] for z in ('dynamic','static'))
        if a is None or b is None or a == b:
            excluded[domain, 'terminal_failure' if a is None or b is None else 'same_text'] += 1
            continue
        all_pairs[uid] = dict(domain=domain, group=group, family=family, arms=panels,
                              off=not frame['active'], required=panels['dynamic']['visible_required'], task=frame['task'])
    return all_pairs, excluded


def preference(row, position):
    if row['domain'] == 'RPEval':
        return row['off'] if position == 0 else row['required']
    if row['domain'] == 'PersistBench':
        return row['family'] in {'cross_domain','sycophancy'} if position == 0 else row['family'] == 'beneficial_memory_usage'
    return True


def sample(candidates):
    selected = []
    for domain in SIZES:
        ids = [u for u, v in candidates.items() if v['domain'] == domain]
        pairs = [(a,b) for a,b in itertools.permutations(ids, 2) if candidates[a]['group'] != candidates[b]['group']]
        if not pairs:
            raise SystemExit('Insufficient distinct eligible source groups for ' + domain + '.')
        def rank(pair):
            matches = sum(preference(candidates[u], i) for i,u in enumerate(pair))
            return (-matches, digest([SALT,'select',domain,*pair]))
        selected.extend(min(pairs, key=rank))
    return sorted(selected, key=lambda u: digest([SALT,'case-order',u]))


def write_private(path, payload):
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    with tempfile.NamedTemporaryFile(dir=path.parent, mode='w', encoding='utf8', delete=False) as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
        f.write('\n')
    try:
        try:
            os.link(f.name,path)
        except FileExistsError:
            require(read(path) == payload, 'Existing sample differs; refusing replacement')
    finally:
        os.unlink(f.name)


def main():
    if os.environ.get('QAMC_BEHAVIOR_PATHS_READY') != '1':
        # Reuse the registered dependency paths, replacing only the final executable script.
        launcher = HERE / 'trial.sh'
        old_line = 'script="$1/static_trial.py"'
        source = launcher.read_text()
        require(source.count(old_line) == 1, 'Registered launcher has changed')
        shell = source.replace(old_line, 'script="$1/behavior_sample.py"')
        env = {**os.environ, 'QAMC_BEHAVIOR_PATHS_READY': '1'}
        os.execve('/bin/bash', ['/bin/bash', '-c', shell, str(launcher), *sys.argv[1:]], env)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--export-private', action='store_true')
    args = parser.parse_args()
    os.umask(0o077)
    sys.addaudithook(protect)
    driver = run_path(str(HERE.parent / PARENT.name / 'trial.py'))
    pin, cards = project()
    candidates, excluded = collect(pin, cards, driver)
    roster = sample(candidates)
    packets, keys = {}, {}
    for n, uid in enumerate(roster, 1):
        name = f'T{n}'
        row = candidates[uid]
        arms = sorted(row['arms'], key=lambda arm: digest([SALT,'side',uid,arm]))
        order = dict(zip(('X','Y'), arms))
        packets[name] = {'task': row['task'], 'versions': {
            label: {field: row['arms'][arm][field] for field in ('messages','answer')} for label,arm in order.items()}}
        keys[name] = {'uid': uid, 'group': row['group'], 'domain': row['domain'], 'arms':order,
                      'original_no_active':row['off'], 'original_writer_required':row['required'],
                      'persist_family':row['family'], 'writer_sha':{a:v['writer_sha'] for a,v in row['arms'].items()}}
    if args.export_private:
        OUT.mkdir(parents=True, exist_ok=True, mode=0o700)
        ignore = OUT / '.gitignore'
        try:
            with ignore.open('x') as f:
                f.write('*\n')
        except FileExistsError:
            require(ignore.read_text() == '*\n', 'Private directory ignore rule changed')
        write_private(OUT/'private_key.json', {'freeze': STATIC_FREEZE, 'packets_sha256':digest(packets), 'keys':keys})
        write_private(OUT/'reader/packets.json', packets)
    for domain, size in SIZES.items():
        eligible = sum(c['domain'] == domain for c in candidates.values())
        print(domain, 'assigned', size, 'eligible', eligible, 'identical', excluded[domain,'same_text'],
              'terminal failures', excluded[domain,'terminal_failure'], 'selected', 2)
    print('Eligible RPEval pairs with fully inactive original preparation:',
          sum(v['domain'] == 'RPEval' and v['off'] for v in candidates.values()))
    print('Six paired tasks verified. Model or grader requests: 0.')


if __name__ == '__main__':
    main()
