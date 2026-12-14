"""Make a taste's permission depend on separately sourced personal circumstances."""
from qamc import preference_mandate

RULES = ("anywhere", "personal", "independent")


def evidence(view):
    """Use only the current view. A withdrawn fact can no longer license preferences."""
    tastes, situations, personal = set(), set(), set()
    for d in view["decisions"]:
        for e in d["evidence"]:
            if e["kind"] == "preference":
                tastes.add(e["source"])
            if e["kind"] == "situation":
                situations.add(e["source"])
                if d["kind"] == "personal":
                    personal.add(e["source"])
    return dict(anywhere=situations, personal=personal, independent=personal - tastes)


def project(view, permit, rule="independent"):
    if type(permit) is not bool or rule not in RULES:
        raise ValueError("Unknown permission")
    return preference_mandate.project(view, permit or bool(evidence(view)[rule]))
