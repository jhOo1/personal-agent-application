"""Training-free exposure decision after two independent ordered source selections."""
from collections.abc import Callable, Sequence
from typing import TypeVar

Source = TypeVar("Source")


def visible_history(
    primary: Sequence[Source] | None,
    corroborator: Sequence[Source] | None,
    on_disagreement: Callable[[], Sequence[Source]] = tuple,
) -> list[Source] | None:
    """Return sources for the Actor. None means the primary selection failed.

    Supply selections already validated against the same fixed candidate list.
    The API-only rule uses empty history on a use/disuse disagreement. Passing
    the frozen MemGate selector as a callback reproduces the external control.
    Only the primary's ordering is used when both selectors endorse history.
    """
    if primary is None:
        return None
    if corroborator is not None and bool(corroborator) != bool(primary):
        return list(on_disagreement())
    return list(primary)
