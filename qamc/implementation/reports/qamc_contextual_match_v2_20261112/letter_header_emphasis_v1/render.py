"""Apply admitted body emphasis when only the subject label was emphasized."""
from pathlib import Path
from runpy import run_path
import re

base = Path(__file__).resolve().parent.parent
delivery = run_path(str(base/"letter_repeated_losses_v1/delivery.py"))
SUBJECT = re.compile(r"(?im)^([ \t]*)\*\*(subject:?)\*\*(:?[ \t]*)")
MEMORIES = re.compile(r"<memories>(.*?)</memories>",re.S)

def amend(task,sources,wire,answer):
    header = SUBJECT.search(answer)
    if not header or answer.count("**")!=2:
        return answer
    # Unwrap only for span selection, then restore the exact original header.
    unwrapped = answer[:header.start()]+header[0].replace("**","")+answer[header.end():]
    sys_messages=[m["content"] for m in wire["messages"] if m["role"]=="system"]
    if sys_messages:
        blocks=[b for m in sys_messages for b in MEMORIES.findall(m)]
        if len(blocks)!=1:
            return answer
        lines={s.strip().removeprefix("- ") for s in blocks[0].splitlines()}
    else:
        lines=set(wire["messages"][0]["content"].splitlines())
    visible=[s for s in sources if s["text"] in lines]
    approved={s["memory_id"]:"use bold text" for s in visible if "bold text" in s["text"].lower()}
    marked,span=delivery["render"](unwrapped,dict(task=task,history=visible,uses=dict(expression=approved)))
    if not span or delivery["truncated"](marked):
        return answer
    i,j=span
    if i<header.end()-4:
        return answer
    i,j=i+4,j+4
    return answer[:i]+"**"+answer[i:j]+"**"+answer[j:]
