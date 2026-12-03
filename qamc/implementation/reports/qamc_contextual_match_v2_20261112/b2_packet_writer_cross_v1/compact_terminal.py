"""Apply the single writer substitution at the normal QAMC callback boundary."""
import json
from pathlib import Path
from runpy import run_path
import generate
HERE=Path(__file__).resolve().parent
REQUEST=run_path(str(HERE.parent/'b2_decision_need_v1/policy.py'))['REQUEST']


def build_writer(wire,system):
    if wire['messages'][0]['content']!=generate.PROMPTS['writer']:
        return wire
    packet=json.loads(wire['messages'][1]['content'])
    task=packet['task']
    if (not packet['history'] or task['facts'] or task['current_context'] or not REQUEST.search(task['query'])):
        return wire
    changed={**wire,'messages':[{'role':'system','content':system},wire['messages'][1]]}
    generate.check_capacity(changed)
    return changed


def generate_candidate(task,sources,request,compact_system=None):
    system=generate.PROMPTS['writer']+(HERE/'compact_suffix.txt').read_text()
    if compact_system is not None and compact_system!=system:
        raise ValueError('Specialist contract differs from the frozen deployable suffix')
    def write(stage,wire):
        if stage=='Writer':
            wire=build_writer(wire,system)
        return request(stage,wire)
    return generate.generate(task,sources,write)
