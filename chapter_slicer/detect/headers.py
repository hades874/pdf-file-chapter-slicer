# -*- coding: utf-8 -*-
"""Chapters from plain running-header changes -- the reference script's method.

Kept as the last resort, for books that print a per-chapter header but no
breadcrumb, no contents table and no large openers. On its own this signal is
noisy, which is why it ranks below every other source: any page whose header
renders differently starts a new "chapter".
"""
from .. import textutil
from .candidate import Candidate
from .chapter_words import chapter_number

SOURCE = "headers"


def _header_of(page, top_frac):
    """The most substantial line in the header band, or None."""
    lines = textutil.band_lines(page, top_frac=top_frac)
    return max(lines, key=len) if lines else None


def detect(doc, top_frac=0.12, min_pages=1):
    """Group consecutive pages sharing a header line."""
    spans, previous = [], object()
    for index in range(doc.page_count):
        header = _header_of(doc[index], top_frac)
        if header is None:
            previous = None
            continue
        if header == previous:
            spans[-1][2] = index + 1
            continue
        previous = header
        spans.append([header, index, index + 1])

    if min_pages > 1:
        merged = []
        for span in spans:
            if merged and (span[2] - span[1]) < min_pages:
                merged[-1][2] = span[2]
            else:
                merged.append(span)
        spans = merged

    candidates = []
    for header, start, end in spans:
        candidates.append(Candidate(
            start_index=start,
            end_index=end,
            chapter_no=chapter_number(header),
            title=header,
            source=SOURCE,
            confidence=0.5,
            evidence=header,
        ))
    return candidates
