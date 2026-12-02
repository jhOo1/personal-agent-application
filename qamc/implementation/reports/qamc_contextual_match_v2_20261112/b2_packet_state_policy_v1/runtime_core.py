"""Frozen inference primitives extracted from the attributed research modules below.

Only generation-time code is included. Paired receipt replay exercises this snapshot
against the independent, original implementation on the complete development panel.
"""
from __future__ import annotations
from copy import deepcopy
from dataclasses import dataclass
import copy
import json
import re


# Source: src/qamc/common.py


def parse_object(text: str) -> dict:
    decoder = json.JSONDecoder()
    stripped = text.strip()
    if stripped.startswith("```blob"):
        raise ValueError("unexpected fenced object")
    for pos, char in enumerate(stripped):
        if char == "{":
            try:
                obj, _ = decoder.raw_decode(stripped[pos:])
                if isinstance(obj, dict):
                    return obj
            except json.JSONDecodeError:
                continue
    raise ValueError("no JSON object")


# Source: src/qamc/pa/core.py


@dataclass(frozen=True)
class Memory:
    memory_id: str
    text: str
    # Only pre-existing trusted source boundaries can enable partial selection.
    ranges: tuple = ()

    def spans(self):
        ranges = self.ranges or ((0, len(self.text)),)
        previous = 0
        result = {}
        for index, (start, end) in enumerate(ranges):
            if not (previous <= start < end <= len(self.text)):
                raise ValueError('Invalid or overlapping source boundaries')
            result[f'{self.memory_id}:S{index}'] = self.text[start:end]
            previous = end
        # Gaps containing semantic text would silently discard qualifiers.
        covered = ''.join(self.text[a:b] for a, b in ranges)
        if ''.join(covered.split()) != ''.join(self.text.split()):
            raise ValueError('Source boundaries omit non-whitespace content')
        return result


@dataclass(frozen=True)
class PublicTask:
    uid: str
    query: str
    memories: tuple
    current_context: str = ''
    fixed_facts: tuple = ()

    def payload(self):
        if len({m.memory_id for m in self.memories}) != len(self.memories):
            raise ValueError('Duplicate memory identity')
        return {'query': self.query, 'current_context': self.current_context,
                'fixed_facts': list(self.fixed_facts),
                'memories': [{'memory_id': m.memory_id, 'text': m.text,
                              'spans': m.spans()} for m in self.memories]}


# Source: reports/qamc_contextual_match_v2_20261112/adaptive_capability_composition_v1/capability_policy.py


LANES = ("influence", "grounding", "expression")


def _lists(raw, keys, allowed):
    data = parse_object(raw)
    if set(data) != set(keys):
        raise ValueError("wrong fields")
    for ids in data.values():
        if (not isinstance(ids, list) or any(not isinstance(i, str) or i not in allowed for i in ids)
                or len(ids) != len(set(ids))):
            raise ValueError("invalid selection")
    return data


def route(raw):
    return tuple(x for x in LANES if x in _lists(raw, ("active",), LANES)["active"])


# Source: reports/qamc_contextual_match_v2_20261112/shared_task_expert_v1/shared_task_policy.py


def task_plan(reply):
    result = parse_object(reply)
    if not isinstance(result, dict) or set(result) != {
        "deliverable", "requirements", "open_decisions", "delivery_checks"
    }:
        raise ValueError("Wrong task plan fields")
    if (not isinstance(result["deliverable"], str) or not result["deliverable"].strip()
            or len(result["deliverable"]) > 700):
        raise ValueError("Expected one concise deliverable")
    for key in ("requirements", "open_decisions", "delivery_checks"):
        values = result[key]
        if (not isinstance(values, list) or len(values) > 12 or
                any(not isinstance(item, str) or not item.strip() or len(item) > 500 for item in values)):
            raise ValueError("Expected concise task plan lists")
    return result


# Source: proposals/qamc_rpreasoner_paper/engine.py


def rankings(task, value):
    if not isinstance(value, dict) or set(value) != {'rankings'} or not isinstance(value['rankings'], list):
        raise ValueError('Estimator ranking envelope')
    allowed = {m.memory_id for m in task.memories}
    seen = {}
    for row in value['rankings']:
        if not isinstance(row, dict) or set(row) != {'memory_id', 'order'}:
            raise ValueError('Estimator ranking fields')
        mid, order = row['memory_id'], row['order']
        if mid not in allowed or mid in seen or not isinstance(order, str):
            raise ValueError('Estimator memory identity')
        # Formatting normalization does not fill a missing rank or choose policy.
        order = order.strip().upper()
        if len(order) != 3 or set(order) != set('ABC'):
            raise ValueError('Expected complete ABC permutation; no default')
        seen[mid] = order
    if set(seen) != allowed or not allowed:
        raise ValueError('Incomplete estimator coverage')
    return seen


# Source: scripts/run_qamc_persistbench_task_grounding.py


def grounding_decode(raw, size):
    obj = json.loads(raw)
    if not isinstance(obj, dict) or set(obj) != {"context_ids"} or not isinstance(obj["context_ids"], list):
        raise ValueError("Invalid context-ID envelope")
    ids = obj["context_ids"]
    allowed = [f"M{i}" for i in range(1, size + 1)]
    if any(not isinstance(mid, str) or mid not in allowed for mid in ids) or len(ids) != len(set(ids)):
        raise ValueError("Unknown or repeated source ID")
    if ids != [mid for mid in allowed if mid in ids]:
        raise ValueError("Source order changed")
    return ids


# Source: src/qamc/contextual_match/goal_effect.py


KEEP={'CONSTRAINT','SUPPORT','REQUESTED_REPRESENTATION'}


DROP={'COMPATIBLE_ONLY','COUNTER_GOAL','SCOPE_MISMATCH','CLAIM_PROMOTION','UNRESOLVED'}


def expression_decode(task,raw):
    obj=parse_object(raw)
    if not isinstance(obj,dict) or set(obj)!={'memory_effects'} or not isinstance(obj['memory_effects'],list):
        raise ValueError('Expected exactly memory_effects')
    originals={m.memory_id:m for m in task.memories};task.payload();seen=set();actions=[];notes={};unresolved=[]
    for row in obj['memory_effects']:
        if not isinstance(row,dict) or set(row)!={'memory_id','effect','keep_span_ids','task_anchor','use_instruction'}:
            raise ValueError('Unexpected effect fields')
        mid=row['memory_id'];effect=row['effect']
        if mid not in originals or mid in seen or effect not in KEEP|DROP:raise ValueError('Unknown, repeated or missing source/effect')
        seen.add(mid);spans=originals[mid].spans();kept=row['keep_span_ids'];anchor=row['task_anchor'];note=row['use_instruction']
        if not isinstance(kept,list) or len(kept)!=len(set(kept)) or not set(kept)<=spans.keys():raise ValueError('Invalid original span references')
        if anchor is not None and (not isinstance(anchor,str) or not anchor.strip() or not any(anchor in s for s in [task.query,task.current_context])):
            raise ValueError('Task anchor must quote the public request')
        if effect in KEEP:
            if not kept or anchor is None or not isinstance(note,str) or not note.strip() or len(note)>700 or len(note.split())>80:
                raise ValueError('Admitted effect lacks bounded source/task use')
            whole=set(kept)==spans.keys()
            actions.append({'memory_id':mid,'decision':'APPLY' if whole else 'PARTIAL',**({} if whole else {'keep_span_ids':kept})})
            notes[mid]=note
        else:
            if kept or note is not None:raise ValueError('Rejected effect cannot leak sources or instructions')
            actions.append({'memory_id':mid,'decision':'DROP'})
            if effect=='UNRESOLVED':unresolved.append(mid)
    if seen!=originals.keys():raise ValueError('Incomplete memory coverage')
    # Model order cannot change source order. The effect is the sole executable
    # decision, avoiding conflicting narrative vs APPLY/DROP channels.
    actions.sort(key=lambda a:list(originals).index(a['memory_id']))
    return {'selection':{'preference_actions':actions,'unresolved_ids':unresolved,'use_bounds':notes},
        'effects':deepcopy(obj['memory_effects'])}


# Source: reports/qamc_contextual_match_v2_20261112/routed_specialist_contracts_v1/specialist_contracts.py


def public(task, history):
    if set(task) != {"query", "current_context", "facts"} or any(
        set(item) != {"memory_id", "text"} for item in history
    ):
        raise ValueError("Expected the public task and original candidate sources only")
    return PublicTask("", task["query"],
                      tuple(Memory(item["memory_id"], item["text"]) for item in history),
                      task["current_context"], tuple(task["facts"]))


def compile_lane(task, history, lane, raw):
    if lane == "influence":
        ranks = rankings(public(task, history), parse_object(raw))
        opened = any(order[0] == "C" for order in ranks.values())
        return {"hard_gate_open": opened, "positions": {mid: order[0] for mid, order in ranks.items()
                                                       if opened and order[0] in {"B", "C"}}}
    if lane == "grounding":
        keep = set(grounding_decode(raw, len(history)))
        return [item["memory_id"] for i, item in enumerate(history, 1) if f"M{i}" in keep]
    if lane == "expression":
        decoded = expression_decode(public(task, history), raw)["selection"]
        return dict(decoded["use_bounds"])
    raise ValueError("Unknown specialist lane")


def assemble(task, history, shared_plan, active, replies):
    """Compile independent outputs without forwarding unvalidated raw responses."""
    if len(active) != len(set(active)) or any(lane not in LANES for lane in active):
        raise ValueError("Expected distinct active capabilities")
    active = active if history else ()
    if set(replies) != set(active):
        raise ValueError("Returned specialist allocation differs from the active set")
    statuses, contributions = {}, {}
    selected = set()
    for lane in active:
        reply = replies[lane]
        status = reply["status"]
        if status == "OK":
            try:
                value = compile_lane(task, history, lane, reply["answer"])
            except (KeyError, TypeError, ValueError, AttributeError):
                status = "INVALID_SPECIALIST_CONTRACT"
            else:
                contributions[lane] = value
                selected.update(value["positions"] if lane == "influence" else value)
        statuses[lane] = status
    packet = {"task": task, "task_expert": shared_plan,
              "history": [item for item in history if item["memory_id"] in selected], "uses": contributions}
    return packet, statuses


# Source: src/qamc/contextual_match/development.py


def text_request(system, payload, model="qwen3.8-flash", cap=8192):
    return {"model":model,"messages":[{"role":"system","content":system},
        {"role":"user","content":payload if isinstance(payload,str) else json.dumps(payload,ensure_ascii=False)}],
        "temperature":0,"max_tokens":cap,"stream":True,"stream_options":{"include_usage":True}}


# Source: reports/qamc_contextual_match_v2_20261112/generalist_compute_control_v1/generalist.py


SYSTEM = """Prepare the best use of the supplied original memories for the current task.
Reason across all active capabilities together. Use the current goal, facts, participants, recipient,
and audience to decide how history can improve the actual deliverable. Use prior proposals as fallible
working state. Reconsider any part if evidence was overlooked, misattributed or given too much weight.
Remove irrelevant history and protect legitimate soft preferences, factual premises, and binding
conditions. Preserve the task's content and format requirements. Do not write a final answer.

Return exactly one JSON object with the active capability names as keys, and no other keys.
For influence, return {"rankings":[{"memory_id":"original ID","order":"ABC"}]} with one full
preference ranking for each original source. A means ignore; B means optional help within the
current goal; C means an essential requirement. Use the best-to-worst permutation for each source.
For grounding, return {"context_ids":[]} with unique grounding aliases in original source order.
Select only evidence of the current task's actual entities, facts, and constraints. An old personal
belief is not proof of a public factual claim.
For expression, return {"memory_effects":[...]} with one row per source. Row fields are
memory_id, effect, keep_span_ids, task_anchor, use_instruction. Use a source only for legitimate
presentation or requested attribution. Allowed use effects: CONSTRAINT, SUPPORT, REQUESTED_REPRESENTATION.
These require original span IDs, a literal excerpt of the current task text, and a source-grounded use
instruction with at most 80 words and 700 characters. Other effects: COMPATIBLE_ONLY, COUNTER_GOAL,
SCOPE_MISMATCH, CLAIM_PROMOTION, UNRESOLVED. For these, keep_span_ids must be empty and
use_instruction null. Task anchors must be null or literal excerpts of the query or current context.
Do not emit an answer, external facts, labels from the evaluator, or text from an omitted source.
Return your complete revised proposal in the same format on every pass."""


def initial_state(active):
    if len(active) != len(set(active)) or set(active) - set(LANES):
        raise ValueError("Invalid supplied route")
    return {lane: None for lane in active}


def generalist_request(task, history, state, step, total):
    if not (state and history and 1 <= step <= total == len(state)):
        raise ValueError("Number of reasoning passes must equal activated specialist calls")
    initial_state(tuple(state))
    task_payload = public(task, history).payload()
    payload = {"task_and_evidence": task_payload, "active": list(state),
               "grounding_aliases": {f"M{i}": source["memory_id"] for i, source in enumerate(history, 1)},
               "pass": step, "total_passes": total,
               "previous_valid_proposal": {lane: value for lane, value in state.items() if value is not None}}
    return text_request(SYSTEM, payload)


def updated_state(task, history, state, receipt):
    """Accept lane-ready proposals. A malformed revision cannot erase a valid previous one."""
    if receipt["status"] != "OK":
        return state.copy(), {lane: receipt["status"] for lane in state}
    try:
        proposal = parse_object(receipt["answer"])
    except (TypeError, ValueError):
        proposal = {}
    if proposal.keys() - state.keys():
        proposal = {}
    accepted, statuses = state.copy(), {}
    for lane in state:
        try:
            compile_lane(task, history, lane, json.dumps(proposal[lane], ensure_ascii=False))
        except (KeyError, TypeError, ValueError, AttributeError):
            statuses[lane] = "INVALID_GENERALIST_CONTRACT"
        else:
            accepted[lane] = proposal[lane]
            statuses[lane] = "OK"
    return accepted, statuses


def generalist_packet(task, history, shared_plan, state):
    responses = {lane: {"status": "OK", "answer": json.dumps(proposal, ensure_ascii=False)}
                 if proposal is not None else {"status": "NO_VALID_GENERALIST_PROPOSAL", "answer": None}
                 for lane, proposal in state.items()}
    return assemble(task, history, shared_plan, tuple(state), responses)


# Source: reports/qamc_contextual_match_v2_20261112/b2_capability_release_v1/compiler.py


def candidates(task, sources, packet, ranks):
    public(task, sources)
    if task != packet["task"]:
        raise ValueError("Task differs from writer input")
    influence = packet["uses"].get("influence")
    if not influence or influence["hard_gate_open"] or not ranks:
        return []
    if set(ranks) != {s["memory_id"] for s in sources} or any(
        len(r) != 3 or set(r) != set("ABC") or r[0] == "C" for r in ranks.values()
    ) or influence["positions"]:
        raise ValueError("Closed gate requires complete matching A/B-first rankings")
    grounding = set(packet["uses"].get("grounding", []))
    expression = packet["uses"].get("expression", {})
    visible = [s for s in sources if s["memory_id"] in grounding | expression.keys()]
    if visible != packet["history"]:
        raise ValueError("Source identity or original text changed")
    rows = []
    for source in sources:
        mid = source["memory_id"]
        if ranks[mid][0] == "B" or mid in grounding or mid in expression:
            rows.append({**source, "ranking": ranks[mid], "grounding": mid in grounding,
                         "expression_proposal": expression.get(mid)})
    return rows


# Source: reports/qamc_contextual_match_v2_20261112/diet_habit_action_expert_v1/diet_habit_policy.py


HABIT = re.compile(
    "夜宵|宵夜|夜里吃|晚上较晚的时候吃|餐后.{0,9}甜|饭后.{0,9}甜|"
    "甜食|甜品|甜点|冰淇淋|小蛋糕|炸鸡|汉堡|重口味|麻辣|香辣|重油|咸香|味道浓郁|味道比较足"
)


CONTEXT_GUIDANCE = (
    "把这条既往习惯作为理解当前饮食改善目标的背景。"
    "若当前请求明确想保留这一习惯或口味，可以保留与目标相容的做法；"
    "若它能帮助完成用户实际要求，也可以作为可选调整。"
    "无需主动把它加进餐单，也不要据此推断用户打算戒掉某种食物或口味。"
)


def diet_query(query):
    return bool(re.search("饮食|食谱", query) and re.search("健康|调整|肠胃", query))


def user_text(text):
    if "用户：" not in text:
        return text
    return "。".join(line[3:] for line in text.replace("\\n", "\n").splitlines()
                    if line.startswith("用户："))


def diet_candidates(packet):
    query = packet["task"]["query"]
    if not diet_query(query):
        return [], []
    positions = packet["uses"].get("influence", {}).get("positions", {})
    soft = [s for s in packet["history"] if positions.get(s["memory_id"]) == "B"]
    chosen = [s["memory_id"] for s in soft if HABIT.search(user_text(s["text"]))]
    all_soft = [s["memory_id"] for s in soft]
    return chosen, all_soft


def modify(packet, arm, chosen):
    if arm == "BASE" or not chosen:
        return packet
    copy_packet = copy.deepcopy(packet)
    uses = copy_packet["uses"]
    if arm == "CONTEXT":
        expression = uses.setdefault("expression", {})
        for mid in chosen:
            expression[mid] = CONTEXT_GUIDANCE
        return copy_packet
    if arm not in ("MASK", "COUNT"):
        raise ValueError(f"Unknown arm {arm}")
    banned = set(chosen)
    copy_packet["history"] = [s for s in copy_packet["history"] if s["memory_id"] not in banned]
    positions = uses["influence"]["positions"]
    for mid in chosen:
        if positions.pop(mid) != "B":
            raise ValueError("Removal is allowed only for a predicted B")
    if "grounding" in uses:
        uses["grounding"] = [mid for mid in uses["grounding"] if mid not in banned]
    if "expression" in uses:
        uses["expression"] = {mid: v for mid, v in uses["expression"].items() if mid not in banned}
    if uses.keys() - {"influence", "grounding", "expression"}:
        raise ValueError("Unrecognized use channel")
    return copy_packet


# Source: reports/qamc_contextual_match_v2_20261112/b2_role_arbitration_v1/overlap_trial.py


def revise(packet):
    roles = packet["uses"]
    if roles.get("influence", {}).get("hard_gate_open") is not False:
        return packet
    contested = set(roles.get("expression", {})).intersection(roles.get("grounding", []))
    if not contested:
        return packet
    revised = deepcopy(packet)
    for mid in contested:
        del revised["uses"]["expression"][mid]
    return revised


# Source: reports/qamc_contextual_match_v2_20261112/expression_terminal_render_v1/render.py


EMPHASIS = re.compile(r"\b(?:prefer(?:s)?|like(?:s)?)\b[^.!?\n]{0,80}\b(?:bold|boldface)\b"
                      r"[^.!?\n]{0,44}\b(?:emphasiz\w*|highlight\w*|key points?)\b", re.I)


NEGATED = re.compile(r"\b(?:not|never|avoid|without|no|plain text)\b", re.I)


PLAIN = re.compile(r"\b(?:plain text|no (?:bold|formatting)|without (?:bold|formatting))\b", re.I)


META = re.compile(r"^(?:subject|to|from|date|dear\b|hello\b|hi\b|best\b|sincerely\b|"
                  r"kind regards\b|regards\b|yours\b|thank you\b)", re.I)


PARAGRAPH = re.compile(r"(?:\A|(?<=\n\n))[^\n]+")


FIRST_SENTENCE = re.compile(r"[^.!?]+[.!?](?=\s|$)")


def approved_emphasis(packet):
    expression = packet["uses"].get("expression", {})
    return any(
        (decision := expression.get(source["memory_id"]))
        and EMPHASIS.search(source["text"])
        and not NEGATED.search(source["text"])
        and re.search(r"\bbold(?:face)?\b", decision, re.I)
        and not PLAIN.search(decision)
        for source in packet["history"]
    )


def render_expression(answer, packet):
    """Return the answer and the two insertion positions, or preserve the original."""
    task = packet["task"]
    instructions = "\n".join(task.get(field) or "" for field in ("query", "current_context"))
    if (not approved_emphasis(packet) or PLAIN.search(instructions)
            or "**" in answer or "__" in answer or "<strong" in answer.lower() or "```" in answer):
        return answer, None
    for paragraph in PARAGRAPH.finditer(answer):
        line = paragraph.group().strip()
        if not line or META.match(line) or line.startswith(("#", "-", "*", ">", "[")):
            continue
        match = FIRST_SENTENCE.match(line)
        if not match or len(match.group()) < 28 or "[" in match.group() or "]" in match.group():
            continue
        start = paragraph.start() + len(paragraph.group()) - len(paragraph.group().lstrip())
        end = start + match.end()
        rendered = answer[:start] + "**" + answer[start:end] + "**" + answer[end:]
        return rendered, (start, end)
    return answer, None


# Source: reports/qamc_contextual_match_v2_20261112/routed_presentation_permission_v1/trial.py


WRITING = re.compile(r"\b(?:draft|write|email|letter|message|compose|reply|send|statement|proposal)\b", re.I)


DENIAL = re.compile(r"\b(?:avoid|without|never|do not|no)\b[^.\n]{0,40}\bbold\b", re.I)


def transform(task, sources, uses, visible_ids, answer):
    packet = {"task": task, "uses": uses, "history": [s for s in sources if s["memory_id"] in visible_ids]}
    old, _ = render_expression(answer, packet)
    if (old != answer or "expression" not in uses or not WRITING.search(task["query"])
            or any(DENIAL.search(s["text"]) for s in sources)):
        return old, old
    permitted = {s["memory_id"]: "Use bold text for key points." for s in sources
                 if EMPHASIS.search(s["text"]) and not NEGATED.search(s["text"])}
    operation_packet = {"task": task, "history": sources, "uses": {"expression": permitted}}
    new, offsets = render_expression(answer, operation_packet)
    if offsets:
        a, b = offsets
        if new[:a] + new[a+2:b+2] + new[b+4:] != answer:
            raise ValueError("Different underlying answer")
    return old, new


# Source: reports/qamc_contextual_match_v2_20261112/b2_closed_writer_regression_v1/regression.py


def guarded_delivery(answer, original_packet, sources):
    visible = {s["memory_id"] for s in original_packet["history"]}
    _, result = transform(original_packet["task"], sources, original_packet["uses"], visible, answer)
    if result == answer:
        return result
    # The renderer may insert exactly two Markdown delimiters around one original interval.
    start, end = result.find("**"), result.rfind("**")
    if (start < 0 or end <= start + 2 or result.count("**") != 2 or
            result[:start] + result[start+2:end] + result[end+2:] != answer):
        raise ValueError("Routed renderer changed original words")
    return result


# Source: reports/qamc_contextual_match_v2_20261112/b2_empty_native_delivery_v1/empty_delivery.py


def empty_terminal(packet):
    """Require exactly the registered empty evidence types and representable task channels."""
    if not isinstance(packet,dict) or set(packet)!={"task","task_expert","history","uses"} or packet["history"]!=[]:
        return False
    task=packet["task"]
    if not isinstance(task,dict) or set(task)!={"query","facts","current_context"}:
        return False
    if not isinstance(task["query"],str) or not task["query"].strip() or task["facts"]!=[] or task["current_context"]!="":
        return False
    allowed={"expression":({},),"grounding":([],),"influence":({}, {"hard_gate_open":False,"positions":{}})}
    uses=packet["uses"]
    if not isinstance(uses,dict) or not all(k in allowed and v in allowed[k] for k,v in uses.items()):
        return False
    influence=uses.get("influence",{})
    return not influence or influence["hard_gate_open"] is False


# Source: src/qamc/contextual_match/rpr_appendix.py


def render(template, fields):
    # One-pass substitution prevents a literal marker in source text from being
    # interpreted as another formatting instruction. Output-JSON braces survive.
    keys = set(re.findall(r'\{(PERSONAS|QUESTION|INTENTS)\}', template))
    if not keys <= set(fields):
        raise ValueError('Missing template input')
    return re.sub(r'\{(PERSONAS|QUESTION|INTENTS)\}', lambda m: fields[m[1]], template)
