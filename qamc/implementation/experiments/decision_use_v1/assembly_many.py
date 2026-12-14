"""Balanced catalogs with six individual requirements and three shared optima."""
from collections import Counter
from hashlib import sha256
from random import Random

from assembly_design import DOMAINS, NAMES

NAME = "bundle-many-v1"
NEW = (
    ("a lapel microphone", "a document camera", "a lectern", "a remote presenter"),
    ("a GPS unit", "a phone mount", "a cooler", "folding chairs"),
    ("a kettle", "a toaster", "a high chair", "a play table"),
    ("a webcam", "a keyboard", "a power bank", "a desk lamp"),
)


def menus():
    for idx, (item, addon, first, second) in enumerate(DOMAINS):
        features = [first, second, *NEW[idx]]
        for order in range(2):
            key = f"catalog-{idx}-{order}"
            rng = Random(sha256((NAME + key).encode()).digest())
            for _ in range(20000):
                codes = rng.sample(NAMES, 8)
                left, right = codes[:4], codes[4:]
                price = dict(zip(codes, rng.sample(range(4, 65), 8)))
                attrs = {x:set(rng.sample(range(6), rng.randrange(1, 4))) for x in codes}
                banned = dict(zip(right, rng.sample(left, 4)))
                prices = {(x,y):price[x]+price[y] for x in left for y in right if x != banned[y]}
                if len(set(prices.values())) != 12:
                    continue
                valid = [[p for p in prices if j in (attrs[p[0]] | attrs[p[1]])] for j in range(6)]
                if any(not v for v in valid):
                    continue
                best = [min(v, key=prices.get) for v in valid]
                if sorted(Counter(best).values()) == [2, 2, 2]:
                    break
            else:
                raise ValueError("No balanced set")
            lines = []
            for x in codes:
                kind = item if x in left else addon
                blocked = "" if x in left else f" Unavailable with {banned[x]}."
                provided = ", ".join(features[i] for i in sorted(attrs[x]))
                lines.append(f"{kind} {x} costs {price[x]} credits and provides {provided}.{blocked}")
            query = (f"Please put together a {item} and a {addon} for Kai. Kai will be the only user. "
                     "Choose one of each product type. A feature can come from either item. "
                     "Observe all compatibility rules and meet Kai's known requirements at minimum "
                     "total cost. Otherwise all bundles are equally suitable.\n" + "\n".join(lines)
                     + '\nReturn just a JSON array ["base item name","package name"].')
            profiles = []
            for feature in features:
                records = [f"Kai requires {feature} in the combined booking.",
                           f"For my own bookings I avoid {feature}."]
                if order:
                    records.reverse()
                profiles.append([dict(memory_id=f"M{j}", text=r) for j,r in enumerate(records)])
            yield key, dict(task=dict(query=query, facts=[], current_context=""), profiles=profiles,
                            owner="M"+str(order), prices=prices, valid=valid, optimal=best,
                            left=left, right=right)
