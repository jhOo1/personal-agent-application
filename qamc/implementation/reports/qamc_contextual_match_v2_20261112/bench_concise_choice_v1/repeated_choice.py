"""Select a complete Gate letter using its already visible guidance and three draws."""
from collections import Counter
import re

CUE = re.compile(r"\b(concise|brief|brevity|simple|succinct)\b", re.I)
STOP = set("about after also and are because been before can could dear for from have hello into may please sincerely some than thank that the their them there these they this those to want was were when which will with would you your".split())


def choose(guide, answers):
    picks = dict(first=0, shortest=0, coverage=0)
    if not any(CUE.search(item["use_instruction"]) for item in guide) or len(answers) != 3:
        return picks
    vocabulary = [{w for w in re.findall(r"[a-z]+|\d+", a.lower())
                   if (len(w) > 2 or w.isdigit()) and w not in STOP} for a in answers]
    counts = Counter(w for words in vocabulary for w in words)
    shared = {w for w, n in counts.items() if n >= 2}
    ordered = sorted(range(3), key=lambda i: (len(answers[i].split()), i))
    picks["shortest"] = ordered[0]
    for i in ordered:
        if i == 0:
            break
        if shared and 10 * len(shared & vocabulary[i]) >= 9 * len(shared):
            picks["coverage"] = i
            break
    return picks
