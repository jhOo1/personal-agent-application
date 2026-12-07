"""Frozen response codecs for the reusable-document path."""
import copy
import json
from qamc.pa.core import compile_view


def decode_route(raw, query):
    obj = json.loads(raw)
    if (not isinstance(obj, dict) or set(obj) != {"check_history", "query_quote", "missing_input"}
            or type(obj["check_history"]) is not bool):
        raise ValueError("Invalid route envelope")
    quote, missing = obj["query_quote"], obj["missing_input"]
    if not isinstance(quote, str) or not isinstance(missing, str):
        raise ValueError("Invalid evidence fields")
    if obj["check_history"]:
        if not quote.strip() or quote not in query or not missing.strip():
            raise ValueError("Missing or non-verbatim query anchor")
    elif quote or missing:
        raise ValueError("Unexpected evidence on empty route")
    return obj


def decode_grounding(raw, size):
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


def expand(task,value,arm):
    if arm not in {'V0','V1','V2'} or not isinstance(value,dict) or set(value)!={'preference_actions','unresolved_ids'}:
        raise ValueError('Sparse contract envelope')
    if not isinstance(value['preference_actions'],list):raise ValueError('Actions must be a list')
    sources={m.memory_id:m for m in task.memories};out=[]
    for action in value['preference_actions']:
        if not isinstance(action,dict):raise ValueError('Invalid action')
        decision=action.get('decision');mid=action.get('memory_id')
        allowed={'APPLY','DROP'} if arm=='V0' else {'APPLY','DROP','PARTIAL'}
        if decision not in allowed or mid not in sources:raise ValueError('Unknown action/source')
        fields={'memory_id','decision'}|({'influence'} if arm=='V2' else set())|({'keep_span_ids'} if decision=='PARTIAL' else set())
        if set(action)!=fields:raise ValueError('Nonpartial actions must not provide span IDs')
        kept=action['keep_span_ids'] if decision=='PARTIAL' else list(sources[mid].spans()) if decision=='APPLY' else []
        out.append({**copy.deepcopy(action),'keep_span_ids':kept})
    expanded={'preference_actions':out,'unresolved_ids':copy.deepcopy(value['unresolved_ids'])}
    compile_view(task,expanded,arm)
    return expanded
