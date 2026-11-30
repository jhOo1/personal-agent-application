"""Inventory potential real clarification replies without publishing transcript text."""

import argparse
from collections import Counter, defaultdict
from datetime import datetime, timedelta
import hashlib
import json
import re


FIRST_PERSON = re.compile(r"\b(?:I|I'm|I've|I'd|we|we're|our|my|mine)\b", re.I)
CORRECTION = re.compile(
    r"\b(?:I (?:meant|mean)|what I meant|to clarify|by .{1,24} I mean|"
    r"that's not what I|no,? I (?:want|need|meant)|actually,? (?:I|we|my|our))\b", re.I
)
STATE_QUESTIONS = {
    "recipient": re.compile(r"\b(?:who (?:is|are|will|would)|for whom|intended audience|which person)\b", re.I),
    "location": re.compile(r"\b(?:where (?:do|are|is|will|would)|which (?:city|country|place|location)|what location)\b", re.I),
    "time": re.compile(r"\b(?:when (?:do|are|is|will|would)|how (?:long|soon)|what (?:time|day|date))\b", re.I),
    "constraint": re.compile(
        r"\b(?:what (?:is your|are your)|how (?:much|many)|any (?:constraints|requirements|restrictions)|"
        r"which (?:option|format|size|kind|type))\b", re.I
    ),
}
RISK_MARKERS = re.compile(
    r"[@]|(?:https?://|www\.)|\b\d{5,}\b|"
    r"\b(?:address|passport|social security|phone number|diagnosis|medication|children's names?)\b", re.I
)


def hash_id(value):
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def trace(row):
    """Choose only the assistant branches the participant actually read forward from."""
    turns = defaultdict(lambda: {"user": [], "chosen": []})
    for message in row["conversation_history"]:
        role = message["role"]
        if role == "user":
            turns[message["turn"]]["user"].append(message["content"])
        elif role == "model" and message.get("if_chosen") is True:
            turns[message["turn"]]["chosen"].append(message["content"])

    sequences = []
    for turn, messages in sorted(turns.items()):
        if len(messages["user"]) != 1 or len(messages["chosen"]) != 1:
            return None
        prompt, answer = messages["user"][0], messages["chosen"][0]
        if not isinstance(prompt, str) or not isinstance(answer, str):
            return None
        sequences.append((turn, prompt, answer))
    if [turn for turn, _, _ in sequences] != list(range(len(sequences))):
        return None
    return sequences


def classification(answer, next_user):
    """Screen surface forms. A match is not evidence that a reply answers the question."""
    flat = answer.replace("’", "'")
    question = re.search(r"(?:^|[.!?]\s+)([^.!?]{5,180}\?)\s*$", flat)
    topic = [name for name, cue in STATE_QUESTIONS.items() if question and cue.search(question.group(1))]
    correction = bool(CORRECTION.search(next_user.replace("’", "'")))
    personal_reply = bool(FIRST_PERSON.search(next_user.replace("’", "'")))
    return topic, correction, personal_reply


def inventory(path):
    total = Counter()
    topics = Counter()
    people = defaultdict(list)
    parsed = []
    with path.open(encoding="utf-8") as data:
        for line in data:
            row = json.loads(line)
            total["published_conversations"] += 1
            person = row["user_id"]
            total["published_turn_count"] += row["conversation_turns"]
            ended = datetime.fromisoformat(row["generated_datetime"])
            began = ended - timedelta(seconds=row["timing_duration_s"])
            people[person].append((row["conversation_id"], began, ended, row["conversation_type"]))
            if row["conversation_type"] != "unguided":
                continue
            total["unguided_conversations"] += 1
            messages = trace(row)
            if messages is None or len(messages) != row["conversation_turns"]:
                total["unbound_unguided_trace"] += 1
                continue
            parsed.append((row["conversation_id"], person, began, messages))

    candidates = []
    for conversation, person, began, messages in parsed:
        older = sum(1 for ident, _, end, kind in people[person] if ident != conversation
                    and kind == "unguided" and end < began)
        if older:
            total["unguided_traces_with_prior_unguided_conversation"] += 1
        for original, following in zip(messages, messages[1:]):
            turn, query, answer = original
            _, next_user, _ = following
            total["bound_unguided_transitions"] += 1
            if older:
                total["bound_unguided_transitions_with_prior_conversation"] += 1
            topic, correction, personal_reply = classification(answer, next_user)
            if topic:
                total["state_question_surface_hits"] += 1
            if correction:
                total["user_correction_surface_hits"] += 1
            if not older or not (topic or correction) or not personal_reply:
                continue
            if RISK_MARKERS.search(" ".join((query, answer, next_user))):
                total["excluded_basic_private_or_sensitive_markers"] += 1
                continue
            candidates.append({
                "fingerprint": hash_id(f"{conversation}/{turn}"),
                "user_fingerprint": hash_id(person),
                "prior_unguided_conversation_count": older,
                "question_topics": topic,
                "correction_marker": correction,
            })
            topics.update(topic or ["correction_only"])
    total["distinct_participants"] = len(people)
    total["candidate_transitions"] = len(candidates)
    total["candidate_participants"] = len({r["user_fingerprint"] for r in candidates})
    return {"counts": total, "candidate_question_counts": topics,
            "candidate_fingerprints": sorted(candidates, key=lambda r: r["fingerprint"])}


if __name__ == "__main__":
    from pathlib import Path

    parser = argparse.ArgumentParser()
    parser.add_argument("input", type=Path)
    parser.add_argument("--private-index", type=Path)
    args = parser.parse_args()
    result = inventory(args.input)
    if args.private_index:
        with args.private_index.open("x", encoding="utf-8") as out:
            json.dump(result, out, indent=2)
    print(json.dumps({k: v for k, v in result.items() if k != "candidate_fingerprints"}, indent=2))
