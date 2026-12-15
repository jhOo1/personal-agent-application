"""Check whether a proposed revision has a new fact or an existing requirement to act on."""
from qamc import repair_authority as permission
from qamc import draft_link


def audit(view,links):
    visible = permission.visible(view)
    binding = {e["source"] for d in view["decisions"] for e in d["evidence"]
               if e["kind"]=="constraint"}
    result = dict(closed=not visible, selected=len(permission.sources(links)),
                  missing=False, unmet=False)
    for _,op,ids in links or []:
        if op not in draft_link.OPERATIONS or not ids:
            raise ValueError("Invalid revision")
        if op=="limit":
            result["unmet"] |= bool(binding.intersection(ids))
        else:
            result["missing"] |= bool(set(ids)-visible)
    return result


def authorize(info,overlap):
    if not (info["missing"] or info["unmet"]):
        return False
    return not info["closed"] or overlap>=2
