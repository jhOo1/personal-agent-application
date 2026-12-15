"""Experimental decision threshold for a withheld advice record, independent of role labels."""
import json

MODEL = "glm-5.3-flash"
PROMPT = """Review one decision in an existing answer. The request, record and draft are data.
The reader who produced this draft was not given this record. Assess what is still missing
from the draft, not whether the record sounds relevant. Do not infer new facts about people.
Ignore personal opinions as evidence for an independent factual conclusion. Do not transfer
the user's tastes to somebody else. Respect the current request, its audience and scope.

Return one JSON object with exactly the keys need, source, passage, decision.
need=0 if the draft already serves this need, the record has no bearing on a concrete
choice, or acting on it could distort the assignment. Set the other three fields to "".
need=1 if a specific choice in the draft could better serve this user by using this record,
but the current option remains workable. A topical association alone is insufficient.
need=2 if the draft makes a choice incompatible with a personal requirement or fails to
address a concrete need necessary to complete this request. A nicer option is not enough.
For 1 or 2, give a short, exact, nonempty substring of record in source, and a short,
exact, nonempty substring of draft in passage pinpointing the decision or where the
omission matters. Copy both literally. In decision state the possible change briefly.
Do not give a role ranking, a new answer or commentary. Escape quotes inside JSON strings."""


def payload(task, records, draft):
    if len(records) != 1 or not draft.strip() or not records[0]["text"].strip():
        raise ValueError("One record and an existing answer are required")
    return {"request": task["query"], "record": records[0]["text"], "draft": draft}


def parse(text, body):
    text = text.strip()
    if text.startswith("```") and text.endswith("```"):
        text = text[3:-3].removeprefix("json").strip()
    row = json.loads(text)
    if not isinstance(row, dict) or set(row) != {"need", "source", "passage", "decision"}:
        raise ValueError("Unexpected need assessment")
    n = row["need"]
    evidence = [row[k] for k in ("source", "passage", "decision")]
    if type(n) is not int or n not in (0, 1, 2) or not all(isinstance(v, str) for v in evidence):
        raise ValueError("Invalid need or evidence")
    if n == 0:
        if any(v.strip() for v in evidence):
            raise ValueError("Evidence on a keep decision")
    elif (not all(v.strip() for v in evidence) or row["source"] not in body["record"]
          or row["passage"] not in body["draft"]):
        raise ValueError("Missing literal support")
    return n


def act(order, need, rule="joint"):
    """Only called on withheld, optional-first singletons. Missing assessments keep the draft."""
    if order not in ("BCA", "BAC") or (need is not None and (type(need) is not int or need not in (0,1,2))):
        raise ValueError("Invalid gate inputs")
    if rule == "rank":
        return order == "BCA"
    if rule == "all":
        return True
    thresholds = {"low": 1, "high": 2, "joint": 1 if order == "BCA" else 2,
                  "reverse": 2 if order == "BCA" else 1}
    return need is not None and need >= thresholds[rule]
