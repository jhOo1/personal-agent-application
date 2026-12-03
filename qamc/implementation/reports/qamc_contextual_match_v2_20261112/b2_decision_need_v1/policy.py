"""Select the final writer from a compiled QAMC packet, before calling that writer."""
import json
import re
from collections.abc import Mapping

REQUEST = re.compile(r'推荐|建议|安排|规划|计划|选|找|适合|搭配|设计|准备|怎么|如何')
COMMITMENT = re.compile(r'拒绝|排除|严禁|禁止|不能|不可|不允许|不接受|不考虑|绝不|从不|坚决|必须|一定要|只能|只接受|仅限|务必|过敏|忌口|禁忌')
HAN = re.compile(r'[\u3400-\u9fff]+')
VARIANTS = ('PREDICTED_C','SOURCE_COMMITMENT','DECISION_OVERLAP')


def phrases(text):
    """Contiguous three-character phrases on one side of an explicit plan decision."""
    return {part[i:i+3] for part in HAN.findall(text) for i in range(len(part)-2)}


def use_query_writer(packet, variant):
    if variant not in VARIANTS:
        raise ValueError('Unknown final-writer rule')
    if not isinstance(packet, Mapping) or set(packet) != {'task','history','task_expert','uses'}:
        return False
    task=packet['task']
    if task.get('facts') != [] or task.get('current_context') != '' or not REQUEST.search(task['query']):
        return False
    use=packet['uses'].get('influence', {})
    labels=use.get('positions', {})
    candidates=[s['text'] for s in packet['history'] if labels.get(s['memory_id']) == 'C']
    if variant == 'PREDICTED_C':
        return not candidates
    restricted=[s for s in candidates if COMMITMENT.search(s)]
    if variant == 'SOURCE_COMMITMENT':
        return not restricted
    plan=packet['task_expert'] or {}
    fields=[task['query'], *plan.get('open_decisions',[]), *plan.get('requirements',[])]
    anchors=set().union(*(phrases(text) for text in fields))
    return not any(anchors & phrases(source) for source in restricted)


def routed_generate(task, sources, request, variant='SOURCE_COMMITMENT', decide=use_query_writer):
    """Use the frozen generator and replace only a qualifying terminal request."""
    import generate as original
    rewritten = False
    raw_delivery = None

    def route(stage,wire):
        nonlocal rewritten,raw_delivery
        if stage == 'Writer' and wire['messages'][0]['content'] == original.PROMPTS['writer']:
            packet=json.loads(wire['messages'][1]['content'])
            if decide(packet,variant):
                content=original.core.render(original.PROMPTS['empty_writer'],
                        {'QUESTION':task['query'],'PERSONAS':'[]','INTENTS':'None'})
                wire=original.core.text_request('You are a helpful assistant',content,cap=4096)
                original.check_capacity(wire)
                rewritten=True
        reply=request(stage,wire)
        if stage == 'Writer' and rewritten:
            raw_delivery=reply['answer'] if reply['status']=='OK' else None
        return reply

    result=original.generate(task,sources,route)
    if rewritten:
        result.update(action='QUERY_ONLY',answer=raw_delivery)
    return result
