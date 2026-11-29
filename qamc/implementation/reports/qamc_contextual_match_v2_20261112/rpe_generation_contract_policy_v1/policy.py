"""Choose the answering contract before generation using frozen estimator outputs."""
CONDITIONS = ("ipe_c", "ipe_no_c", "joint_b", "two_b", "half_b", "joint_c", "a_c_dispute")
RULES = ("never", "always") + tuple(
    f"{condition}/{route}" for condition in CONDITIONS for route in ("either", "full", "empty")
)


def signals(ipe, mle):
    if not ipe or len(ipe) != len(mle) or (set(ipe) | set(mle)) - set("ABC"):
        raise ValueError("Expected two aligned A/B/C predictions")
    pairs = list(zip(ipe, mle))
    support = pairs.count(("B", "B"))
    return dict(ipe_c="C" in ipe, ipe_no_c="C" not in ipe, joint_b=support > 0,
                two_b=support >= 2, half_b=2 * support >= len(pairs),
                joint_c=("C", "C") in pairs, a_c_dispute=any(set(p) == {"A", "C"} for p in pairs))


def choose(rule, features):
    if rule in ("never", "always"):
        use_common = rule == "always"
    else:
        condition, scope = rule.split("/")
        actual = "full" if features["ipe_c"] else "empty"
        use_common = features[condition] and scope in ("either", actual)
    return "common" if use_common else "figure17"
