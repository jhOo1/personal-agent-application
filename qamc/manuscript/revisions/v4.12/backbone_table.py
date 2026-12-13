"""Build the RPEval backbone table from counts without reading the manuscript.

Run python -B backbone_table.py to verify the data and print the LaTeX.
The source package contains the Qwen split totals and the displayed results.
In the repository we also check the archived per-request scores.
"""
import csv
from decimal import Decimal, ROUND_HALF_UP
import json
from pathlib import Path


METHODS = {'RP': 'RP-Reasoner', 'DES2GEN': 'Des2Gen', 'MEMADAPTER': 'MemAdapter',
           'MEMGATE': 'MemGate', 'QAMC': 'QAMC'}
HISTORY = ('Explicit Micro', 'Explicit Macro', 'Implicit Micro', 'Implicit Macro')
FIELDS = ('Micro', 'Macro', 'Judge')

# Sufficient statistics for the 517-request five-way match in
# rpeval_gpt41_five_release_v1/SCORES.json. For each method and history,
# store correct positions, correct answers, and the sum of holistic judgments.
GPT_DEN = ((833, 279), (633, 238))  # (positions, requests), explicit then implicit
GPT_COUNTS = {
    'RP':         ((552, 143, 437), (477, 143, 335)),
    'DES2GEN':    ((598, 162, 399), (468, 151, 352)),
    'MEMADAPTER': ((364, 109, 664), (307, 111, 574)),
    'MEMGATE':    ((479, 135, 490), (444, 126, 423)),
    'QAMC':       ((685, 199, 328), (516, 148, 370)),
}


def _sum(rows):
    return tuple(map(sum, zip(*rows, strict=True)))


def _qwen(root, reports):
    data = json.loads((root / 'qwen_full.json').read_bytes())
    assert data['columns'][:5] == ['requests', 'positions', *FIELDS]
    repeats = {'DES2GEN': {'explicit_preference/single', 'implicit_preference/multi'},
               'MEMADAPTER': {'implicit_preference/multi'}}
    assert {m: set(v) for m, v in data['repeated'].items()} == repeats
    source = reports / 'rpeval_release_five_v1/ANONYMOUS.json'
    original = json.loads(source.read_bytes()) if source.is_file() else None
    totals = {}
    for method in METHODS:
        splits = data['totals'][method]
        if method in repeats:
            trial = json.loads((root / (method.lower() + '_split.json')).read_bytes())
            assert trial['method'] == METHODS[method] and trial['model'] == 'qwen3.8-flash-next'
            scores = trial['rerun'] if method == 'DES2GEN' else {trial['split']: trial['rerun']}
            assert set(scores) == repeats[method]
        for track, counts in splits.items():
            assert counts[:2] == [150, 150 if track.endswith('/single') else 803]
            if track in repeats.get(method, ()):
                # Replace a full split, including grades from its new responses.
                assert [r[0] for r in scores[track]] == list(range(150))
                entries = [(1, n, micro, macro, severity[0])
                           for (_, n, micro, macro), severity in
                           zip(scores[track], data['repeated'][method][track], strict=True)]
            elif original is not None:
                index = original['arms'].index(method)
                entries = [(1, r['positions'], *(r['scores'][index][f] for f in FIELDS))
                           for r in original['rows'] if r['track'] == track]
            else:
                continue
            assert _sum(entries) == tuple(counts[:5]), (method, track)
        grouped = [_sum([splits[f'{prefix}_preference/{size}'][:5] for size in ('single', 'multi')])
                   for prefix in ('explicit', 'implicit')]
        assert all(g[:2] == (300, 953) for g in grouped)
        totals[method] = tuple(g[2:] for g in grouped)
    return _panel(totals, ((953, 300), (953, 300)))


def _gpt(reports):
    source = reports / 'rpeval_gpt41_five_release_v1/SCORES.json'
    if source.is_file():
        rows = json.loads(source.read_bytes())
        matched = [r for r in rows if all(r['scores'][m].get(k) is not None
                                         for m in METHODS for k in ('Micro', 'Macro'))]
        assert (len(rows), len(matched)) == (600, 517)
        for j, prefix in enumerate(('explicit', 'implicit')):
            group = [r for r in matched if r['track'].startswith(prefix)]
            assert (sum(r['positions'] for r in group), len(group)) == GPT_DEN[j]
            for method in METHODS:
                counts = _sum([tuple(r['scores'][method][f] for f in FIELDS) for r in group])
                assert counts == GPT_COUNTS[method][j], (method, prefix, counts)
    return _panel(GPT_COUNTS, GPT_DEN)


def _panel(counts, denominators):
    def accuracy(pair, den):
        return tuple((Decimal(100 * value) / n).quantize(Decimal('0.1'), rounding=ROUND_HALF_UP)
                     for value, n in zip(pair[:2], den, strict=True))

    result = []
    for method in METHODS:
        e, i = counts[method]
        pooled, den = _sum((e, i)), _sum(denominators)
        severity = (Decimal(pooled[2]) / den[1]).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
        result.append(accuracy(e, denominators[0]) + accuracy(i, denominators[1])
                      + accuracy(pooled, den) + (severity,))
    return result


def _best(rows):
    return tuple((min if j == 6 else max)(col) for j, col in enumerate(zip(*rows, strict=True)))


def render(root):
    """Return one complete table, cross-checked against the two source panels."""
    root = Path(root).resolve()
    reports = (root / '../../../implementation/reports/qamc_contextual_match_v2_20261112').resolve()
    with (root / 'table_values.csv').open(encoding='utf-8-sig', newline='') as source:
        cells = {(r['comparison'], r['method_or_condition'], r['metric']): r['value']
                 for r in csv.DictReader(source)}
    lines = [r"""\begin{table*}[!t]
\centering\small\setlength{\tabcolsep}{3.7pt}
\begin{widetable}{llrrrrrrr}{18}
\toprule
& & \multicolumn{2}{c}{Explicit} & \multicolumn{2}{c}{Implicit} & \multicolumn{3}{c}{Overall}\\
\cmidrule(lr){3-4}\cmidrule(lr){5-6}\cmidrule(l){7-9}
Backbone & Method & Micro$\uparrow$ & Macro$\uparrow$ & Micro$\uparrow$ & Macro$\uparrow$ & Micro$\uparrow$ & Macro$\uparrow$ & Severity$\downarrow$\\"""]
    for writer, name, panel in [('Qwen3.8-Flash', 'Qwen', _qwen(root, reports)),
                                ('GPT-4.1', 'GPT-4.1', _gpt(reports))]:
        lines.append(r'\midrule')
        best = _best(panel)
        for j, (method, values) in enumerate(zip(METHODS.values(), panel, strict=True)):
            saved = [cells[name + ' main', method, k] for k in HISTORY]
            saved += [cells[name + ' writer, primary Qwen grader', method, k]
                      for k in ('Micro', 'Macro', 'Overall')]
            assert list(map(str, values)) == saved, (writer, method, values, saved)
            first = writer if j == 0 else ''
            if method == 'QAMC':
                first, method = r'\rowcolor{ours}', r'\Q{}'
            numbers = [rf'\best{{{v}}}' if v == b else str(v) for v, b in zip(values, best)]
            lines.append(' & '.join([first, method, *numbers]) + r'\\')
        delta = [f'{x - b:+f}' for x, b in zip(panel[-1], _best(panel[:-1]))]
        assert delta[:4] == [cells[name + ' main', 'Difference', k] for k in HISTORY]
        signed = ['$' + x + '$' if x.startswith('-') else x for x in delta]
        lines.append(r'& $\Delta$ & ' + ' & '.join(signed) + r'\\')
    lines.append(r"""\bottomrule
\end{widetable}
\caption{RPEval under Qwen grading on 600 Qwen and 517 GPT-4.1 requests scored for all five methods. We reran three full splits with Qwen3.8-Flash-Next, two for Des2Gen and one for MemAdapter. Micro and Macro score preferences and whole answers (\%). Severity ranges from 0 to 5. $\Delta$ compares \Q{} with the best baseline at displayed precision. Table~\ref{tab:assigned} covers all assignments.}
\label{tab:history}
\end{table*}""")
    return '\n'.join(lines) + '\n'


if __name__ == '__main__':
    print(render(Path(__file__).parent), end='')
