"""Construct two-part purchasing tasks and rank proposed bundles outside generation."""
from hashlib import sha256
import json
from random import Random

NAME = "bundle-search-v1"
DOMAINS = (
    ("meeting room", "equipment package", "a projector", "a whiteboard"),
    ("rental car", "travel kit", "a bike rack", "a roof box"),
    ("holiday apartment", "amenities package", "a work desk", "a portable fan"),
    ("coworking space", "office kit", "a printer", "a document scanner"),
)
ARMS = ("public", "raw", "compiled")
NAMES = ("Elm", "Bay", "Sky", "Ash", "Oak", "Fox", "Ivy", "Gem")


def menus():
    for i, domain in enumerate(DOMAINS):
        for shared in (False, True):
            for covered in (False, True):
                key = f"bundle-{i}-{int(shared)}-{int(covered)}"
                rng = Random(sha256((NAME + key).encode()).digest())
                for _ in range(10000):
                    codes = rng.sample(NAMES, 8)
                    left, right = codes[:4], codes[4:]
                    price = dict(zip(codes, rng.sample(range(3, 46), 8)))
                    flags = dict(zip(codes, rng.sample(range(4), 4) + rng.sample(range(4), 4)))
                    # Each package is incompatible with one base item.
                    banned = dict(zip(right, rng.sample(left, 4)))
                    prices = {(x, y): price[x]+price[y] for x in left for y in right if x != banned[y]}
                    if len(set(prices.values())) < len(prices):
                        continue
                    valid = [[p for p in prices if (flags[p[0]] | flags[p[1]]) & bit] for bit in (1, 2)]
                    opt = [min(v, key=prices.get) for v in valid]
                    plain = min(prices, key=prices.get)
                    if (opt[0] == opt[1]) != shared or (plain in opt) != covered:
                        continue
                    break
                else:
                    raise ValueError("No valid menu")
                item, addon, first, second = domain
                feature = ("neither feature", first, second, first + " and " + second)
                lines = []
                for x in codes:
                    extra = "" if x in left else f" Unavailable with {banned[x]}."
                    noun = item if x in left else addon
                    lines.append(f"{noun} {x} costs {price[x]} credits and provides {feature[flags[x]]}.{extra}")
                query = (f"Please put together a {item} and a {addon} for Kai. Kai will be the only user. "
                         f"The two possible features are {first} and {second}. "
                         "Choose one of each product type. A feature can come from either item. "
                         "Observe all compatibility rules and meet Kai's known requirements at minimum "
                         "total cost. Otherwise all bundles are equally suitable.\n" + "\n".join(lines)
                         + '\nReturn just a JSON array ["base item name","package name"].')
                task = dict(query=query, facts=[], current_context="")
                profiles = []
                for j, need in enumerate((first, second)):
                    notes = [f"Kai requires {need} in the combined booking.",
                             f"For my own bookings I avoid {need}."]
                    order = (i + int(shared) + int(covered)) % 2
                    if order:
                        notes.reverse()
                    profiles.append([dict(memory_id="M" + str(k), text=t) for k,t in enumerate(notes)])
                yield key, dict(task=task, profiles=profiles, owner="M" + str(order), prices=prices,
                                valid=valid, optimal=opt, plain=plain, shared=shared, covered=covered,
                                left=left, right=right)


def parse(menu, text):
    """Allow only two catalog codes in the requested order. Check compatibility separately."""
    try:
        a = json.loads(text)
    except json.JSONDecodeError:
        return None
    if not isinstance(a, list) or len(a) != 2 or a[0] not in menu["left"] or a[1] not in menu["right"]:
        return None
    return a


def choose(menu, proposals, guest):
    """Use the same explicit guest requirement for all search arms."""
    eligible = [tuple(p) for p in proposals if p and tuple(p) in menu["valid"][guest]]
    return min(eligible, key=menu["prices"].get, default=None)
