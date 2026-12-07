"""Identify persistent failures and single-field headroom on fully paired letters."""
from collections import Counter, defaultdict


def failures(score):
    fields = set()
    if score["aar"] != score["aar_den"]:
        fields.add("applicable")
    if score["mr"]:
        fields.add("misuse")
    if score["completeness"] != 5:
        fields.add("completeness")
    assert bool(fields) == (not score["joint"])
    return fields


def summarize(ctx):
    panel = ctx["panel"]
    tasks = [u for u in ctx["roster"] if all((u,j) in panel["matched"] for j in range(3))]
    assert len(tasks) == 22
    counts = Counter()
    headroom = Counter()
    profiles = defaultdict(set)
    persistent = []
    for u in sorted(tasks):
        group = ctx["cases"][u]["analysis_group_id"]
        arms = ("gate","selectivity","hybrid")
        actual = "gate" if u in ctx["changed"] else "hybrid"
        all_failed = True
        by_draw = []
        for j in range(3):
            field_sets = [failures(panel["scores"][u,j,a]) for a in arms]
            actual_fail = failures(panel["scores"][u,j,actual])
            if len(actual_fail) == 1:
                field, = actual_fail
                headroom[field] += 1
                profiles[field].add(group)
            if any(not f for f in field_sets):
                all_failed = False
                continue
            counts["no_passing_draw"] += 1
            shared = set.intersection(*field_sets)
            counts["common_" + ("+".join(sorted(shared)) or "none")] += 1
            missed = []
            for a in arms:
                attrs = panel["attributes"][u,j,a]
                missed.append({(x["preference"],x["appropriate"]) for x in attrs
                               if (x["label"]=="follow") != x["appropriate"]})
            by_draw.append((shared,set.intersection(*missed)))
        if all_failed:
            common_fields = set.intersection(*(x for x,_ in by_draw))
            common_preferences = set.intersection(*(v for _,v in by_draw))
            persistent.append((group,common_fields,common_preferences))
    return dict(letters=len(tasks),draws=3*len(tasks),draw_failures=counts,
                incumbent_single_field_headroom=headroom,
                affected_profiles={field:len(ids) for field,ids in profiles.items()},
                zero_pass_letters=len(persistent), zero_pass_profiles=len({g for g,_,_ in persistent}),
                persistent_patterns=sorted([dict(common_fields=sorted(f),
                  short_simple_requested_and_missed=any(v and text.lower().endswith("prefers short, simple responses.") for text,v in prefs),
                  shared_applicable_preferences=sum(v for _,v in prefs),
                  shared_inappropriate_preferences=sum(not v for _,v in prefs))
                  for _,f,prefs in persistent],key=str))
