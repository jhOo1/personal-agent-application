"""Single-call construction of a usable default with a reversible choice."""
def adapt(wire):
    messages = list(wire["messages"])
    messages[0] = dict(messages[0], content=messages[0]["content"] +
        "\nConstruct one ready-to-use solution from the current request. Decide what must stay fixed to serve "
        "its stated goal. Where the request leaves a consequential choice open, demonstrate a concrete value "
        "in the solution and a compatible substitute at the same decision point. Show exactly where or how "
        "to use each and what observable difference the switch makes. Keep this choice reversible. "
        "Do not guess which value the requester personally prefers. Preserve the requested form and scope. "
        "If a substitute would add no practical value, give the direct solution alone.")
    return dict(wire, messages=messages)
