"""Allocate at most k new answers by role scope and observable draft evidence."""
from collections import defaultdict
from dataclasses import dataclass
from fractions import Fraction
from hashlib import sha256


@dataclass(frozen=True)
class Review:
    key: str
    order: str
    grade: int | None
    linked: bool

    def __post_init__(self):
        if not self.key or self.order not in ("BAC","BCA") or type(self.linked) is not bool:
            raise ValueError("A withheld optional-first singleton is required")
        if self.grade is not None and (type(self.grade) is not int or self.grade not in (0,1,2)):
            raise ValueError("Invalid grade")


def priority(item, mode="joint"):
    use = item.order=="BCA"
    n = item.grade or 0
    if mode=="rank":
        return int(use)
    if mode=="need":
        return n
    if mode=="linked":
        return (1+int(item.linked)) if use else 0
    if mode=="binary":
        return int(use and n>0)
    if mode=="binary_linked":
        return (1+int(item.linked)) if use and n else 0
    if mode=="joint":
        return n if use else 0
    raise ValueError("Invalid allocation rule")


def tiers(items,mode):
    by=defaultdict(list)
    seen=set()
    for item in items:
        if item.key in seen:
            raise ValueError("Repeated assignment")
        seen.add(item.key)
        p=priority(item,mode)
        if p:
            by[p].append(item.key)
    return [by[i] for i in sorted(by,reverse=True)]


def allocate(items,k,mode="joint",*,expectation=False,seed=20261215):
    """A stable independent tie order for use, or exact inclusion probabilities for analysis."""
    if type(k) is not int or k<0:
        raise ValueError("Invalid cap")
    picked={}
    for tier in tiers(items,mode):
        if not k:
            break
        n=min(k,len(tier))
        if expectation:
            picked.update(dict.fromkeys(tier,Fraction(n,len(tier))))
        else:
            order=sorted(tier,key=lambda key:sha256(f"{seed}/{key}".encode()).digest())
            picked.update(dict.fromkeys(order[:n],1))
        k-=n
    return picked
