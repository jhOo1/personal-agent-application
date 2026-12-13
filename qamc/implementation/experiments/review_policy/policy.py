"""Entry point for programmatic generation."""
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parent
sys.path[:0]=[str(ROOT/'src'),str(ROOT/'reports/policy/integrated_candidate_v1')]
from entry_render import generate
from integrated_routing import route

__all__=['generate','route']
