# -*- coding: utf-8 -*-
"""Chapters from the PDF's own bookmarks.

When a PDF carries a real outline it is the most reliable source there is, so
it outranks every text heuristic. Plenty of books have none -- the sample
Masterbook included -- in which case this returns nothing and the text-based
detectors take over.
"""
from collections import defaultdict

from .. import textutil
from .candidate import Candidate
from .chapter_words import chapter_number

SOURCE = "outline"
MIN_ENTRIES = 2


def detect(doc):
    """One candidate per entry of the shallowest level worth using."""
    try:
        toc = doc.get_toc(simple=True)
    except Exception:
        return []
    if not toc:
        return []

    by_level = defaultdict(list)
    for level, title, page in toc:
        if page and page > 0:
            by_level[level].append((title, page))

    # A single "Contents" node at level 1 is not a chapter list; drop down a
    # level until there are enough entries to be one.
    usable = [level for level in sorted(by_level) if len(by_level[level]) >= MIN_ENTRIES]
    if not usable:
        return []
    entries = by_level[usable[0]]

    candidates = []
    for title, page in entries:
        clean = textutil.normalize(title)
        candidates.append(Candidate(
            start_index=page - 1,          # bookmark pages are 1-based
            chapter_no=chapter_number(clean),
            title=clean,
            source=SOURCE,
            confidence=0.9,
            evidence=clean,
        ))

    candidates.sort(key=lambda c: c.start_index)
    for position, candidate in enumerate(candidates):
        candidate.end_index = (candidates[position + 1].start_index
                               if position + 1 < len(candidates) else doc.page_count)
    return candidates
