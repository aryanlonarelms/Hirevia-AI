"""Deterministic requirements coverage; never an invented ATS score."""
from collections import Counter
from careerlens.models import Analysis


def compute_coverage(a: Analysis) -> dict:
    matched = len(a.matched)
    uncertain = len(a.uncertain)
    missing = len(a.not_demonstrated)
    total = matched + uncertain + missing
    percent = round(matched / total * 100) if total else 0
    categories = Counter()
    for item in a.matched:
        categories[(item.category or "Other", "Matched")] += 1
    for item in a.uncertain:
        categories[(item.category or "Other", "Uncertain")] += 1
    for item in a.not_demonstrated:
        categories[(item.category or "Other", "Not demonstrated")] += 1
    return dict(matched=matched, uncertain=uncertain, missing=missing, total=total, coverage=percent, categories=categories)
