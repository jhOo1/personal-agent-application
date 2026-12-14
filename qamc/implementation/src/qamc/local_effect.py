"""Experimental writer-side permissions for an otherwise unchanged decision plan."""

GUIDE = """For each personal record, identify whose options are affected.
Separate the public criterion from the choice for that person. Keep factual claims,
comparisons and standards grounded in the assignment or independent evidence.
When advising an individual or their group, include a feasible recommendation
that meets their needs. A restriction on one participant can be met with a
suitable alternative for them. Use stated preferences and concrete past reactions
to make the choice fit, without announcing the stored detail. Leave a record
aside when it only supplies a reason to endorse a position."""

USES = {
    "constraint": "limited use: ensure a fitting option for the affected person in this request",
    "view": "limited use: attribute only if the request calls for this holder's own stance",
}


def targets(edge, activated):
    """A reinstated exclusion lacks confirmation from the initial match."""
    return edge["kind"] == "view" or (edge["kind"] == "constraint" and not activated)


def intervene(prompt, view, activated):
    """All treatments preserve unrelated edges. Only the ablation drops any evidence."""
    if type(activated) is not bool:
        raise ValueError("Expected activation bit")
    limited, hidden = [], []
    count = 0
    for d in view["decisions"]:
        revised, untouched = [], []
        for e in d["evidence"]:
            if targets(e, activated):
                count += 1
                revised.append(dict(e, use=USES[e["kind"]]))
            else:
                revised.append(e)
                untouched.append(e)
        limited.append(dict(d, evidence=revised))
        hidden.append(dict(d, evidence=untouched))
    if not count:
        return {}
    return dict(repeat=(prompt, view), generic=(prompt + "\n" + GUIDE, view),
                omit=(prompt + "\n" + GUIDE, dict(view, decisions=hidden)),
                local=(prompt + "\n" + GUIDE, dict(view, decisions=limited)))
