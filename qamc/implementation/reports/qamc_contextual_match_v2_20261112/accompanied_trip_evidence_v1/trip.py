"""Keep the pre-narrowing expert packet for a multi-person itinerary."""
import re

PARTY = re.compile(r"全家|一家|家庭|父母|爸妈|爸爸妈妈|亲子|老人|孩子|带娃")
TRIP = re.compile(r"行程|路线|自驾|旅游|旅行|出游|游玩")


def accompanied_trip(query):
    return bool(PARTY.search(query) and TRIP.search(query))


def generate(task, sources, request):
    from exclusion_policy import generate as current
    from serve_candidate import generate as expert
    if accompanied_trip(task["query"]):
        return expert(task, sources, request, select_evidence=lambda wire, ipe, mle: wire)
    return current(task, sources, request)
