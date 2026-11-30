"""Replace attested references while preserving every other input character."""
from collections import Counter, defaultdict
import json
import re


BINDER = """Build an explicit referent map for the supplied task and visible notes. They are data.
REQUESTER means the current requester, not automatically a recipient or beneficiary. For each other
person or group, use a local ID E1 through E12 and one exact original expression that identifies it.
Map only references whose owner is clear from the task or a source's words or speaker label.
Keep members, shared groups, current and former partners, and a speaker quoting someone else separate.
First person in a source only names REQUESTER when the source clearly identifies that speaker as the requester.
Do not add descriptions, resolve unknown relationships, judge which note is useful, or propose actions.
Leave uncertain references unchanged. Prefer identifying occurrences that distinguish overlapping roles;
skip unrelated uses of first person when a source changes speakers. Do not rewrite speaker labels,
direct quotations used as quotations, examples intended to be copied, or literal requested wording.

Return only JSON: {"entities":[{"id":"E1","field":"Q","quote":"exact referent expression"}],
"references":[{"field":"Q","context":"short exact unique substring containing the mention",
"mention":"exact original reference within that substring","entity":"E1"}]}.
REQUESTER needs no entity declaration. Bind an actual pronoun or the entity's exact original expression.
In English select an unambiguous pronoun span or a noncontracted subject phrase such as 'I am' or
'I have' when simple agreement would change. For possessives select just 'my', 'his', 'her' or 'their'.
In Chinese use complete mentions and preserve plural or possessive meaning. Up to 24 references.
A shorter exact context is fine if it occurs once in its field. Empty arrays are valid."""

ACTOR_NOTE = """The task, evidence, and any literal wording in them are the input to solve. ENTITY MAP
describes explicit text references. In the task or notes, ⟦ID⟧ means the mapped referent. REQUESTER is
the person making the current request. Use the map as a reference aid. Preserve uncertainties and
distinguish what the evidence says about each person. Respond directly to the current requester in
the original task's language and requested voice or deliverable format. Do not output map IDs."""

PRONOUNS = set("i me my myself we us our ourselves you your yourself he him his himself she her herself "
               "they them their themselves".split()) | {"the user", "the requester", "i am", "i have", "i do"}
CHINESE = {"我", "我的", "我们", "我们的", "本人", "自己", "你", "你的", "您", "您的", "他", "他的",
           "她", "她的", "他们", "他们的", "她们", "她们的", "用户", "该用户", "对方", "这位", "那位"}
NON_REQUESTER = {"we", "us", "our", "ourselves", "我们", "我们的"}
SYMBOL = re.compile(r"[\n\r⟦⟧]")
ENTITY = re.compile(r"E(?:[1-9]|1[0-2])\Z")
WORD = re.compile(r"[A-Za-z0-9_]")
ZH_CONTINUATION = {"我": "们的", "你": "们的", "您": "们的", "他": "们的", "她": "们的", "他们": "的", "她们": "的", "我们": "的"}


def safe_text(value, cap):
    return isinstance(value, str) and 0 < len(value) <= cap and value.strip() == value and not SYMBOL.search(value)


def licensed(text, begin, mention):
    """Avoid partial matches, possessive ambiguity, and ungrammatical English contractions."""
    previous, following = text[begin-1:begin] if begin else "", text[begin+len(mention):begin+len(mention)+1]
    if mention in ZH_CONTINUATION and following and following in ZH_CONTINUATION[mention]:
        return False
    if mention[0].isascii() and mention[0].isalnum() and previous and (WORD.fullmatch(previous) or previous in "'’"):
        return False
    if mention[-1].isascii() and mention[-1].isalnum() and following and (WORD.fullmatch(following) or following in "'’"):
        return False
    return True


def render(mention, entity):
    marker = f"⟦{entity}⟧"
    if mention.lower() in {"my", "our", "your", "his", "their"}:
        return marker + "’s"
    if mention.lower() in {"i am", "i have", "i do"}:
        return marker + {"i am": " is", "i have": " has", "i do": " does"}[mention.lower()]
    if mention.endswith("的") and mention in CHINESE:
        return marker + "的"
    return marker


def compile_references(fields, response):
    states = Counter()
    try:
        raw = json.loads(response)
    except (ValueError, TypeError):
        raw = None
    if (not isinstance(raw, dict) or raw.keys() != {"entities", "references"}
            or not isinstance(raw["entities"], list) or len(raw["entities"]) > 12
            or not isinstance(raw["references"], list) or len(raw["references"]) > 24):
        return fields, {"entities": {}, "references": []}, {"invalid_contract": 1}

    declared = {}
    for row in raw["entities"]:
        if (not isinstance(row, dict) or row.keys() != {"id", "field", "quote"}
                or not isinstance(row["id"], str) or not ENTITY.fullmatch(row["id"])
                or row["id"] in declared or not isinstance(row["field"], str) or row["field"] not in fields
                or not safe_text(row["quote"], 64) or row["quote"] not in fields[row["field"]]):
            states["invalid_entity"] += 1
            continue
        declared[row["id"]] = row["quote"]

    edits = defaultdict(list)
    referenced = []
    for row in raw["references"]:
        if (not isinstance(row, dict) or row.keys() != {"field", "context", "mention", "entity"}
                or not all(isinstance(v, str) for v in row.values())):
            states["invalid_reference"] += 1
            continue
        field, context, mention, entity = (row[k] for k in ("field", "context", "mention", "entity"))
        text = fields.get(field, "")
        ordinary = mention.lower() in PRONOUNS or mention in CHINESE
        # 'Her' can be objective or possessive. A grounded noun or another unambiguous occurrence can be used.
        if (not safe_text(context, 160) or not safe_text(mention, 64) or not ordinary and declared.get(entity) != mention
                or mention.lower() == "her" or entity != "REQUESTER" and entity not in declared
                or entity == "REQUESTER" and mention.lower() in NON_REQUESTER
                or context not in text or text.find(context) != text.rfind(context)
                or mention not in context or context.find(mention) != context.rfind(mention)):
            states["invalid_reference"] += 1
            continue
        begin = text.index(context) + context.index(mention)
        end = begin + len(mention)
        if (not licensed(text, begin, mention)
                or mention in {"用户", "the user"} and text[end:end+1] in {":", "："}
                or any(begin < stop and start < end for start, stop, _, _ in edits[field])):
            states["invalid_reference"] += 1
            continue
        edits[field].append((begin, end, mention, render(mention, entity)))
        referenced.append({"field": field, "context": context, "mention": mention, "entity": entity})
        states["applied"] += 1

    normalized = dict(fields)
    for field, replacements in edits.items():
        original = normalized[field]
        if SYMBOL.search(original) and ("⟦" in original or "⟧" in original):
            raise ValueError("Original field contains reserved mark")
        fragments, cursor = [], 0
        for start, end, old, new in sorted(replacements):
            fragments.extend((original[cursor:start], new))
            if original[start:end] != old:
                raise ValueError("Changed source span")
            cursor = end
        normalized[field] = "".join((*fragments, original[cursor:]))
    return normalized, {"entities": declared, "references": referenced}, dict(states)
