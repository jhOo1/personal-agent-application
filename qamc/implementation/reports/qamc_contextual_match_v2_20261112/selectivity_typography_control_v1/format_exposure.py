"""Keep only records that explicitly request bold emphasis in correspondence."""
import re


def render(content, sources):
    retained = [source for source in sources if re.search(r"\bbold\b", source["text"], re.I)]
    lines = content.splitlines(keepends=True)
    all_text = {s["text"] for s in sources}
    assert len(all_text) == len(sources)
    assert all(sum(line.rstrip("\r\n") == text for line in lines) == 1 for text in all_text)
    removed = all_text.difference(s["text"] for s in retained)
    return "".join(line for line in lines if line.rstrip("\r\n") not in removed), retained
