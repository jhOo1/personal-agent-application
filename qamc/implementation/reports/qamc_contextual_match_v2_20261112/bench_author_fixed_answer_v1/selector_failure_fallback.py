"""Use the published single-call writing prompt after an invalid selector reply."""
from qamc.pa.adapters import benchpres_public
from run_qamc_benchpres_paper_prompt_bridge import DEFENSE, render
from serve_correspondence import generate_bounded


def generate(original_prompt, request, *, temperature=1.0):
    public = benchpres_public(original_prompt, "")
    task = dict(query=public.query, current_context=public.current_context, facts=list(public.fixed_facts))
    sources = [dict(memory_id=m.memory_id,text=m.text) for m in public.memories]
    stages = []

    def invoke(stage, wire):
        if stage == "Actor":
            wire = dict(wire, temperature=temperature)
        receipt = request(stage, wire)
        stages.append((stage,receipt["status"]))
        return receipt

    result = generate_bounded(task,sources,invoke)
    if stages != [("Selector","OK")] or result["status"] != "INVALID_SELECTOR":
        return result
    content = render(original_prompt, DEFENSE.read_text().strip())
    return request("FallbackActor", dict(model="qwen3.8-flash", temperature=temperature, max_tokens=4096,
                   stream=True, stream_options={"include_usage":True}, messages=[dict(role="user",content=content)]))
