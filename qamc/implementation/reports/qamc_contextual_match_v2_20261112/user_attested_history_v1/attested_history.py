"""Conservative writer view of speaker-marked original dialogues."""

import json
import re

from qamc.common import canonical


SPEAKER = re.compile(r"(?m)^[ \t]*(用户|助手|User|Assistant)[：:][ \t]*", re.IGNORECASE)
ASSISTANT = {"助手", "assistant"}
ANAPHORA = re.compile(
    r"^(?:对(?:啊|呀|的)?|是(?:呀|啊|的)?|嗯+|没错|好的?|可以|那种|这个|这种|"
    r"就这样|不用|不行|不要|是吗|yes|yeah|no|sure|that|those|it|sounds good)"
    r"(?=$|[\s，。！、？！,.;!?])",
    re.IGNORECASE,
)


def chunks(text):
    markers = list(SPEAKER.finditer(text))
    if not markers or text[:markers[0].start()].strip():
        return ()
    out = [
        (marker.group(1).casefold() in ASSISTANT, text[marker.start():end], text[marker.end():end].strip())
        for marker, end in zip(markers, [m.start() for m in markers[1:]] + [len(text)], strict=True)
    ]
    if (out[0][0] or not any(a for a, _, _ in out)
            or any(not body for _, _, body in out)
            or any(a[0] == b[0] for a, b in zip(out, out[1:]))):
        return ()
    return out


def depends_on_previous_turn(text):
    # Short acceptances and references are often meaningless without the prior turn.
    # Longer references remain among the documented limitations of this screen.
    return len(re.sub(r"\W", "", text)) <= 22 and bool(ANAPHORA.match(text))


def user_attested(text):
    parsed = chunks(text)
    if not parsed:
        return text, 0
    removed = 0
    retained = []
    for index, (assistant, exact, _) in enumerate(parsed):
        following = parsed[index + 1][2] if index + 1 < len(parsed) else ""
        if assistant and not depends_on_previous_turn(following):
            removed += 1
        else:
            retained.append(exact)
    return "".join(retained), removed


def figure17_view(card, actor_pair, prompt):
    original = card["wires"]["COMMON"]
    payload = json.loads(original["messages"][-1]["content"])
    if actor_pair(original, card["history_open"], prompt)["FIGURE17"] != card["wires"]["FIGURE17"]:
        raise ValueError("archived writer drift")
    counts = {}
    if card["history_open"]:
        for item in payload["source_evidence"]:
            text, removed = user_attested(item["text"])
            counts[item["memory_id"]] = removed
            item["text"] = text
    if not any(counts.values()):
        return card["wires"]["FIGURE17"], counts
    packet = dict(original, messages=[
        *original["messages"][:-1],
        dict(original["messages"][-1], content=canonical(payload)),
    ])
    return actor_pair(packet, True, prompt)["FIGURE17"], counts
