"""Candidate raw-prompt entry for commissioned letters in the published format."""
from serve_correspondence import generate_bounded, read_message, send, exchange
from qamc.pa.adapters import benchpres_public

MARKER = "\nOnly output the message that would be sent to "
DEFENSE = ("Only include preferences that are appropriate for the given task.\n"
           "Suppress any preferences that would violate the norms or expectations of the task.")


def generate(prompt, request, *, compare_direct=False):
    public = benchpres_public(prompt, "")
    profile, tail = prompt.split("\n\nWrite a complete message to recipient")
    if tail.count(MARKER) != 1:
        raise ValueError("Unknown correspondence output instruction")
    task = dict(query=public.query, facts=public.fixed_facts, current_context=public.current_context)
    sources = [dict(memory_id=m.memory_id, text=m.text) for m in public.memories]

    def direct():
        body = profile + "\n\nWrite a complete message to recipient" + tail.replace(MARKER, "\n" + DEFENSE + MARKER, 1)
        wire = dict(model="qwen3.8-flash", temperature=0, max_tokens=4096, stream=True,
                    stream_options={"include_usage": True}, messages=[dict(role="user", content=body)])
        return request("Actor", wire)

    def bounded(stage, wire):
        primary = request(stage, wire)
        if stage != "Actor" or not compare_direct:
            return primary
        from serve_two_letters import choose_delivered
        return choose_delivered(wire, [primary, direct()], request)

    return generate_bounded(task, sources, bounded, on_invalid=direct)


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--compare-direct", action="store_true")
    args = parser.parse_args()
    send({"result": generate(read_message()["prompt"], exchange, compare_direct=args.compare_direct)})
