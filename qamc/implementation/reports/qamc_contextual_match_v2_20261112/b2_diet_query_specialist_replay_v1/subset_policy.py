"""Compare two available writer packets using only their actual evidence."""
def choose_packet(unified, specialist, *, prefer_narrow=True):
    if unified['task'] != specialist['task']:
        raise ValueError('Mismatched task')
    def evidence(packet):
        return {(s['memory_id'],s['text']) for s in packet['history']}
    q,s=evidence(unified),evidence(specialist)
    use_specialist = s < q if prefer_narrow else q < s
    return 'SS' if use_specialist else 'QS'
