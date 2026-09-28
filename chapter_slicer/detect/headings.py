# -*- coding: utf-8 -*-
"""Chapters from a large heading on the chapter's opening page.

This is the NCTB-textbook shape: a chapter starts on its own page under a
title set much larger than the body. Three conditions must hold together, and
dropping any one of them lets false positives through:

* the text names a chapter,
* it sits in the top half of the page,
* it is set at least `SIZE_RATIO` times the page's median body size.

The size gate is what separates a real opener from "দেখো অধ্যায় ৩" in running
text. A page naming two or more different chapters is a listing -- a contents
page, a syllabus summary, a suggestion page -- and is skipped outright.
"""
import statistics

from .. import textutil
from .candidate import Candidate
from .chapter_words import all_chapter_numbers, chapter_number

SOURCE = "headings"

#: A heading must be at least this many times the page's median text size.
SIZE_RATIO = 1.3
#: ...and sit within this fraction of the page, measured from the top.
TOP_FRACTION = 0.5


def _spans(page):
    for block in page.get_text("dict").get("blocks", []):
        for line in block.get("lines", []):
            for span in line.get("spans", []):
                text = textutil.normalize(span.get("text", ""))
                if text:
                    yield text, span


def _page_candidate(page, page_index):
    spans = list(_spans(page))
    if not spans:
        return None

    page_text = textutil.normalize(" ".join(text for text, _ in spans))
    if len(all_chapter_numbers(page_text)) > 1:
        return None      # a listing page, not a chapter opener

    median_size = statistics.median([span["size"] for _, span in spans])
    cutoff = page.rect.y0 + page.rect.height * TOP_FRACTION

    for text, span in spans:
        if span["size"] < median_size * SIZE_RATIO:
            continue
        if span["bbox"][1] > cutoff:
            continue
        number = chapter_number(text)
        if number is None:
            continue
        return Candidate(
            start_index=page_index,
            chapter_no=number,
            title=None,
            source=SOURCE,
            confidence=0.75,
            evidence=text,
        )
    return None


def detect(doc):
    """One candidate per page that opens a chapter."""
    candidates = []
    for index in range(doc.page_count):
        found = _page_candidate(doc[index], index)
        if found is not None:
            candidates.append(found)

    # Reject anything that breaks ascending chapter order -- a later page
    # cannot open an earlier chapter.
    kept, highest = [], 0
    for candidate in candidates:
        if candidate.chapter_no is not None and candidate.chapter_no <= highest:
            continue
        if candidate.chapter_no is not None:
            highest = candidate.chapter_no
        kept.append(candidate)

    for position, candidate in enumerate(kept):
        candidate.end_index = (kept[position + 1].start_index
                               if position + 1 < len(kept) else doc.page_count)
    return kept
