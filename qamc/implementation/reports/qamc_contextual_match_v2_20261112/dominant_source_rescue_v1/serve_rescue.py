"""Restore only dissenting dominant evidence inside the narrow candidate's branch."""
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"dominant_packet_contrast_v1"))
from candidate import narrow_writer
from serve_candidate import generate as advice


def rescue_writer(wire, ipe, mle):
    original_candidate = narrow_writer(wire,ipe,mle)
    if original_candidate is wire:
        return wire
    # The same projection handles history text and every guidance lane together.
    union = {k:("CAB" if "C" in (v[0],mle[k][0]) else "ABC") for k,v in ipe.items()}
    return narrow_writer(wire,union,union)


def generate(task,sources,request):
    return advice(task,sources,request,select_evidence=rescue_writer)
