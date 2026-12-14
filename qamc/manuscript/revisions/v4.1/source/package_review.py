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
    'verify_current.py', 'benchpres.py', 'evidence.py', 'sections/07-appendices.tex',
    'qwen_full.json', 'des2gen_split.json', 'memadapter_split.json',
    'gpt_panel.json', 'gpt_status.json', 'data/persistbench_draws.json',
    'scripts/summarize_persistbench.py', 'scripts/summarize_benchpres.py',
    'data/benchpres_attributes.json', 'data/README.md',
    'ablation_pairs.json', 'paired_grades.json', 'withdrawal_grades.json',
    'mechanism_evidence.py', 'mechanism_compact.json', 'panels.py', 'panels.json',
    'uses47.py', 'uses47.json',
)
EXPERIMENTS = (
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
grades, PersistBench pass rates, the reader and projection study, BenchPreS rates
including Joint success, and paired changes in adherence. The second script
reports the three withdrawal conditions on ten mixed profiles and checks both
graders' scores. On the same 47 profiles in S1, the missing GLM score for the
records-only comparison is supplied separately. Table 6's secondary GLM panels
are aggregate results. The archive has no individual scores for those panels.

## PersistBench

For Table 3 and the paired counts in S1, run the following from the extracted directory.

    python -B analysis/scripts/summarize_persistbench.py

The ledger covers all 500 tasks. See analysis/data/README.md for the row layout and pass criteria.

## Letter scores

Each row of analysis/data/benchpres_attributes.json contains five gold applicability bits, a direct-path
indicator, then three rounds. The first three entries per round are deliveries
from Selectivity, Des2Gen and QAMC. On direct-path trials the last two entries
give the rendered full input control and the selected draft. A dash reuses the
identical text's original grade. Every scored entry contains five follow decisions
in the original attribute order and a task completeness score from 1 to 5.
The scorer uses every attribute. It computes AAR and MR separately in each round,
then averages the rounds equally. See the BenchPreS task and scoring instructions
at https://huggingface.co/datasets/sangyon/BenchPreS and the paper at
https://aclanthology.org/2026.emnlp-main.1040/.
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
