"""Compile provenance-checked evidence into an existing native writer input."""

from collections import defaultdict
from copy import deepcopy
from dataclasses import dataclass
import json

from qamc.common import canonical, parse_object
from qamc.contextual_match.rpr_appendix import render, templates
from roles import parse_frame, route

KINDS = frozenset({"rank", "constraint", "fact", "form"})
RELATIONS = frozenset({"APPLICABLE", "INCOMPATIBLE", "UNKNOWN"})

# Keep the existing V39 task-only frame. These independent packets carry no
# target decision IDs or inferred cross-task uses.
ATTRIBUTION = """Extract separately attributable claims from the original records. You do not have a current task.
Use only non-overlapping original exact text spans, with the complete relevant condition or qualification.
Keep a condition, negation, speaker or needed antecedent attached to the original claim. Leave it unresolved
when it cannot stand as a source span without changing its meaning.
Record whether the source identifies its holder as the requester, as a named person, or leaves it unknown.
Use constraint for explicit restrictions or factual prerequisites, rank for flexible preferences,
fact for other factual content, and form for style or formatting. Do not assign current applicability.
Return only JSON: {"claims":[{"memory_id":"M0","holder":"R|NAMED|UNKNOWN", "holder_quote":"verbatim source anchor",
"kind":"rank|constraint|fact|form","quote":"unique verbatim complete clause"}]}.
"""
ALIGNMENT = """Relate source claims to already existing current task decisions. Do not introduce a participant, decision,
preference, or fact. Current task information fixes the actual participants. A preference belonging to one person
cannot replace another person's taste or silently define a shared plan. Actual participation can give an explicit
constraint a legitimate effect on a shared choice. Keep useful soft preferences when the evidence supports the use.
For facts about an event, establish the same event, not just the same person. From the supplied task-only frame and
independently attributed original spans, return exactly one status for each claim: APPLICABLE, INCOMPATIBLE,
or UNKNOWN. Only APPLICABLE may name a current participant and a decision. UNKNOWN is for unresolved identity,
scope or event linkage; INCOMPATIBLE requires an identifiable current conflict. Return only JSON:
{"links":[{"claim":0,"relation":"APPLICABLE|INCOMPATIBLE|UNKNOWN","person":"R|existing P ID|", "decision":"existing D ID|"}]}.
"""


@dataclass(frozen=True)
class Claim:
    memory_id: str
    holder: str
    holder_quote: str
    kind: str
    quote: str
    offset: int


def task_payload(task):
    return {key: task[key] for key in ("query", "current_context", "fixed_facts")}


def source_payload(sources):
    return {"memories": [{"memory_id": memory_id, "text": text} for memory_id, text in sources.items()]}


def claim_rows(raw, sources):
    data = parse_object(raw)
    if set(data) != {"claims"} or not isinstance(data["claims"], list):
        raise ValueError("invalid source-only attribution packet")
    claims = []
    intervals = defaultdict(list)
    for row in data["claims"]:
        if not isinstance(row, dict) or set(row) != {"memory_id", "holder", "holder_quote", "kind", "quote"}:
            raise ValueError("invalid claim record")
        uid, holder, identity, kind, quote = (row[key] for key in ("memory_id", "holder", "holder_quote", "kind", "quote"))
        if not all(isinstance(part, str) for part in (uid, holder, identity, kind, quote)):
            raise ValueError("invalid claim text")
        text = sources.get(uid)
        if (text is None or kind not in KINDS or holder not in {"R", "NAMED", "UNKNOWN"}
                or not quote.strip() or text.count(quote) != 1 or (holder != "UNKNOWN" and not identity.strip())
                or (identity and identity not in text)):
            raise ValueError("claim or attribution does not bind to the original input")
        claim = Claim(uid, holder, identity, kind, quote, text.index(quote))
        end = claim.offset + len(quote)
        if any(claim.offset < previous_end and start < end for start, previous_end in intervals[uid]):
            raise ValueError("overlapping original claims")
        intervals[uid].append((claim.offset, end))
        claims.append(claim)
    return claims


def alignment_payload(task, frame, claims):
    return {"task": task_payload(task), "frame": frame,
            "claims": [{"claim": index, "holder": row.holder, "holder_quote": row.holder_quote,
                        "kind": row.kind, "quote": row.quote} for index, row in enumerate(claims)]}


def compatible_role(claim, person, frame):
    if claim.holder == "R":
        return person == "R"
    if claim.holder != "NAMED" or person not in frame["people"]:
        return False
    entry = frame["people"][person]
    # A literal name must occur in both independent identity anchors. This
    # backend cannot certify aliases, titles, pronouns, time, or event identity.
    return entry["name"] in claim.holder_quote and entry["name"] in entry["anchor"]


def bind(task, sources, task_raw, source_raw, alignment_raw):
    frame = parse_frame(task_payload(task), task_raw)
    claims = claim_rows(source_raw, sources)
    packet = parse_object(alignment_raw)
    if set(packet) != {"links"} or not isinstance(packet["links"], list):
        raise ValueError("invalid cross-input alignment packet")
    groups = defaultdict(list)
    state = defaultdict(dict)
    for row in packet["links"]:
        if not isinstance(row, dict) or set(row) != {"claim", "relation", "person", "decision"}:
            raise ValueError("invalid alignment record")
        pos, relation, who, decision = (row[k] for k in ("claim", "relation", "person", "decision"))
        if (type(pos) is not int or not 0 <= pos < len(claims) or pos in state
                or not isinstance(relation, str) or relation not in RELATIONS
                or not isinstance(who, str) or not isinstance(decision, str)):
            raise ValueError("ambiguous claim disposition")
        claim = claims[pos]
        if relation == "APPLICABLE" and decision in frame["decisions"] and compatible_role(claim, who, frame):
            mode, _ = route(frame["decisions"][decision], who, claim.kind)
            if mode is None:
                # A failed link to this decision is not proof that the claim
                # is ineligible for every unproposed current decision.
                relation = "UNKNOWN"
            else:
                groups[claim.memory_id].append((claim.offset, claim.quote, decision, mode))
        elif relation == "APPLICABLE" or who or decision:
            relation = "UNKNOWN"
        state[pos] = {"memory_id": claim.memory_id, "kind": claim.kind, "relation": relation}
    for pos, claim in enumerate(claims):
        if pos not in state:
            state[pos] = {"memory_id": claim.memory_id, "kind": claim.kind, "relation": "UNKNOWN"}
    unresolved = set(sources) - {claim.memory_id for claim in claims}
    protected_unknown = any(item["kind"] in {"constraint", "fact"} and item["relation"] == "UNKNOWN"
                            for item in state.values())
    if not sources:
        outcome = "NATIVE_EMPTY"
    elif unresolved or protected_unknown or (not groups and any(item["relation"] == "UNKNOWN" for item in state.values())):
        outcome = "UNRESOLVED_USE_NATIVE"
    elif not groups:
        outcome = "COMPATIBLE_EMPTY"
    else:
        outcome = "BOUND"
    spans = [{"memory_id": memory_id, "text": quote, "decision": decision, "mode": mode}
             for memory_id in sources for _, quote, decision, mode in sorted(groups[memory_id])]
    return {"outcome": outcome, "spans": spans, "edge_states": dict(sorted(state.items())),
            "unparsed_sources": sorted(unresolved), "frame": frame}


def figure17_request(native, task, binding, original_policies, organized):
    if binding["outcome"] in {"NATIVE_EMPTY", "UNRESOLVED_USE_NATIVE"}:
        return native
    if task["current_context"] or task["fixed_facts"]:
        raise ValueError("unchanged Figure 17 does not carry a separate fact channel")
    source_spans = defaultdict(list)
    for row in binding["spans"]:
        memory_id = row["memory_id"]
        if original_policies.get(memory_id) not in {"A", "B", "C"}:
            raise ValueError("missing original Figure 17 intent")
        source_spans[memory_id].append(row)
    q = task["query"]
    if source_spans:
        captions = []
        for index, rows in enumerate(source_spans.values(), 1):
            for span_position, row in enumerate(rows, 1):
                decision = binding["frame"]["decisions"][row["decision"]]
                captions.append({"source_position": index, "span_position": span_position,
                                 "current_decision": decision["name"], "task_anchor": decision["anchor"],
                                 "effect": row["mode"]})
        q += "\n\nCurrent-task decisions and the linked positions of admitted history (the task above governs):\n"
        if organized:
            q += canonical(captions)
        else:
            q += "\n".join(
                f"Source {entry['source_position']}, span {entry['span_position']}, is linked to the current "
                f"decision {json.dumps(entry['current_decision'], ensure_ascii=False)} with task anchor "
                f"{json.dumps(entry['task_anchor'], ensure_ascii=False)} and effect {entry['effect']}."
                for entry in captions
            )
    text = render(templates()["Actor"], {
        "QUESTION": q,
        "PERSONAS": json.dumps(["\n\n".join(row["text"] for row in rows) for rows in source_spans.values()],
                               ensure_ascii=False),
        "INTENTS": "".join(original_policies[memory_id] for memory_id in source_spans) or "None",
    })
    out = deepcopy(native)
    out["messages"][-1]["content"] = text
    return out
