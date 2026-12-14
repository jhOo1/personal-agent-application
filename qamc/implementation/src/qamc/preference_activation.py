"""Candidate task-level activation of typed evidence, with no access to outcomes."""
import json

from qamc import decision_use as base, beneficiary_binding as binding


def normalize_pairs(text):
    """Canonicalize unambiguous pair syntax. Never guess an identifier or a role."""
    raw = base.array(text)
    if len(raw) == 2 and all(type(v) is int for v in raw):
        raw = [raw]
    values = []
    for value in raw:
        if isinstance(value, dict) and set(value) in ({"link", "aspect"}, {"index", "aspect"}):
            value = [value.get("link", value.get("index")), value["aspect"]]
        values.append(value)
    return json.dumps(values, ensure_ascii=False)


def activation(links, aspects, text):
    """Require one validated match, retaining complementary typed evidence as a group."""
    pairs, rejected = binding.bind(links, aspects, normalize_pairs(text))
    return bool(pairs), rejected


def packet(scoped, active):
    """A negative decision removes all evidence without erasing the task plan."""
    if active:
        return scoped
    return dict(scoped, decisions=[dict(d, evidence=[]) for d in scoped["decisions"]])
