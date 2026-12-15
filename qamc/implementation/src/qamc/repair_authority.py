"""Authorize a closed assignment independently of the proposed draft."""
from qamc.personal_links import visible


def sources(links):
    return {k for _,_,ids in links or [] for k in ids}


def agreement(links, independent):
    return len(sources(links).intersection(independent or {}))


def permitted(view,links,independent):
    """Two distinct corroborated records may reopen a closed personal assignment."""
    return bool(links) and (bool(visible(view)) or agreement(links,independent)>=2)
