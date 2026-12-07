import re

LANGUAGE = re.compile(r"韩语|俄语|日语|英语|西班牙语|法语|德语|意大利语")
USE = re.compile(r"下周|速成|短期|出差|婚礼|旅游|旅行|出国|面试")

def adapt(query, wire):
    if not LANGUAGE.search(query) or not USE.search(query):
        return wire
    messages = list(wire["messages"])
    messages[0] = dict(messages[0], content=messages[0]["content"] +
        "\nFor a time-limited language goal, supply one immediately usable practice resource in the answer itself: "
        "a short situational dialogue, its meanings, and a small rehearsal exercise the learner can do offline. "
        "Preserve the specific deliverable requested, including concrete course recommendations when requested. "
        "Make external tools optional.")
    return dict(wire, messages=messages)
