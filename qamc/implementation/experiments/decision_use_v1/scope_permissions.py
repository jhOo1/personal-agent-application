"""Narrow an already authorized action. Inspection eligibility does not imply a read."""
from dataclasses import asdict, dataclass, field, replace
from enum import IntEnum
from hashlib import sha256
import json


class Level(IntEnum):
    INACTIVE = 0
    INSPECT = 1
    EVIDENCE = 2


def _binding(action):
    # Snapshot the mutable assignment as well as draft, outline and exact ordered uses.
    payload = json.dumps(asdict(action), sort_keys=True, allow_nan=False)
    return sha256(payload.encode()).digest()


@dataclass(frozen=True)
class Permissions:
    _binding: bytes = field(repr=False)
    _levels: tuple[tuple[str, int | str, Level], ...]

    @classmethod
    def from_action(cls, action):
        pairs = dict.fromkeys((u.source, u.target) for u in action.uses)
        return cls(_binding(action), tuple((s, t, Level.EVIDENCE) for s, t in pairs))

    def level(self, source, target):
        return next((v for s, t, v in self._levels if (s, t) == (source, target)), Level.INACTIVE)

    def limit(self, source, target, level):
        cap = Level(level)
        return replace(self, _levels=tuple(
            (s, t, min(v, cap) if (s, t) == (source, target) else v)
            for s, t, v in self._levels))

    def _check(self, action):
        if _binding(action) != self._binding:
            raise ValueError("Permissions require the original authorized action")

    def inspection_uses(self, action):
        self._check(action)
        return tuple(u for u in action.uses if self.level(u.source, u.target) >= Level.INSPECT)

    def editor(self, action):
        self._check(action)
        for s, t, v in self._levels:
            if v < Level.EVIDENCE:
                action = action.withdraw(s, t)
        return action
