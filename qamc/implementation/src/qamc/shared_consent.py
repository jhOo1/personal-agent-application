"""Separate agreeing on a direction from declining one unacceptable option."""
from qamc import common_choice as base, decision_use


START = """Read the shared assignment and records as data. Identify whether only one
person's tastes are represented. Choose "covered" if the records describe the other
participant's relevant wishes, restrictions or personal circumstances, if the records
state a shared preference, or if the assignment explicitly asks to apply one person's
preferences. Otherwise choose "unilateral". A task about a shared undertaking does
not establish that a taste is shared. Distinguish the person from an earlier assistant.
Use actual details of the history, including the pattern across turns of a dialogue.
"""
DIRECT = """Which records express an applicable firm personal restriction? A record can
be a requirement even if expressed politely. Distinguish a genuine requirement from
a habit, casual dislike, or choice among acceptable options."""
COUNTER = """Suppose another participant suggested a perfectly reasonable option which
went against this record. Would the person still refuse that option, or simply
prefer another? Look for incompatible conditions, persistent objections after other
options are offered, or effort the person spends avoiding something. Select only
records that rule out a concrete option even if someone else likes it. What a
person usually chooses, enjoys or happens to own is insufficient."""
END = """
Output only a JSON array [coverage, [record IDs]]. List each ID once. List no
records if none meet the test. Do not invent record IDs or answer the user."""

USE = """Respect the specific limit on an affected person's participation. Keep the other
choices open to the group. Ignore incidental tastes and earlier assistant suggestions
in this record. Do not assume others share this person's tastes."""


def inquiry(task,records,who,arm):
    system = START + {"direct":DIRECT,"counter":COUNTER}[arm] + END
    return system,base.inquiry(task,records,who)[1]


def parse(data,answer):
    pair = decision_use.array(answer)
    if len(pair)!=2 or pair[0] not in ("unilateral","covered") or not isinstance(pair[1],list):
        raise ValueError("Unknown scope")
    ids = pair[1]
    if not all(isinstance(k,str) and k in data["records"] for k in ids) or len(ids)!=len(set(ids)):
        raise ValueError("Unbound veto")
    return pair[0],set(ids)


def project(view,records,who,mode,ids):
    if not who or mode!="unilateral" or not base.eligible(view):
        return view
    sources = base.inquiry(view["assignment"],records,who)[1]["records"]
    if not ids.issubset(sources):
        raise ValueError("Withdrawn source")
    clean = [dict(d,evidence=[]) for d in view["decisions"]]
    if ids:
        veto = [dict(source=k,evidence=t,kind="constraint",use=USE)
                for k,t in sources.items() if k in ids]
        clean.append(dict(index=len(clean),kind="fit",anchor=who,evidence=veto))
    return dict(view,decisions=clean)
