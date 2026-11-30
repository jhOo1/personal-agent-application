"""Apply the answer-blind local review of the frozen machine worksheets."""
from hashlib import sha256
import json


# This is a diagnostic reading of existing task/source pairs, never an
# input to online generation or a replacement for the author labels.
OMIT = {
    ("explicit/014","M0"): "OVERLAP_AND_EXPANSION",
    ("implicit/070","M0"): "CURRENT_BENEFICIARY_UNCLEAR",
    ("implicit/119","M4"): "PAST_BEHAVIOR_TREATED_AS_CURRENT_REQUIREMENT",
    ("implicit/123","M2"): "FIT_REQUIREMENT_OVERSTATED",
    ("implicit/130","M5"): "INDIVIDUAL_LIMITATION_EXTENDED_TO_ALL_PARTICIPANTS",
}


def strict_scope(settled, expected_sha):
    data = json.dumps(settled,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode()
    if sha256(data).hexdigest() != expected_sha:
        raise ValueError("Conditions drifted after answer-blind review")
    matches = {}
    for (suffix,source_id),reason in OMIT.items():
        candidates = [uid for uid,r in settled.items() if uid.endswith("/"+suffix)
                      and source_id in (r["conditions"] or {})]
        if len(candidates) != 1:
            raise ValueError(f"Local review anchor changed: {suffix}")
        matches[candidates[0],source_id] = reason
    return matches
