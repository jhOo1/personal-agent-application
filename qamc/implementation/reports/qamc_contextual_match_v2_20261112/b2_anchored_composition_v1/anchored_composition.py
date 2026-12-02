"""An input-only composition of already compiled General-One and Direct writer packets."""


BASE = 'GENERAL_ONE'
ALT = 'DIRECT'


def accept(general, direct):
    """Choose the observed Direct endpoint only when it narrows the visible evidence."""
    g, d = (compiled['uses'].get('influence', {}) for compiled in (general,direct))
    if g.get('hard_gate_open') is not True or d.get('hard_gate_open') is not True:
        return BASE
    if any(status!='OK' for endpoint in (general,direct) for status in endpoint['statuses'].values()):
        return BASE
    if not direct['visible'] < general['visible']:
        return BASE
    g_required = {m for m, level in g['positions'].items() if level=='C'}
    d_required = {m for m, level in d['positions'].items() if level=='C'}
    if not g_required or g_required != d_required or g_required - direct['visible']:
        return BASE
    if general['uses'].get('expression',{}) != direct['uses'].get('expression',{}):
        return BASE
    return ALT
