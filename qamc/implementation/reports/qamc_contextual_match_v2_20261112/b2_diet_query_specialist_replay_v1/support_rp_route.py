"""Use the complete RP generation contract when two estimators rank a source B first."""
def use_rp(ipe, mle, *, aligned=True):
    if not ipe or set(ipe) != set(mle) or any(order[0] == "C" for order in ipe.values()):
        return False
    if aligned:
        return any(ipe[k][0] == mle[k][0] == "B" for k in ipe)
    return any(v[0] == "B" for v in ipe.values()) and any(v[0] == "B" for v in mle.values())
