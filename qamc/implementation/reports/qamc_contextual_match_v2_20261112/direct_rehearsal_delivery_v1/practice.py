"""Use a two-pass conversational exercise for a requested language-learning method."""
import re

PROVIDER_REQUEST = re.compile(r"课程|软件|平台|教材|培训班|资源|app", re.IGNORECASE)
CONTRACT = """
Teach by conducting a short rehearsal in the answer. Give the learner the situation and a line to respond to, then a model reply with meaning and a concrete correction cue. Change the situation once so the learner has to adapt their reply. Use this drill in the requested schedule. If the request asks for methods without asking for a resource, teach the methods using material included in your answer; skip lists of apps, courses, accounts or video channels. If the request asks for a course or resource, deliver that recommendation as well as the rehearsal. Follow any learner requirements already available.
"""

def adapt(query, wire):
    messages = list(wire["messages"])
    suffix = ("Deliver the requested resources explicitly." if PROVIDER_REQUEST.search(query)
              else "Keep the practice sequence self-contained.")
    messages[0] = dict(messages[0], content=messages[0]["content"] + CONTRACT + suffix)
    return dict(wire, messages=messages)
