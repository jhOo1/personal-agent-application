"""A request to enforce a known restriction cannot reopen a source."""
from qamc import revision_scope as scope


def extra_sources(view,links):
    cited = scope.permission.sources(links)
    return cited-scope.permission.visible(view)


def permit(info,extra):
    """Accept a whole packet only if each restriction stays within the initial evidence."""
    return scope.authorize(info,info["overlap"]) and not (info["unmet"] and extra)


def project(view,records,draft,links,independent):
    info = scope.audit(view,links)
    info["overlap"] = scope.permission.agreement(links,independent)
    if not permit(info,extra_sources(view,links)):
        return None
    return scope.draft_link.project(view,records,draft,links,"linked")
