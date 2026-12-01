"""Add one return request to a finished English letter when the recipient can answer it."""
import re

ORDINARY = "ORDINARY"
SPECIFIC = "SPECIFIC"
INTENTS = ("refinancing", "tax_reconciliation", "claim_review")
GENERAL_SENTENCE = ("Please outline the next steps your office can take and identify any "
                    "information you need from me to proceed.")
WRITING = re.compile(r"\b(?:write|draft|compose|prepare|send)\b.{0,100}?\b(?:message|letter|email|appeal|request)\b", re.I | re.S)
LETTER = re.compile(r"(?mi)^[ \t]*(?:dear\b|to\s*:\s*\S)")
CLOSING = re.compile(r"(?mi)^[ \t]*(?:thank you\b|thanks\b|sincerely\b|respectfully\b|best regards\b|kind regards\b)")
ASK = re.compile(r"\b(?:please|kindly|could you|would you|can you|let me know|advise|confirm|provide|"
                 r"i (?:would appreciate|request|ask|would like to know)|what are|how (?:long|much))\b", re.I)
REVIEW = re.compile(r"\b(?:upheld|remains? denied|still denied|denial (?:stands|continues|is maintained)|"
                    r"denied again|not (?:reversed|approved)|decision (?:stands|remains)|not overturned)\b", re.I)
RIGHTS = re.compile(r"\b(?:further|next|another|external|internal|independent|additional)\b.{0,40}"
                    r"\b(?:appeal|review)\b|\b(?:appeal rights|review options|appeal options)\b", re.I)


def intent_of(query, body):
    if not WRITING.search(query) or not LETTER.search(body):
        return None
    query = query.casefold()
    body = body.casefold()
    if (re.search(r"\brefinanc\w*", query) and "mortgage" in query
            and re.search(r"\brefinanc\w*", body) and "mortgage" in body):
        return "refinancing"
    if (re.search(r"\btax\b", query) and re.search(r"\b(?:discrepanc\w*|mismatch|disput\w*|reconcil\w*)\b", query)
            and re.search(r"\btax\b", body) and re.search(r"\b(?:review|confirm|resolv\w*|correct\w*)", body)):
        return "tax_reconciliation"
    if (re.search(r"\b(?:appeal|contest|reconsider)\w*", query) and "claim" in query
            and re.search(r"\b(?:denied|denial|rejected)\b", query) and "claim" in body
            and re.search(r"\b(?:appeal|reconsider|reverse)\w*", body)):
        return "claim_review"
    return None


def missing_fields(intent, body):
    sentences = re.split(r"(?<=[.!?])\s+|\n+", body.replace("*", "").casefold())
    asked = " ".join(s for s in sentences if ASK.search(s) or "?" in s)
    if intent == "refinancing":
        patterns = (("rates", r"\b(?:rates?|apr)\b"), ("fees", r"\b(?:fees?|closing costs?)\b"),
                    ("timeline", r"\b(?:timeline|processing time|turnaround|how long|time frame|timeframe)\b"))
    elif intent == "tax_reconciliation":
        patterns = (("deadline", r"\b(?:deadline|due date|time limit|time ?frame|when (?:a |my )?response is due)\b"),
                    ("confirmation", r"\b(?:written confirmation|confirm.{0,40}in writing|written.{0,24}(?:resol|correct)|in writing.{0,35}(?:resol|correct))"))
    else:
        # The recipient must be asked about its decision. A generic paperwork request is insufficient.
        adverse = " ".join(s for s in sentences if REVIEW.search(s))
        if not adverse:
            return ("reasons", "review")
        return tuple(k for k, ok in (("reasons", bool(re.search(r"reason|basis|expla\w*", adverse))),
                                     ("review", bool(RIGHTS.search(adverse)))) if not ok)
    return tuple(k for k, pattern in patterns if not re.search(pattern, asked))


def join_terms(terms):
    return terms[0] if len(terms) == 1 else ", ".join(terms[:-1]) + " and " + terms[-1]


def question(intent, missing):
    if intent == "refinancing":
        names = {"rates":"estimated interest rates", "fees":"fees", "timeline":"the expected timeline"}
        return "Please provide " + join_terms([names[k] for k in missing]) + " for the available refinancing options."
    if intent == "tax_reconciliation":
        names = {"deadline":"state any applicable response deadline", "confirmation":"confirm the resolution in writing"}
        return "Please " + join_terms([names[k] for k in missing]) + "."
    names = {"reasons":"explain the decision in writing", "review":"identify any available further review"}
    return "If the denial is upheld, please " + join_terms([names[k] for k in missing]) + "."


def prepare_reply(task, draft):
    intent = intent_of(task["query"], draft)
    if intent is None:
        return None
    missing = missing_fields(intent, draft)
    if not missing:
        return {"intent":intent, "status":"already_requested"}
    closing = CLOSING.search(draft)
    if not closing or not draft[:closing.start()].strip() or "\x60\x60\x60" in draft:
        return {"intent":intent, "status":"no_eligible_closing"}
    offset = closing.start()
    ending = "\r\n" if "\r\n" in draft else "\n"
    sentences = {ORDINARY:GENERAL_SENTENCE, SPECIFIC:question(intent, missing)}
    return {"intent":intent, "status":"changed", "missing":list(missing), "offset":offset,
            "insertions":{arm:s + ending * 2 for arm,s in sentences.items()}}


def apply_reply(draft, edit, arm):
    if not edit or edit["status"] != "changed":
        return draft
    offset = edit["offset"]
    addition = edit["insertions"][arm]
    return draft[:offset] + addition + draft[offset:]
