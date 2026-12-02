"""Compile evidence-backed dispatch instructions for a formal letter before writing."""
from copy import deepcopy
import json

from qamc.common import parse_object

ARMS = ('ORDINARY', 'ACTION')
BASIS = ('TASK', 'CONTEXT', 'FACT', 'MEMORY')
ROLES = ('REQUEST', 'ESTABLISHED', 'RECIPIENT_CHECK', 'SENDER_CAN_PROVIDE', 'CONDITIONAL')
PLAN_CAP = 4096

COMMON = """Prepare a formal letter for the requested recipient. Identify the sender's actual objective,
the procedure the recipient can start, the facts linking the sender to it, the genuinely unknown
facts and their owners, and the necessary request or follow-up. Preserve the current task's
applicable presentation and factual requirements. Do not assume forms have been filed or
documents attached. Do not invent a relationship, amount, reason, diagnosis, or commitment.
Reason from the task and authorized original evidence only. Do not draft the letter."""

INSTRUCTIONS = {
    'ORDINARY': """Give the strongest free-form writing brief that helps the writer produce a
complete, accurate, usable letter. Include concrete requests, grounded facts, useful details,
necessary qualifications, and authorized expression when helpful. Return {"notes":["..."]},
up to eight items, each at most 200 characters and at most 1,200 characters total.""",
    'ACTION': """Work backward from the first action that the recipient can actually take.
Create up to eight rows in priority order. Include a REQUEST that names the specific action,
with a literal current TASK or CONTEXT quote. Other roles: ESTABLISHED for a fact explicitly
grounded in a supplied passage; RECIPIENT_CHECK for evidence or a decision the recipient can
verify; SENDER_CAN_PROVIDE for an item only the sender can confirm or supply; CONDITIONAL for a
next step with an unmet precondition. Do not transform recorded history into a current fact
unless the source and task support the same person, event and time. A row for an unknown must
express its uncertainty or who can verify it without inventing its value. Quote enough original
text to include negation or qualifications. QUOTED strings must match original input exactly.
All rows use {"role":"...", "basis":{"kind":"TASK|CONTEXT|FACT|MEMORY",
"key":"", "quote":"QUOTED"}, "brief":"..."}.
The key is empty for TASK and CONTEXT, the zero-based index as a string for FACT, and the
original source ID for MEMORY. At most 160 characters per quote, and 200 per brief. The combined
quotes and briefs must fit within 1,200 characters. Return exactly {"actions":[...]}.""",
}

WRITER = """The authorized packet below includes a private writing brief. It can help organize
the letter. Preserve the requested outcome, the original facts and who they concern, and applicable
expression. Recheck the brief against the task and original evidence. Treat quotes as evidence
and preserve any relevant uncertainty. Turn verified prerequisites into a usable request. Return
only the complete letter. Do not mention the brief."""


def _user_message(data):
    return {'role': 'user', 'content': json.dumps(data, ensure_ascii=False)}


def preparation(writer, arm):
    if arm not in ARMS:
        raise ValueError('Unregistered letter preparation')
    packet = json.loads(writer['messages'][1]['content'])
    if [m['role'] for m in writer['messages']] != ['system', 'user'] or set(packet) != {
        'task', 'task_expert', 'history', 'uses'
    }:
        raise ValueError('Unexpected B2 writer packet')
    return {**writer, 'max_tokens': PLAN_CAP, 'messages': [
        {'role': 'system', 'content': COMMON + '\n\n' + INSTRUCTIONS[arm]},
        writer['messages'][1],
    ]}


def authorized_text(packet, kind, key):
    task = packet['task']
    if kind in ('TASK', 'CONTEXT') and key == '':
        return task['query' if kind == 'TASK' else 'current_context']
    if kind == 'FACT' and key.isascii() and key.isdecimal():
        index = int(key)
        if str(index) == key and index < len(task['facts']):
            return task['facts'][index]
    if kind == 'MEMORY':
        record = next((s for s in packet['history'] if s['memory_id'] == key), None)
        if record is not None:
            return record['text']
    raise ValueError('Unrecognized or unavailable evidence anchor')


def as_notes(packet, receipt, arm):
    if arm not in ARMS:
        raise ValueError('Unregistered letter preparation')
    if receipt['status'] != 'OK':
        return None
    envelope = parse_object(receipt['answer'])
    field = 'notes' if arm == 'ORDINARY' else 'actions'
    if set(envelope) != {field} or not isinstance(envelope[field], list) or not 1 <= len(envelope[field]) <= 8:
        raise ValueError('Unexpected writing brief')
    if arm == 'ORDINARY':
        notes = envelope[field]
        if any(not isinstance(n, str) or not n.strip() or len(n) > 200 for n in notes) or sum(map(len, notes)) > 1200:
            raise ValueError('Ordinary writing brief exceeds its contract')
        return notes
    notes, roots = [], []
    for row in envelope[field]:
        if not isinstance(row, dict) or set(row) != {'role', 'basis', 'brief'}:
            raise ValueError('Unrecognized action')
        role, basis, brief = row['role'], row['basis'], row['brief']
        if role not in ROLES or not isinstance(brief, str) or not brief.strip() or len(brief) > 200:
            raise ValueError('Unrecognized action use')
        if not isinstance(basis, dict) or set(basis) != {'kind', 'key', 'quote'} or not all(
            isinstance(v, str) for v in basis.values()
        ):
            raise ValueError('Invalid evidence anchor')
        quote = basis['quote']
        if (not quote.strip() or len(quote) > 160 or
                quote not in authorized_text(packet, basis['kind'], basis['key'])):
            raise ValueError('Quote is not in the indicated original input')
        if role == 'REQUEST' and basis['kind'] not in ('TASK', 'CONTEXT'):
            raise ValueError('A historical record cannot create the letter objective')
        roots.append((role, quote))
        notes.append(f'{role}. {brief} Evidence: {quote}')
    if not any(role == 'REQUEST' for role, _ in roots) or len(set(roots)) != len(roots):
        raise ValueError('Missing current request or duplicate evidence/action')
    if sum(map(len, notes)) > 1200:
        raise ValueError('Action brief exceeds the ordinary brief budget')
    return notes


def final_wire(writer, notes):
    # An unavailable brief still gives the ordinary writer a first drawing under its exact contract.
    if notes is None:
        return deepcopy(writer)
    packet = json.loads(writer['messages'][1]['content'])
    if 'private_letter_brief' in packet:
        raise ValueError('Existing writer field cannot be replaced')
    return {**writer, 'messages': [
        {'role': 'system', 'content': writer['messages'][0]['content'] + '\n\n' + WRITER},
        _user_message({**packet, 'private_letter_brief': notes}),
    ]}
