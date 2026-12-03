"""Dispatch a requested artifact for a recipient to selective history generation."""
import re

ARTIFACT = re.compile(r"\b(email|letter|memo|announcement|invitation|notice|message|speech|presentation|handout|newsletter|signage|brochure|post|guide|instructions|template|report|article|description|introduction)\b", re.I)
PRODUCE = re.compile(r"\b(write|draft|create|compose|prepare|design|make|craft|develop|generate|outline|edit|revise|rewrite|help me with)\b", re.I)


def choose(query):
    return 'SELECTED' if ARTIFACT.search(query) and PRODUCE.search(query) else 'QAMC'
