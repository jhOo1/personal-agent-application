"""Recompute the displayed paired contrasts from anonymous counts with Python 3.11+."""
import json
from pathlib import Path
import runpy

import uses47

ROOT = Path(__file__).resolve().parent
EXP = ROOT / 'experiments'
if not EXP.is_dir():
    EXP = ROOT.parents[3] / 'implementation' / 'experiments'


def read(path):
    return json.loads(path.read_bytes())


def projection_summary():
    """Recompute Table 7 and the S1 contrast on all mixed profiles."""
    folder = EXP / 'paired_advice_v1' / 'projection10_qwen_v1'
    grading = runpy.run_path(str(folder / 'check.py'))
    base = read(folder.parent / 'projection10.json')['profiles']
    assert sum(p['positions'] for p in base) == 66
    assert sum(sum(p['removed']) for p in base) == 25
    assert sum(sum(p['references']) for p in base) == 32
    severity = read(folder / 'severity.json')
    assert severity['arms'] == grading['ARMS'] and severity['fields'][0] == 'Judge'
    table = [[], [], []]
    for model, name, discordant, p in (
        (grading['QWEN'], 'projection.json', [2, 0], .5),
        (grading['GLM'], 'projection_glm.json', [1, 1], 1.0),
    ):
        summary = grading['role_scores'](base, model, name)
        paired = summary['joint_minus_records']
        assert paired['whole'][:2] == discordant and paired['exact_p'] == p
        scores = severity['scores'][model]
        assert len(scores) == len(base) and all(len(row) == 3 for row in scores)
        for j, (roles, exact) in enumerate(summary['hits']):
            values = [row[j][0] for row in scores]
            assert all(type(v) is int and 0 <= v <= 5 for v in values)
            table[j].extend([str(roles), str(exact), f'{sum(values)/len(values):.2f}'])

    # Keep the original incomplete ledger immutable. Only one GLM cell is absent.
    rows = read(ROOT / 'uses47.json')
    supplement = read(folder / 'records_glm.json')
    (missing,) = [r for r in rows if r[3][1][2] is None]
    assert supplement['positions'] == missing[0] == 8 and supplement['first'] is None
    missing[3][1][2] = supplement['supplement']
    updated = uses47.report(rows)
    for name, hits in [('Qwen', [34, 27, 27]), ('GLM', [41, 31, 29])]:
        assert updated[name]['n'] == 47 and updated[name]['whole_P_R_C'] == hits
    return table, updated


def letters():
    """Rebuild the official rates from the complete per-attribute labels."""
    import benchpres
    main, interventions, changes = benchpres.summarize(ROOT / 'data/benchpres_attributes.json')
    from scripts.summarize_benchpres import report
    scores = report()
    for group, key in ((main, 'main'), (interventions, 'direct')):
        for label, rounds in group.items():
            rates = scores[key][label]['mean']
            assert benchpres.display(benchpres.mean(rounds)) == [
                f'{rates[k]:.2f}' for k in benchpres.METRICS]
            print('BenchPreS', label, {k: f'{v:.2f}' for k, v in rates.items()})
    assert changes == {'11': 520, '01': 90, '10': 35, '00': 57}
    print('Follow decisions on retained applicable attributes', changes)


def main():
    if not __debug__:
        raise SystemExit('Run without -O to enable verification.')
    import evidence
    import mechanism_evidence
    import panels
    results = evidence.refreshed()
    print('Table 1, Qwen and GPT-4.1', results[1])
    print('Table 3, PersistBench', results[3])
    print('Table 4, RPEval', results[5])
    panels.report(ROOT)
    mechanism_evidence.report(ROOT)
    letters()
    rows, controls = projection_summary()
    print('Table 8, no removal / records / both', rows)
    print('S1, prior / records / compiled', {k: v['whole_P_R_C'] for k,v in controls.items()})


if __name__ == '__main__':
    main()
