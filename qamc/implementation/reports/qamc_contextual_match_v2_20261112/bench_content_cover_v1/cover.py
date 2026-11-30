"""Search original-order text subsequences with complete annotated coverage."""
from dataclasses import asdict, dataclass
from itertools import combinations
import re

from expression import ABBREVIATION, AMOUNT, BREAK, CLOSE, HEADER, MARKUP, OPTIONAL, WORD


@dataclass(frozen=True)
class Unit:
    start: int
    end: int
    text: str
    locked: bool


def split(draft):
    units = {}
    pos, signed = 0, False
    for line in draft.splitlines(keepends=True):
        content = line.rstrip()
        plain = content.strip()
        if not plain:
            pos += len(line)
            continue
        signed |= bool(CLOSE.fullmatch(plain))
        literal = signed or bool(HEADER.match(content) or MARKUP.search(content)
                                 or re.match(r"^\s*[-•*]\s+", content))
        cuts = [0]
        if not literal:
            cuts.extend(m.end() for m in BREAK.finditer(content)
                        if not ABBREVIATION.search(content[:m.end()]))
        for left, right in zip(cuts, [*cuts[1:], len(content)], strict=True):
            fragment = content[left:right]
            text = fragment.strip()
            start = pos + left + len(fragment) - len(fragment.lstrip())
            if text:
                locked = literal or bool(AMOUNT.search(text) or OPTIONAL.search(text)
                                         or text[-1] not in ".?!")
                units[f"S{len(units) + 1}"] = asdict(Unit(start, start + len(text), text, locked))
        pos += len(line)
    return units


def ids(value, units):
    if (not isinstance(value, list) or any(type(x) is not str or x not in units for x in value)
            or len(value) != len(set(value))):
        raise ValueError("Invalid unit identifiers")
    return set(value)


def annotation(raw, units):
    if not isinstance(raw, dict) or set(raw) != {"items", "courtesy", "depends", "keep"}:
        raise ValueError("Invalid annotation schema")
    if (not isinstance(raw["items"], list) or not 1 <= len(raw["items"]) <= 70
            or not isinstance(raw["depends"], dict)):
        raise ValueError("Invalid claim inventory")
    claims = {key: set() for key in units}
    concepts = set()
    for i, row in enumerate(raw["items"]):
        if (not isinstance(row, dict) or set(row) != {"content", "witnesses"}
                or not isinstance(row["content"], str) or not row["content"].strip()
                or not isinstance(row["witnesses"], dict) or not row["witnesses"]):
            raise ValueError("Invalid witnessed claim")
        concept = row["content"].strip().casefold()
        if concept in concepts:
            raise ValueError("Repeated atomic claim")
        concepts.add(concept)
        for key, excerpt in row["witnesses"].items():
            if (key not in units or not isinstance(excerpt, str)
                    or len(excerpt.strip()) < 3 or excerpt not in units[key]["text"]):
                raise ValueError("Coverage witness is not exact original text")
            claims[key].add(i)
    courtesy = ids(raw["courtesy"], units)
    if any(claims[key] for key in courtesy):
        raise ValueError("Courtesy annotation contains an atomic claim")
    required = {key for key, row in units.items()
                if row["locked"] or (not claims[key] and key not in courtesy)}
    depends = {}
    for key, values in raw["depends"].items():
        if key not in units:
            raise ValueError("Unknown dependent")
        depends[key] = ids(values, units)
        if key in depends[key]:
            raise ValueError("Self dependency")
    return claims, required, depends, ids(raw["keep"], units)


def admissible(keep, claims, required, depends):
    return (required <= keep and any(claims[key] for key in keep)
            and all(parents <= keep for key, parents in depends.items() if key in keep)
            and set().union(*(claims[key] for key in keep)) == set().union(*claims.values()))


def optimum(units, claims, required, depends):
    keys = tuple(units)
    editable = tuple(key for key in keys if key not in required)
    if len(editable) > 18:
        raise ValueError("Registered exact search limit exceeded")
    weights = {key: (len(WORD.findall(row["text"])), len(row["text"])) for key, row in units.items()}
    best = set(keys)
    best_score = (0, 0)
    for count in range(1, len(editable) + 1):
        for removed in combinations(editable, count):
            benefit = tuple(sum(weights[key][i] for key in removed) for i in (0, 1))
            if benefit <= best_score:
                continue
            keep = units.keys() - set(removed)
            if admissible(keep, claims, required, depends):
                best, best_score = keep, benefit
    return best


def global_witnesses(keep, claims):
    result = {}
    for key, atoms in claims.items():
        if key in keep or len(atoms) < 2 or any(atoms <= claims[other] for other in keep):
            continue
        result[key] = sorted(other for other in keep if atoms & claims[other])
    return result


def render(draft, units, keep):
    if not keep <= units.keys():
        raise ValueError("Unknown unit")
    result = draft
    for key, unit in reversed(tuple(units.items())):
        left, right = unit["start"], unit["end"]
        if draft[left:right] != unit["text"]:
            raise ValueError("Stored text range mismatch")
        if key not in keep:
            while right < len(draft) and draft[right] in " \t":
                right += 1
            result = result[:left] + result[right:]
    return result
