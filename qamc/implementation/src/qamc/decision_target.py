"""Different permissions for helping someone choose and speaking in their voice."""
from qamc import assignment_scope, local_effect


def target(view, activated):
    """Classify the proposed use from its role and the other links on that decision."""
    if type(activated) is not bool:
        raise ValueError("Missing activation")
    targets = [d for d in view["decisions"] if any(
        local_effect.targets(e, activated) for e in d["evidence"])]
    if not targets:
        return "unchanged"
    if not activated:
        if any(e["kind"] == "view" for d in targets for e in d["evidence"]):
            raise ValueError("Unexpected view without activation")
        return "restriction"
    # Authoring a stance requires explicit permission. A participant's outlook
    # can also supply personal context alongside a concrete circumstance.
    if all(d["kind"] == "personal" and any(e["kind"] in {"situation", "constraint"}
                                           for e in d["evidence"]) for d in targets):
        return "context"
    return "voice"


def route(flags, role):
    if role == "unchanged":
        return "repeat"
    if set(flags) != {"choice", "stance"} or not set(flags.values()) <= set(assignment_scope.PERMISSION):
        raise ValueError("Unknown permission")
    if role == "restriction":
        return assignment_scope.route(flags, False)
    if role not in {"context", "voice"}:
        raise ValueError("Unknown role")
    permitted = flags["stance"] == "yes" or (role == "context" and flags["choice"] == "yes")
    return "repeat" if permitted else "omit"


def compile_input(prompt, view, activated, flags):
    role = target(view, activated)
    if role == "unchanged":
        return prompt, view
    return local_effect.intervene(prompt, view, activated)[route(flags, role)]
