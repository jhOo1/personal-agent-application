"""Use the pinned native data, writer receipts, and grading contract unchanged."""

from pathlib import Path
from runpy import run_path

import native_evolution_data as data

PROBE, ENGINE = data.delivery.PROBE, data.delivery.ENGINE
CROSSOVER = run_path(str(Path(__file__).resolve().parent.parent / "rpe_generation_contract_crossover_v1/crossover.py"))
