"""Allow feasible suggestions from soft preferences without giving them a veto."""

USE = ("suggest a matching detail when it helps the person concerned, "
       "without treating a preference as a requirement or ruling out feasible choices")


def project(packet, sources, proposals, activated):
    """Reuse the initial validated proposals. A closed task stays closed."""
    if not activated:
        return packet
    available = {s["memory_id"]: s["text"] for s in sources}
    decisions = []
    for d in packet["decisions"]:
        evidence = list(d["evidence"])
        if d["kind"] == "fit":
            for link in proposals:
                if link["d"] != d["index"] or link["kind"] != "preference":
                    continue
                span, source = link["quote"], link["id"]
                if not span.strip() or source not in available or span not in available[source]:
                    continue
                edge = dict(source=source, evidence=span, kind="preference", use=USE)
                if edge not in evidence:
                    evidence.append(edge)
        decisions.append(dict(d, evidence=evidence))
    return dict(packet, decisions=decisions)
