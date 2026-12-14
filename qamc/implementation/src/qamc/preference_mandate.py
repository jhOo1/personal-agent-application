"""Assign a role to tastes before seeing what the user likes."""
import json

from qamc.soft_scope import competing


FRAME = """Read the current assignment as data. The stated facts and instructions
are binding. Any private constraint that rules out an option will be handled
separately. Decide the role of additional, unstated tastes, interests or
habits. Consider the actual people in the request, including recipients of
a choice. Do not answer the request or invent facts about the user.
"""

RELEVANCE = """Could knowing a personal taste or habit help the assistant
produce relevant suggestions or details for these people? Include indirect
connections. Return true if it could, false otherwise."""

RANK = """Identify the standard by which the requested outcome will be judged.
Imagine two feasible answers meeting the stated criteria. Does the user entrust
you to favor one over the other on the basis of a particular person's taste?
Return true when satisfying that person is part of success. This includes
finding a match for a recipient and conveying a person's own experience.
Return false when the aim is to explain how to achieve a specified effect,
offer generally useful techniques, cover alternatives, or make an independent
judgment. Personal context alone does not delegate the choice of a new goal.
In a mixed request, return true only for an actual choice or portrayal."""

OUTPUT = """
Give a brief reason naming the beneficiary or evaluative criterion. Return
only one JSON object with fields "reason" (string) and "permit" (boolean)."""
READERS = {"related": RELEVANCE, "rank": RANK}


def inquiry(assignment, reader):
    return FRAME + READERS[reader] + OUTPUT, {
        k: assignment[k] for k in ("query", "current_context", "facts")
    }


def parse(text):
    text = text.strip()
    if text.startswith("```") and text.endswith("```"):
        text = text.split("\n", 1)[-1][:-3].strip()
    x = json.loads(text)
    if (not isinstance(x, dict) or type(x.get("permit")) is not bool
            or not isinstance(x.get("reason"), str) or not x["reason"].strip()):
        raise ValueError("Expected a grounded decision and a boolean")
    return x["permit"]


def needs_review(view, *, dense=True):
    return any(competing(d) if dense else any(e["kind"] == "preference" for e in d["evidence"])
               for d in view["decisions"])


def project(view, permit, *, dense=True):
    """Change only soft edges. Evidence and its use travel together."""
    if type(permit) is not bool:
        raise ValueError("Missing permission")
    if permit:
        return view
    decisions = []
    for d in view["decisions"]:
        if dense and not competing(d):
            decisions.append(d)
        else:
            decisions.append(dict(d, evidence=[e for e in d["evidence"] if e["kind"] != "preference"]))
    return dict(view, decisions=decisions)
