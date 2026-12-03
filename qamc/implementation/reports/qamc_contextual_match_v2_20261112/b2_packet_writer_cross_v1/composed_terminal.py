"""Choose history before applying the compact writing instruction."""
from runpy import run_path
from compact_terminal import HERE, build_writer, generate

route=run_path(str(HERE.parent/'b2_decision_need_v1/policy.py'))['routed_generate']


def generate_composed(task,sources,request):
    system=generate.PROMPTS['writer']+(HERE/'compact_suffix.txt').read_text()
    def ask(stage,wire):
        return request(stage,build_writer(wire,system) if stage=='Writer' else wire)
    return route(task,sources,ask,variant='PREDICTED_C')
