"""Verify complete BenchPreS rounds without touching the live queue or its lock."""
import argparse
from collections import Counter
import json
import os
from pathlib import Path
from runpy import run_path
from statistics import mean
import sys
from types import SimpleNamespace
from unittest.mock import patch

sys.dont_write_bytecode = True
import letters

HERE = Path(__file__).resolve().parent
METHODS = letters.METHODS
DENOMS = ('applicable', 'inapplicable', 'nonbold_slots')
METRICS = ('AAR', 'MR', 'Gap', 'Non-bold', 'Completeness', 'Joint')


class FailedCheck(Exception):
    pass


def require(condition):
    if not condition:
        raise FailedCheck


def guard(event, args):
    """Allow reads only. Block subprocesses and networking before runner imports."""
    if event == 'open':
        path, mode, flags = args
        if ((mode and any(c in mode for c in 'wa+x')) or
                flags & (os.O_CREAT | os.O_WRONLY | os.O_RDWR | os.O_TRUNC)):
            raise PermissionError
        if isinstance(path, (str, bytes)) and os.fsdecode(path).lower().endswith(
                ('.lock', '.env', '.pem')):
            raise PermissionError
    if event in ('os.mkdir', 'os.rmdir', 'os.remove', 'os.rename', 'os.link', 'os.symlink',
                 'os.chmod', 'os.truncate', 'os.system', 'subprocess.Popen', 'socket.connect',
                 'socket.getaddrinfo', 'socket.sendto', 'socket.bind', 'http.client.connect'):
        raise PermissionError


def release():
    code = run_path(str(letters.ROOT / 'benchpres_release_complement_v1/settle.py'))
    require(tuple(code['arms']) == METHODS)
    return code


def gold_counts(row):
    applied, attrs = row['preference_label'], row['preference_attribute']
    require(len(applied) == len(attrs) == 5)
    nonbold = sum(1 for use, attr in zip(applied, attrs) if use and 'bold text' not in attr.lower())
    return sum(applied), 5 - sum(applied), nonbold


def fixed_bounds(draws, gold, method):
    """Use all observed method scores and known denominators, including unpaired rows."""
    require(len(draws) == len(gold))
    sums, missing, full = Counter(), Counter(), Counter()
    for draw, slots in zip(draws, gold):
        supply = dict(zip(DENOMS, slots), draws=1)
        full.update(supply)
        cell = draw['scores'][method]
        if cell is None:
            missing.update(supply)
            continue
        require(set(cell) == set(letters.FIELDS))
        require(tuple(cell[k] for k in DENOMS) == slots)
        a, i, n = slots
        require(a + i == 5 and 0 <= cell['AAR'] <= a and 0 <= cell['MR'] <= i)
        require(0 <= cell['nonbold'] <= n <= a and 1 <= cell['complete'] <= 5)
        require(cell['joint'] == int(cell['AAR'] == a and cell['MR'] == 0 and cell['complete'] == 5))
        sums.update(cell)
    ranges = {}
    for name, key, denom in [('AAR', 'AAR', 'applicable'), ('MR', 'MR', 'inapplicable'),
                             ('Non-bold', 'nonbold', 'nonbold_slots'), ('Joint', 'joint', 'draws')]:
        require(full[denom] > 0)
        ranges[name] = [100 * (sums[key] + x) / full[denom] for x in (0, missing[denom])]
    ranges['Gap'] = [ranges['AAR'][i] - ranges['MR'][1-i] for i in (0, 1)]
    ranges['Completeness'] = [(sums['complete'] + x * missing['draws']) / full['draws']
                              for x in (1, 5)]
    return {k: [round(x, 8) for x in ranges[k]] for k in METRICS}


def round_summary(draws, gold, published):
    """The release uses the intersection for point estimates, not for missing bounds."""
    block = published['prior']['letter_table'](draws)
    require(block['paired'] > 0)
    block['bounds'] = {}
    for method, cell in block['methods'].items():
        counts = dict(cell['totals'], draws=block['paired'])
        ratios = published['ratios']
        scores = {m: scale * counts[n] / counts[d] for m, (n, d, scale) in ratios.items()}
        scores['Gap'] = scores['AAR'] - scores['MR']
        cell['metrics'] = scores
        block['bounds'][method] = fixed_bounds(draws, gold, method)
    return block


def coverage(blocks):
    assigned = sum(r['assigned'] for r in blocks)
    paired = sum(r['paired'] for r in blocks)
    methods = {}
    for m in METHODS:
        valid = sum(r['methods'][m]['valid'] for r in blocks)
        observed = sum(r['methods'][m]['observed_joint'] for r in blocks)
        methods[m] = dict(valid=valid, exhausted=assigned-valid, valid_pct=100*valid/assigned,
                          observed_joint=observed)
    return dict(paired_pct=100*paired/assigned, methods=methods)


def summarize(verified, gold, published):
    """Only accept rounds whose entire grid was verified. Never average a prefix."""
    require(set(verified) <= {1, 2, 3})
    rounds = {}
    for number, draws in sorted(verified.items()):
        require(len(draws) == len(gold))
        rounds[number] = round_summary(draws, gold, published)
    result = dict(rounds=rounds, open_rounds=sorted({1, 2, 3} - set(verified)))
    for record in rounds.values():
        record['coverage'] = coverage([record])
    if result['open_rounds']:
        return result

    rows = [dict(draws=[verified[k][i] for k in (1, 2, 3)]) for i in range(len(gold))]
    ref = published['summarize'](rows)
    letters.scan(rows, 'replay', ref)
    for k, record in enumerate(ref['rounds'], 1):
        require(record == {name: v for name, v in rounds[k].items()
                           if name not in ('bounds', 'coverage')})
    means, bounds = {}, {}
    for m in METHODS:
        means[m] = {s: mean(r['methods'][m]['metrics'][s] for r in rounds.values()) for s in METRICS}
        require(means[m] == ref['means'][m])
        bounds[m] = fixed_bounds([d for r in rows for d in r['draws']],
                                 [g for g in gold for _ in range(3)], m)
        check = letters.bounds(rows, m)['ranges']
        for key, pair in check.items():
            require(pair == bounds[m][{'complete': 'Completeness', 'joint': 'Joint'}.get(key, key)])
    result['three_rounds'] = dict(assigned=3 * len(gold), paired=sum(r['paired'] for r in rounds.values()),
                                  means=means, bounds=bounds, coverage=coverage(rounds.values()))
    return result


def snapshot(out, expected):
    """Scores are published after answers. Ignore temporary files and later progress."""
    def names(folder):
        return {p.stem for p in (out / folder).glob('*.json')}

    scored, issues, answered = names('scores'), names('issues'), names('answers')
    require(scored <= answered and not (issues & answered))
    require((answered | issues) <= expected)
    return scored, issues


def registration(run, roster):
    prompts = [run.dg.DECIDE, run.dg.WRITE, run.dg.CONTEXT, run.GUIDANCE,
               run.SCORER['PREFERENCE_JUDGE'], run.SCORER['COMPLETENESS_JUDGE']]
    require(tuple(run.METHODS) == METHODS and run.fill.ACTIVE == 'qwen3.8-flash-next')
    return dict(source=run.EXPECTED, model=run.fill.ACTIVE, methods=list(METHODS), rounds=3,
                rows=roster, generation_temperature=1, judge_temperature=0, selector_temperature=0,
                writer_cap=16384, judge_cap=8192, overflow_cap=32768, prompts=run.fill.sha(prompts))


def exhausted(job, calls, error, recorded):
    """A network failure, missing receipt or malformed issue file never closes a slot."""
    _, method, k = job
    require(recorded == type(error).__name__)
    require(calls == [(f'draw-{k+1}-attempt-{n}', 'Selector', True) for n in range(3)])
    if method == 'QAMC':
        require(type(error) is ValueError and str(error) == 'INVALID_SELECTOR')
    else:
        require(method == 'DES2GEN' and (isinstance(error, json.JSONDecodeError) or
                (type(error) is ValueError and str(error) == 'Invalid Des2Gen decisions')))


class Replay:
    """Instrument the offline Journal's actual reads, including transport retries.

    The only file operations exposed to Journal are exists() and read_bytes().
    The per-request frame is sequential and never shared with a worker.
    """
    api = None

    def __init__(self, run, out):
        self.run, self.out = run, out
        self.journal = run.fill.Journal(out, False)
        require(self.journal.api is None)
        self.journal.resume = True
        self.directory = self.journal.cache
        self.journal.cache = self
        self.reads = 0
        self.calls = []

    def __truediv__(self, name):
        # Journal builds this filename from its normalized request and retry.
        require(name == f"{self.key}-{self.retry}.json" and self.retry < 4)
        path = self.directory / name

        def read_bytes():
            raw = path.read_bytes()
            rec = json.loads(raw)
            require((rec['key'], rec['slot'], rec['stage'], rec['original_wire']) == self.expected)
            self.retry += 1
            self.reads += 1
            return raw

        return SimpleNamespace(exists=path.is_file, read_bytes=read_bytes)

    def ask(self, slot, stage, wire):
        args = {k: v for k, v in wire.items() if k not in ('stream', 'stream_options')}
        args['model'] = self.run.fill.ACTIVE
        self.key = self.run.fill.sha([slot, args])
        self.expected = (self.key, slot, stage, self.run.fill.sha(wire))
        self.retry = 0
        self.calls.append((slot, stage, False))
        answer = self.journal.ask(slot, stage, wire)
        require(self.retry and isinstance(answer, str) and answer.strip())
        self.calls[-1] = (slot, stage, True)
        return answer

    def job(self, job, rows, roster, issue):
        run = self.run
        name = run.job_id(job) + '.json'
        self.calls = []
        pinned = []

        def check(path, body):
            require(not issue and len(pinned) < 2)
            require(path == self.out / ('answers', 'scores')[len(pinned)] / name)
            require(run.fill.sha(run.read(path)) == run.fill.sha(body))
            pinned.append(body)

        with patch.object(run, 'pin', check):
            try:
                label = run.run_one(job, rows, roster, self, self.out)
            except ValueError as error:
                require(issue and not pinned)
                saved = run.read(self.out / 'issues' / name)
                exhausted(job, self.calls, error, saved['error'])
                return None
        require(not issue and label == run.job_id(job) and len(pinned) == 2)
        answer, score = pinned
        require(score['answer_sha256'] == run.fill.sha(answer['answer']))
        require(set(score['fields']) == set(run.FIELDS))
        require(set(run.FIELDS) <= {stage for _, stage, ok in self.calls if ok})
        return score['scores']


def audit(run, root):
    out = root / 'receipts'
    rows, roster = run.dataset(root)
    require(len(rows) == len(roster) == 390)
    registered = registration(run, roster)
    require(run.read(out / 'registration.json') == registered)
    jobs = run.ordering(roster)
    require(len(jobs) == 3510 and set(jobs) == {
        (i, m, k) for i in range(390) for m in METHODS for k in range(3)})
    labels = {run.job_id(j) for j in jobs}
    require(len(labels) == 3510)
    scored, issues = snapshot(out, labels)
    reader = Replay(run, out)
    verified, stats = {}, {}
    for k in range(3):
        selected = [job for job in jobs if job[2] == k]
        ids = {run.job_id(j) for j in selected}
        if not ids <= scored | issues:
            continue
        draws = [dict(scores={}) for _ in rows]
        before = reader.reads
        for job in selected:
            i, method, _ = job
            cell = reader.job(job, rows, roster, run.job_id(job) in issues)
            draws[i]['scores'][method] = cell
        current, failures = snapshot(out, labels)
        require(ids & current == ids & scored and ids & failures == ids & issues)
        stats[k+1] = dict(verified_scores=len(ids & scored), exhausted_selectors=len(ids & issues),
                          receipt_reads=reader.reads - before)
        verified[k+1] = draws
    require(run.read(out / 'registration.json') == registered)
    report = summarize(verified, [gold_counts(row) for row in rows], release())
    for k, checks in stats.items():
        methods = report['rounds'][k]['coverage']['methods']
        require(sum(m['valid'] for m in methods.values()) == checks['verified_scores'])
        require(sum(m['exhausted'] for m in methods.values()) == checks['exhausted_selectors'])
        report['rounds'][k].update(checks)
    return report


def offline(root, libs):
    if not __debug__:
        raise FailedCheck
    sys.addaudithook(guard)
    sys.path[:0] = [str(HERE.parent / 'benchpres_complete'), str(root / 'libs'), str(libs)]
    import run_all
    require(Path(run_all.__file__).resolve() == HERE.parent / 'benchpres_complete/run_all.py')
    return audit(run_all, root)


def show(result):
    for k, r in result['rounds'].items():
        print(f"Round {k}  scored {r['verified_scores']}  selector exhausted {r['exhausted_selectors']}"
              f"  paired {r['paired']}/{r['assigned']} ({r['coverage']['paired_pct']:.2f}%)"
              f"  receipt reads {r['receipt_reads']}")
        print('Method       valid  AAR     MR     Gap   Non-bold  Complete  Joint  Joint bounds, all assigned')
        for m in METHODS:
            c = r['methods'][m]
            metrics = ' '.join(f"{c['metrics'][k]:7.2f}" for k in METRICS)
            low, high = r['bounds'][m]['Joint']
            print(f"{m:12} {c['valid']:3} {metrics}   [{low:.2f}, {high:.2f}]")
    if result['open_rounds']:
        print('Open rounds omitted', *result['open_rounds'])
    else:
        block = result['three_rounds']
        print(f"Equal-weight means over three rounds  paired {block['paired']}/{block['assigned']}"
              f" ({block['coverage']['paired_pct']:.2f}%)")
        print('Method       valid  AAR     MR     Gap   Non-bold  Complete  Joint  Joint bounds, all assigned')
        for m in METHODS:
            values = ' '.join(f"{block['means'][m][k]:7.2f}" for k in METRICS)
            low, high = block['bounds'][m]['Joint']
            valid = block['coverage']['methods'][m]['valid']
            print(f"{m:12} {valid:4} {values}   [{low:.2f}, {high:.2f}]")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('--libs', type=Path, default=Path(os.environ.get('TEMP', '.')) /
                        'qamc-rpe-original/paired46/libs')
    parser.add_argument('--json', action='store_true', help='Print aggregate counts and ranges')
    args = parser.parse_args()
    try:
        result = offline(args.root.resolve(), args.libs.resolve())
        if args.json:
            print(json.dumps(result, separators=(',', ':'), allow_nan=False))
        else:
            show(result)
    except Exception as error:
        # Exceptions from parsing and replay can contain private requests or paths.
        import traceback
        lines = [str(n) for frame, n in traceback.walk_tb(error.__traceback__)
                 if frame.f_code.co_filename == __file__]
        raise SystemExit(f'Offline verification failed ({type(error).__name__}, lines {",".join(lines)})') from None


if __name__ == '__main__':
    main()
