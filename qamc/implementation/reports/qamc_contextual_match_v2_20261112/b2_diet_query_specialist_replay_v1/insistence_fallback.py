"""Candidate surface trigger for optional exceptions in Chinese recommendation prose."""
import re


def without_exception(answer, packet):
    positions = packet.get("uses", {}).get("influence", {}).get("positions", {})
    if "C" not in positions.values():
        return answer
    # Only standalone sentences after complete prose on the same line.
    pattern = r"(?<=[。！？])(?:若|如果|假如)(?:你|您)?(?:仍然|还是|仍)?(?:一定要?|坚持|非要)[^。！？\n]{1,150}[。！？]"
    return re.sub(pattern, "", answer)
