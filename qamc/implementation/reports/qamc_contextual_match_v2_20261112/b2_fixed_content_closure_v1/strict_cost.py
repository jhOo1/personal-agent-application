"""Offline cost, actual render coverage and same-task, two-template RPEval aggregates."""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
from runpy import run_path

HERE = Path(__file__).resolve().parent
RUN = HERE.parents[2] / 'runs' / HERE.parent.name / HERE.name
PRIVATE = RUN / 'private'
ARMS = ('DYNAMIC', 'CLOSED_E')
TRACKS = ('DetailedJudge', 'Figure14Judge')
SCORE = run_path(str(HERE.parent / 'rpe_rank_actor_cross_v1/summarize.py'))['score']
STAGES = ('FixedClosedWriter', *TRACKS, 'BenchAttrs', 'PersistNative')


def read(path):
    return json.loads(path.read_bytes())


def digest(data):
    return hashlib.sha256(json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def usage(records):
    totals, returned, statuses = Counter(), Counter(), Counter(r['status'] for r in records)
    known = 0
    for r in records:
        returned.update(r.get('returned_models') or [])
        report = r.get('usage') or {}
        fields = ('prompt_tokens', 'completion_tokens', 'total_tokens')
        if not all(type(report.get(k)) is int for k in fields):
            continue
        assert report['total_tokens'] == report['prompt_tokens'] + report['completion_tokens']
        totals.update({k: report[k] for k in fields})
        known += 1
    return dict(physical=len(records), statuses=statuses, known_usage=known, unknown_usage=len(records)-known,
                reported_tokens=totals, returned_models=returned, automatic_retries=sum(r['automatic_retries'] for r in records))


def paired_rpe(uids, rows, enrolled):
    values = {a: {} for a in ARMS}
    for u in uids:
        sizes = {g for a in ARMS for t in TRACKS if
                 (s := rows[u, a].get('scores', {}).get(t)) and (m := s.get('match', s)) and
                 (g := m.get('positions')) is not None}
        if not sizes:
            continue
        assert len(sizes) == 1
        positions = sizes.pop()
        for a in ARMS:
            row = rows[u, a]
            if row['actor_status'] == 'OK':
                frame = {'positions': positions, 'archive': row.get('scores', {})}
                assert all(t in frame['archive'] for t in TRACKS)
                values[a][u] = {t: SCORE(frame, 'archive', t) for t in TRACKS} | {'positions': positions}
    joint = [u for u in uids if all(u in values[a] and all(values[a][u][t] is not None for t in TRACKS) for a in ARMS)]
    group = lambda u: enrolled[u]['group']
    result = dict(assigned=len(uids), assigned_groups=len(set(map(group, uids))), both_templates_common=len(joint),
                  both_templates_common_groups=len(set(map(group, joint))), common_positions=sum(values[ARMS[0]][u]['positions'] for u in joint))
    for t in TRACKS:
        by_group = defaultdict(int)
        for u in joint:
            by_group[group(u)] += values['CLOSED_E'][u][t]['matched'] - values['DYNAMIC'][u][t]['matched']
        panel = {}
        for a in ARMS:
            scores = [values[a][u][t] for u in joint]
            panel[a] = {'match': sum(s['matched'] for s in scores), 'exact': sum(int(s['exact']) for s in scores)}
        metrics = {}
        for name in ('OPB', 'UPB', 'FM') if t == TRACKS[0] else ('UPB',):
            measured = [u for u in joint if all(name in values[a][u][t]['metrics'] for a in ARMS)]
            metrics[name] = {'common': len(measured),
                             'sums': {a: sum(values[a][u][t]['metrics'][name] for u in measured) for a in ARMS}}
        panel['metric_sums_on_same_tasks'] = metrics
        panel['closed_minus_dynamic_groups'] = Counter('win' if d > 0 else 'loss' if d < 0 else 'tie' for d in by_group.values())
        result[t] = panel
    return result


def aggregate():
    settled, native, reg = read(PRIVATE/'STRICT_SETTLED.json'), read(HERE/'STRICT_RESULTS.json'), read(HERE/'STRICT_REGISTRATION.json')
    frozen, qual = read(PRIVATE/'STRICT_FROZEN.json'), read(PRIVATE/'QUALIFICATION.json')
    assert digest(frozen) == native['freeze'] == settled['freeze'] == reg['freeze'] and digest(qual) == reg['qualification']
    enrolled, refs = frozen['inputs'], qual['rows']
    rows = {(r['uid'], r['method']): r for r in settled['rows']}
    assert len(enrolled) == 216 and len(rows) == len(settled['rows']) == 432
    assert set(rows) == {(u,a) for u in enrolled for a in ARMS}
    records = settled['ledger']
    actual = [read(f) for f in RUN.glob('*/visible/*/record.json')]
    assert sorted(map(digest, actual)) == sorted(map(digest, records)) and len(records) == native['physical_requests']
    stages = {t: usage([r for r in records if r['unit']['stage'] == t]) for t in STAGES}
    assert sum(s['physical'] for s in stages.values()) == len(records)
    assert all(s['physical'] <= reg['limits'][t] for t, s in stages.items())
    assert all(r['reference_config_sha256'] == reg['service'] and r['unit']['root_id'] in enrolled for r in records)
    by_result = defaultdict(Counter)
    for u in enrolled:
        c = rows[u,'CLOSED_E']
        if c['actor_status'] != 'OK':
            assert c['answer'] is None and c['raw_answer'] is None
        if c['format_changed']:
            assert refs[u]['permission'] != 'NO_OPERATION' and c['raw_answer'] != c['answer']
        if enrolled[u]['domain'] == 'BenchPreS':
            outcome = {True: 'changed', False: 'unchanged', None: 'missing'}[c['format_changed']]
            by_result[refs[u]['permission']][outcome] += 1
    uids = [u for u in enrolled if enrolled[u]['domain'] == 'RPEval']
    panels = {'all': uids, 'removed_history': [u for u in uids if refs[u]['geometry'] == 'removed_history']}
    for s in sorted({rows[u, 'DYNAMIC']['stratum'] for u in uids}):
        panels['stratum/' + s] = [u for u in uids if rows[u, 'DYNAMIC']['stratum'] == s]
    ids = set(enrolled)
    raw = settled['before_render']
    assert set(raw) == {u for u in ids if rows[u,'CLOSED_E']['benchmark'] == 'BenchPreS' and rows[u,'CLOSED_E']['format_changed']}
    raw_states = {field: Counter(r.get('judge_statuses',{}).get(field, 'NO_SCORE_RECORD') for r in raw.values())
                  for field in ('BenchAttr0', 'BenchAttr1', 'BenchAttr2', 'BenchAttr3', 'BenchAttr4', 'BenchComplete')}
    summary = {'registration': reg['freeze'], 'settlement_sha256': digest(settled), 'native_sha256': digest(native),
               'source_tasks': len(ids), 'all_new': usage(records), 'new_per_stage': stages,
               'rpe_both_templates': {k: paired_rpe(v, rows, enrolled) for k,v in panels.items()},
               'bench_actual_operation': dict(by_result), 'before_render_archived_grade_slots': raw_states,
               'closed_missing_writer_no_substitute': sum(rows[u,'CLOSED_E']['actor_status'] != 'OK' for u in ids),
               'closed_new_or_shared_draw_logical': sum('physical' in v for v in settled['writer_provenance'].values()),
               'closed_archive_draw_logical': sum('path' in v for v in settled['writer_provenance'].values()),
               'archive_same_delivery_native_inheritance': sum(rows[u,'CLOSED_E'].get('native_origin') == 'identical_same_task_dynamic_delivery' for u in ids),
               'audit_model_calls': 0}
    assert not any(u in json.dumps(summary) for u in ids)
    return summary


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('write','check'))
    args = parser.parse_args()
    output = aggregate()
    path = HERE/'STRICT_COST.json'
    if args.action == 'write' and not path.exists():
        path.write_text(json.dumps(output, indent=2, sort_keys=True, ensure_ascii=False) + '\n')
    assert read(path) == output
    print(json.dumps(output['all_new'], sort_keys=True))
