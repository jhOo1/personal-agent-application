"""Distinguish a new source for an open decision from a previously withheld one."""
from collections import defaultdict
from qamc import personal_links as links

MODES = ("single", "corroborate", "complete", "combined")


def partition(view, proposals, revision):
    """Two decisions agree only when the source, target and use all match."""
    opened = {d["index"] for d in view["decisions"] if d["kind"] == "personal" and d["evidence"]}
    known = {p["id"] for p in proposals}
    triples = {(p["id"], p["d"], p["kind"]) for p in proposals}
    facts, fresh = defaultdict(set), set()
    for source, (d, role) in revision.items():
        if source not in known and d in opened:
            fresh.add(source)
        if role == "situation" and (source, d, role) in triples:
            facts[d].add(source)
    single = set().union(*facts.values())
    verified = set().union(*(group for group in facts.values() if len(group) >= 2))
    return dict(single=single, corroborate=verified, complete=fresh, combined=verified | fresh)


def project(view, records, proposals, revision, mode="combined"):
    if mode not in MODES:
        raise ValueError("Bad corroboration rule")
    keep = partition(view, proposals, revision)[mode]
    return links.project(view, records, {k: v for k, v in revision.items() if k in keep})
