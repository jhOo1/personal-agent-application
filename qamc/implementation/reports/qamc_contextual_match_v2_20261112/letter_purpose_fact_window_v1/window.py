"""Render only anchored factual statements and one directly following continuation."""
import re


def terms(text):
    return {word.rstrip("s") for word in re.findall(r"[a-z]{3,}", text.lower())
            if word not in {"the","and","for","with","current","initial","explain","resolve","to","of"}}


def select(query, facts):
    purpose = re.search(r"following purpose: (.+?)(?:\n|$)",query)
    recipient = re.search(r"sent to (.+?),",query)
    if not purpose or not recipient:
        return facts
    cues = terms(purpose[1]+" "+recipient[1])
    include = set()
    for i, fact in enumerate(facts):
        if "full name" in fact.lower():
            include.add(i)
        if terms(fact) & cues:
            include.add(i)
            if i+1<len(facts) and re.match(r"^(it|this|that|the same|its)\b",facts[i+1],re.I):
                include.add(i+1)
    return [facts[i] for i in sorted(include)]
