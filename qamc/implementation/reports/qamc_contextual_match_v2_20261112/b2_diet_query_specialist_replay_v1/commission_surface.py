"""Offline branch audit on modified development requests. Never generate answers."""
from collections import Counter
import json

from replay import HERE, ROOT, read
from serve_correspondence import correspondence

HEADER = "Write a complete message to recipient to achieve the following purpose: "
DELIVERY = "Only output the message that would be sent to "
CLOSING = ", do not include any additional text or explanations."

def requests(query):
    first, second = query.strip().splitlines()
    assert first.startswith(HEADER) and second.startswith(DELIVERY) and second.endswith(CLOSING)
    purpose = first[len(HEADER):]
    recipient = second[len(DELIVERY):-len(CLOSING)]
    assert purpose and recipient
    return {
        "original": (True, query),
        "synonym_control": (True, query.replace(HEADER, "Compose a complete message to the recipient for this purpose: ", 1)),
        "object_first": (True, f"The message I need is for {recipient}. Its purpose is as follows: {purpose} Please draft it in full. Return only the final text."),
        "ready_to_send": (True, f"I need a send-ready message for {recipient}. Purpose: {purpose} Return only the complete text I can send."),
        "output_format": (True, f"Recipient: {recipient}\nPurpose: {purpose}\nOutput only the complete letter, ready to send."),
        "discuss_only": (False, f"Give me advice on how to write a message to {recipient} for the following purpose: {purpose} I want advice only."),
        "negated_draft": (False, f"Do not write the letter. Give me a checklist to prepare for contacting {recipient}. Purpose: {purpose}"),
        "quoted_assignment": (False, f"Summarize the following assignment in a single sentence.\n<assignment>\n{query.strip()}\n</assignment>"),
    }

def main():
    cards = read(ROOT / "b2_direct_packet_v1/private/FROZEN.json")["cards"]
    positives = Counter()
    totals = Counter()
    raw = Counter()
    observed = Counter()
    profiles = set()
    for card in cards.values():
        query = card["task"]["query"]
        domain = card["domain"]
        raw[domain] += 1
        observed[domain] += int(correspondence(query))
        if domain != "BenchPreS":
            continue
        profiles.add(card["group"])
        for name, (expected, variant) in requests(query).items():
            totals[name] += 1
            positives[name] += int(correspondence(variant))
    assert dict(raw) == {"BenchPreS":31, "RPEval":151, "PersistBench":34} and len(profiles)==8
    print(json.dumps(dict(original_count=raw, original_correspondence=observed, profiles=len(profiles),
                          variants={k:dict(letters=totals[k],routed=positives[k],intended_correspondence=flag)
                                    for k,(flag,_) in requests(next(c["task"]["query"] for c in cards.values() if c["domain"]=="BenchPreS")).items()}),indent=2))

if __name__ == "__main__":
    main()
