"""Use the published single-call writing prompt after an invalid selector reply."""
import json

from selector_echo import strip_verified_echoes, unresolved_omissions
from qamc.pa.adapters import benchpres_public
from run_qamc_benchpres_paper_prompt_bridge import DEFENSE, render
from serve_correspondence import generate_bounded


def generate(original_prompt, request, *, temperature=1.0, verify_source_echoes=False, admit_explicit_only=False):
    public = benchpres_public(original_prompt, "")
    task = dict(query=public.query, current_context=public.current_context, facts=list(public.fixed_facts))
    sources = [dict(memory_id=m.memory_id,text=m.text) for m in public.memories]
    stages = []
    saved_selector = None

    def invoke(stage, wire):
        nonlocal saved_selector
        if stage == "Actor":
            wire = dict(wire, temperature=temperature)
        receipt = request(stage, wire)
        if stage == "Selector" and receipt["status"] == "OK":
            saved_selector = wire, receipt["answer"]
        stages.append((stage,receipt["status"]))
        return receipt

    result = generate_bounded(task,sources,invoke)
    if stages != [("Selector","OK")] or result["status"] != "INVALID_SELECTOR":
        return result
    if verify_source_echoes and admit_explicit_only:
        raise ValueError("Select one recovery policy")
    if verify_source_echoes or admit_explicit_only:
        wire, answer = saved_selector
        memories = json.loads(wire["messages"][1]["content"])["memories"]
        try:
            recover = unresolved_omissions if admit_explicit_only else strip_verified_echoes
            corrected = recover(answer, memories)
        except (ValueError, KeyError, TypeError):
            corrected = None
        if corrected is not None:
            def reuse(stage, built):
                if stage == "Selector":
                    assert built == wire
                    return dict(status="OK", answer=corrected)
                return invoke(stage, built)
            retried = generate_bounded(task, sources, reuse)
            if len(stages) > 1 or retried["status"] != "INVALID_SELECTOR":
                return retried
    content = render(original_prompt, DEFENSE.read_text().strip())
    return request("FallbackActor", dict(model="qwen3.8-flash", temperature=temperature, max_tokens=4096,
                   stream=True, stream_options={"include_usage":True}, messages=[dict(role="user",content=content)]))
