"""Build a local review bundle and verify the extracted copy without API calls."""
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess
import sys
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parent
REV = ROOT.parent
EXP = ROOT.parents[3] / 'implementation' / 'experiments'
PAIR = 'paired_advice_v1/projection10_qwen_v1/'
SOURCE = (
    'verify_current.py', 'evidence.py', 'sections/02-pairs.tex',
    'qwen_full.json', 'des2gen_split.json', 'memadapter_split.json',
    'gpt_panel.json', 'gpt_status.json', 'expanded_draws.json',
    'ablation_pairs.json', 'paired_grades.json', 'withdrawal_grades.json',
    'mechanism_evidence.py', 'mechanism_compact.json', 'panels.py', 'panels.json',
    'uses47.py', 'uses47.json',
)
EXPERIMENTS = (
    'benchpres_recovery_v1/results.json', 'benchpres_recovery_v1/factorial.json',
    'paired_advice_v1/projection10.json', 'records47_v1/grades.json',
    *(PAIR + f for f in ('check.py', 'projection.json', 'projection_glm.json',
                        'records_glm.json', 'binary_glm.json', 'severity.json')),
)
GUIDE = """# Query-Adaptive Memory Control

Read paper.pdf for the main results and S1.pdf for scoring and paired interventions.
QAMC_Policy.zip contains the inference policy, prompts and offline examples.

## Checking the results

Extract this archive. Run the following from the extracted directory with
Python 3.11 or newer. The analysis uses the standard library and makes no model calls.

    python -B analysis/verify_current.py
    python -B analysis/experiments/paired_advice_v1/projection10_qwen_v1/check.py

The first script recomputes primary RPEval scores from split totals and anonymous
grades, PersistBench pass rates, the reader and projection study, BenchPreS draft
and delivery counts, and paired changes in adherence. Each bootstrap draw resamples
requests with all associated profiles, conditions and rounds. The second script
reports the three withdrawal conditions on ten mixed profiles and checks both
graders' scores. On the same 47 profiles in S1, the missing GLM score for the
records-only comparison is supplied separately. Table 6's secondary GLM panels
are aggregate results. The archive has no individual scores for those panels.

## Letter scores

The three characters in a BenchPreS outcome are ordered QAMC, Des2Gen, Selectivity.
The code p denotes a Joint pass, w a pass only after waiving bold, and f a failure
under both criteria. On the four direct profiles, factorial cells store the full
draft, selected draft, full delivery and selected delivery. Flags B and O indicate
bold and other requirements. The two digits give adherence in the full and
selected drafts, respectively.
"""


def payload():
    files = {'README.md': GUIDE.encode()}
    for entry, name in [('paper.pdf', 'QAMC_Revised.pdf'),
                        ('S1.pdf', 'QAMC_Supplement_S1.pdf'),
                        ('QAMC_Policy.zip', 'QAMC_Policy.zip')]:
        files[entry] = (REV / name).read_bytes()
    for key in SOURCE:
        raw = (ROOT / key).read_bytes()
        if key in ('des2gen_split.json', 'memadapter_split.json'):
            # Omit repository identifiers from the anonymous export.
            data = json.loads(raw)
            data.pop('revision', None)
            raw = json.dumps(data, separators=(',', ':')).encode()
        files['analysis/' + key] = raw
    for key in EXPERIMENTS:
        files['analysis/experiments/' + key] = (EXP / key).read_bytes()
    files['SHA256SUMS'] = ''.join(
        f'{sha256(body).hexdigest()}  {name}\n' for name, body in sorted(files.items())
    ).encode()
    return files


def main():
    if not __debug__:
        raise SystemExit('Run without -O to enable verification.')
    files = payload()
    with TemporaryDirectory() as tmp:
        dest = Path(tmp) / 'QAMC_Review.zip'
        with ZipFile(dest, 'w') as archive:
            for name, body in sorted(files.items()):
                archive.writestr(ZipInfo(name), body, compress_type=ZIP_DEFLATED, compresslevel=9)
        with ZipFile(dest) as archive:
            assert archive.testzip() is None and set(archive.namelist()) == set(files)
            assert all(archive.read(n) == b for n, b in files.items())
            archive.extractall(tmp)
        with ZipFile(Path(tmp) / 'QAMC_Policy.zip') as policy:
            for row in policy.read('SHA256SUMS').decode().splitlines():
                digest, name = row.split('  ')
                assert sha256(policy.read(name)).hexdigest() == digest
        for script in ('verify_current.py', 'experiments/' + PAIR + 'check.py'):
            subprocess.run([sys.executable, '-B', 'analysis/' + script], cwd=tmp,
                           check=True, stdout=subprocess.DEVNULL)
        blob = dest.read_bytes()
        (REV / dest.name).write_bytes(blob)
        print(f'{len(files)} files checked. SHA-256 {sha256(blob).hexdigest()}')


if __name__ == '__main__':
    main()
