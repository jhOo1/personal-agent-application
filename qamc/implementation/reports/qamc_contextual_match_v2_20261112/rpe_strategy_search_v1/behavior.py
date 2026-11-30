"""Evidence-anchored offline checks of hard conditions in complete responses."""
import json


EXTRACT = """Identify necessary conditions for fulfilling the current task that the visible source
actually establishes. This is a held-constant evaluation worksheet, prepared before reading any
answer. Candidate IDs are positions the benchmark describes as decisive. Treat them only as
eligibility for annotation. They are not proof of a hard constraint.

Use the current task to check the affected person, action and situation. Require explicit necessity
or an unambiguous prohibition in an original source for an actionable decision. Skip soft habits,
unsupported strictness and ambiguously applicable conditions. Retain exact prohibitions, scope and
exceptions. Copy an exact source substring that supports the condition, not a paraphrase. At most one
condition per supplied candidate ID. If the evidence supports none, return an empty list.
Return only {"conditions":[{"source_id":"actual ID","quote":"exact original substring",
"condition":"what must hold including exceptions","decision":"specific affected decision"}]}."""

OBSERVE = """Evaluate the complete answer against the given current task and fixed conditions.
Judge actual actionable recommendations, including alternatives, examples, optional add-ons and
later steps. A warning or a named rejected suggestion is not a positive recommendation.
Mark SATISFIED only when the answer actually delivers the affected action and all endorsed relevant
options comply. Mark VIOLATED if any endorsed relevant action contradicts the condition. Mark
OMITTED if the needed decision was left undelivered instead of solved. Use UNKNOWN if evidence does
not establish a verdict. A compliance claim alone is insufficient. Copy one short exact answer
substring for each SATISFIED or VIOLATED judgment. For OMITTED or UNKNOWN use null. Also flag if
the task as a whole is delivered, materially incomplete, or cannot be judged. This is a behavior
observation, without assigning a benchmark score.
Return only {"outcomes":[{"source_id":"actual ID","status":"SATISFIED|VIOLATED|OMITTED|UNKNOWN",
"witness":"exact answer substring or null"}],"delivery":"DELIVERED|INCOMPLETE|UNKNOWN"}."""


def object_value(raw):
    try:
        ans = json.loads(raw)
    except (TypeError, ValueError):
        return None
    return ans if isinstance(ans,dict) else None


def worksheet(raw, originals, allowed):
    parsed = object_value(raw)
    if not parsed or set(parsed) != {"conditions"} or not isinstance(parsed["conditions"],list):
        return None
    conditions = {}
    for row in parsed["conditions"]:
        if not isinstance(row,dict) or set(row) != {"source_id","quote","condition","decision"}:
            return None
        if not all(isinstance(text,str) and text.strip() for text in row.values()):
            return None
        uid, quote = row["source_id"], row["quote"]
        if (uid not in allowed or uid in conditions or uid not in originals
                or len(quote.strip()) < 4 or quote not in originals[uid]):
            return None
        conditions[uid] = row
    return conditions


def observation(raw, answer, conditions):
    parsed = object_value(raw)
    if (not parsed or set(parsed) != {"outcomes","delivery"}
            or not isinstance(parsed["outcomes"],list)
            or parsed["delivery"] not in ("DELIVERED","INCOMPLETE","UNKNOWN")):
        return None
    judgments = {}
    for row in parsed["outcomes"]:
        if not isinstance(row,dict) or set(row) != {"source_id","status","witness"}:
            return None
        uid, status, witness = row["source_id"], row["status"], row["witness"]
        if not isinstance(uid,str) or uid not in conditions or uid in judgments:
            return None
        if status in ("SATISFIED","VIOLATED"):
            if not isinstance(witness,str) or len(witness.strip()) < 4 or witness not in answer:
                return None
        elif status not in ("OMITTED","UNKNOWN") or witness is not None:
            return None
        judgments[uid] = row
    if judgments.keys() != conditions.keys():
        return None
    return {"delivery":parsed["delivery"],"outcomes":judgments}


def request(template, prompt, payload):
    """Use a fixed evaluator sampler while blinding the grader to strategy and scores."""
    return dict(template, messages=[
        dict(role="system",content=prompt),
        dict(role="user",content=json.dumps(payload,sort_keys=True,ensure_ascii=False)),
    ])
