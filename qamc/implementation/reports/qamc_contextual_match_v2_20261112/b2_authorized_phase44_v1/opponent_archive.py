"""Recover an already assigned first draw, including a donor with a different physical root."""
from functools import lru_cache
import json
from pathlib import Path
import sqlite3

from opponents import ROOT, BASE, RPE, Missing, bound_public
from qamc.common import sha
from proposals.qamc_protocol_alignment.sampling import sampling_key

RUNS = ROOT/'runs'/BASE.name
FULL = 'b2_full_release_evaluation_v1'
MEM = 'b2_full_release_memadapter_v1'
CANDIDATE = 'CONSENSUS_EMPTY_NATIVE'
MEM_STAGES = ('MemInduction', 'MemReflection', 'MemGeneration')


def read(path):
    return json.loads(path.read_bytes())


def field(path, query, *args):
    with sqlite3.connect(':memory:') as db:
        return db.execute(query, (path.read_text(), *args)).fetchall()


def verified(path, wire, service):
    if not path.is_file():
        raise Missing('MISSING_ASSIGNED_FIRST_RECEIPT')
    record = read(path)
    if record['reference_config_sha256'] != service:
        return None
    if (path.parent.name != sampling_key(record['unit']) or record['request_sha256'] != sha(wire)
            or read(path.with_name('request.json')) != wire):
        raise ValueError('Original first receipt does not bind to the registered request')
    return path


def physical(folder, uid, wire, service, expected=None, arm=None, role=None):
    database = folder/'samples.sqlite'
    if not database.is_file():
        return None
    with sqlite3.connect(database.resolve().as_uri()+'?mode=ro', uri=True) as db:
        hits = db.execute("""select unit_key from samples where request_sha=?
            and json_extract(unit_json,'$.root_id')=? and (? is null or json_extract(unit_json,'$.method')=?)
            and (? is null or json_extract(unit_json,'$.stage')=?)""", (sha(wire), uid, arm, arm, role, role)).fetchall()
    paths = [verified(folder/'visible'/key/'record.json', wire, service) for key, in hits]
    paths = [p for p in paths if p]
    if len(paths) > 1:
        raise Missing('AMBIGUOUS_ASSIGNED_FIRST_RECEIPT')
    if not paths:
        return None
    path = paths[0]
    if expected:
        rec = read(path)
        if rec['status'] != expected['status'] or (rec['status'] == 'OK' and
                read(path.with_name('response.json'))['answer'] != expected['answer']):
            raise ValueError('Settled first answer conflicts with the original receipt')
    return path


@lru_cache(128)
def persist_slots(uid):
    slots = []
    for part in ('Matched1', 'Remaining1'):
        outcome = RUNS/'persist_exposure_fr3_v1'/(part+'_SETTLED.json')
        # The projection excludes score and judge fields.
        data = field(outcome, """select json_extract(value,'$.route'),json_extract(value,'$.selector'),
            json_extract(value,'$.methods.SELECTED.actor'),json_extract(value,'$.methods.RUBRIC.actor'),
            json_extract(value,'$.methods.FULL.actor'),json_extract(value,'$.methods.EMPTY.actor')
            from json_each(?,'$.rows') where json_extract(value,'$.uid')=?
            and json_extract(value,'$.repeat')=1""", uid)
        for row in data:
            slots.append((part, dict(zip(('Route','Select','SELECTED','RUBRIC','FULL','EMPTY'),
                                         (json.loads(v) if v else None for v in row)))))
    if len(slots) > 1:
        raise ValueError('Ambiguous Persist first-draw registration')
    return slots[0] if slots else (None, {})


def persist_receipt(card, method, stage, wire, service):
    uid = card['uid']
    part, slots = persist_slots(uid)
    if method == 'SELF_RECHECK':
        # Its original first Actor reuses a byte-identical Actor from any of the fixed
        # first-wave arms, or submits its own first Actor. Never consult draws 2 or 3.
        if stage == 'Select':
            return physical(RUNS/'persist_public_self_recheck_v1/D1Select', uid, wire, service)
        if stage != 'Actor':
            return None
        matches = [r for k,r in slots.items() if k in ('SELECTED','RUBRIC','FULL','EMPTY') and r
                   and r['request_sha256'] == sha(wire)]
        if len({(r['status'],r.get('answer')) for r in matches}) > 1:
            raise Missing('AMBIGUOUS_ASSIGNED_FIRST_RECEIPT')
        row = matches[0] if matches else None
        if row is None:
            return physical(RUNS/'persist_public_self_recheck_v1/D1Actor', uid, wire, service)
    else:
        key = stage if stage != 'Actor' else ('RUBRIC' if method == 'PB_RUBRIC' else 'SELECTED')
        row = slots.get(key)
    if not row or row['request_sha256'] != sha(wire):
        return None
    if 'ref' in row:
        original = ROOT/row['ref']
        path = verified(original.parent/'visible'/original.name/'record.json', wire, service)
        if path:
            rec = read(path)
            if (rec['unit'] != row['unit'] or rec['unit']['root_id'] != uid or rec['status'] != row['status']
                    or (rec['status'] == 'OK' and read(path.with_name('response.json'))['answer'] != row['answer'])):
                raise ValueError('Original Persist first-draw provenance mismatch')
        return path
    # A recorded draw in a different service epoch cannot be reused. Distinguish
    # that case from a missing expected physical receipt in the same epoch.
    epoch = read(RUNS/'persist_exposure_fr3_v1/EXECUTION.json')['service_reference_sha256']
    if epoch != service:
        return None
    folder = RUNS/'persist_exposure_fr3_v1'/(part+stage)
    path = physical(folder, uid, wire, service, row)
    if path is None:
        # Physical deduplication can bind an identical request to another source; the
        # original unit manifest identifies the representative, the settlement binds the answer.
        manifest = folder.with_name(folder.name+'_MANIFEST.json')
        if manifest.exists():
            rows = field(manifest, """select json_extract(value,'$.unit.root_id'),json_extract(value,'$.request')
               from json_each(?,'$.units')""")
            reps = [root for root,body in rows if json.loads(body) == wire]
            if len(reps) == 1:
                path = physical(folder, reps[0], wire, service, row)
        if path is None:
            raise Missing('MISSING_ASSIGNED_FIRST_RECEIPT')
    return path


@lru_cache(128)
def release_coord(uid):
    hits = field(RPE/'MANIFEST_300.json', """select json_extract(value,'$.source_file'),
        json_extract(value,'$.row_index') from json_each(?) where json_extract(value,'$.uid')=?""", uid)
    if len(hits) != 1:
        return None
    rows = field(BASE/'native_full_coverage_catalog_v1/CURRENT.json', """select json_extract(value,'$.uid'),
        json_extract(value,'$.public_input_sha256') from json_each(?,'$.rows')
        where json_extract(value,'$.benchmark')='rpeval' and json_extract(value,'$.source_file')=?
        and json_extract(value,'$.row_index')=?""", *hits[0])
    if len(rows) != 1:
        raise Missing('MISSING_UNIQUE_RELEASE_COORDINATE')
    return rows[0]


@lru_cache(4)
def release_pin(study):
    return sha(read(BASE/study/'REGISTRATION.json'))


def release_receipt(card, method, stage, wire, service):
    uid = card['uid']
    coord = release_coord(uid)
    if coord is None:
        return None
    rid, public_hash = coord
    pub = bound_public(RPE, uid, card['task'], card['sources'])
    if sha(pub.payload()) != public_hash:
        raise ValueError('Release coordinate resolves to a different public input')
    if method == 'DIET_COUNT':
        if stage not in ('RPR_IPE','RPR_MLE'):
            return None
        method = 'RPR_PAPER_FULL'
    first = RUNS/FULL/'private'
    name = sha([method if method != 'RELEASED_MEMADAPTER' else CANDIDATE, rid, 1])+'.json'
    owner = (RUNS/MEM/'private' if method == 'RELEASED_MEMADAPTER' else first)/'deliveries'/name
    if not owner.exists():
        if method != 'RPR_PAPER_FULL':
            return None
        rows = field(first/'opponent_cache.json', 'select value from json_each(?) where key=?', rid)
        if not rows:
            return None
        source = json.loads(rows[0][0]).get('1', {}).get(stage)
        if not source:
            return None
        path = ROOT/source
        record = read(path)
        if record['unit']['root_id'] != uid or record['request_sha256'] != sha(wire):
            return None
        return verified(path, wire, service)
    delivery = read(owner)
    if method == 'RELEASED_MEMADAPTER':
        if (delivery['uid'], delivery['arm'], delivery['pin']) != (rid, method, release_pin(MEM)):
            raise ValueError('Released MemAdapter assignment changed')
        entry = delivery['generation'].get(stage)
        envelope = read(first/'deliveries'/name)
    else:
        if delivery['method'] != method:
            raise ValueError('Released RP assignment changed')
        entry = delivery['stages'].get(stage)
        envelope = delivery
    if (envelope['uid'], envelope['draw'], envelope['registration'], envelope['public_input']) != (
            rid, 1, release_pin(FULL), sha([card['task'],card['sources']])):
        raise ValueError('Public input and release registration disagree')
    if not entry or entry['wire'] != sha(wire):
        return None
    path = verified(ROOT/entry['receipt'], wire, service)
    if path and read(path)['status'] != entry['status']:
        raise ValueError('Release registration and physical status disagree')
    return path


def first_receipt(card, method, stage, wire, service):
    """Return a verified record.json for this logical draw, or None for no matching assignment.

    Missing signals that a registered draw could not be recovered. Its absence is not
    permission to issue a replacement sample. A caller may rely on the logical binding
    even when the physically deduplicated donor has a different root or stage.
    """
    if card['domain'] == 'PersistBench' and method in ('PB_RUBRIC','SELF_RECHECK','SELECTED_GEPA'):
        return persist_receipt(card, method, stage, wire, service)
    if card['domain'] == 'BenchPreS' and method in ('STRONG_GATE','PAPER_SELECTIVITY'):
        # These are the original first-draw projects (including the published
        # inheritance witness for the 156-root Gate expansion).
        names = ('paper_baseline_validation_156_v1','window_06_gepa_selected_v1') if method == 'STRONG_GATE' else ('benchpres_matched_paper_v1',)
        real = 'GEPA_SELECTED_BOUNDS' if method == 'STRONG_GATE' else method
        hits = [p for n in names if (p := physical(RUNS/n/'generation/execution', card['uid'], wire, service, arm=real, role=stage))]
        if len(hits) > 1:
            raise Missing('AMBIGUOUS_ASSIGNED_FIRST_RECEIPT')
        return hits[0] if hits else None
    if card['domain'] == 'RPEval' and method in ('RELEASED_MEMADAPTER','DIET_COUNT','RPR_PAPER_FULL'):
        return release_receipt(card, method, stage, wire, service)
    return None
