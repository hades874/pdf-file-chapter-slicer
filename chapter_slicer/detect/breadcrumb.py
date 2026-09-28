# -*- coding: utf-8 -*-
"""Chapters from an arrow breadcrumb in the running header.

10 Minute School Masterbooks print `<book> ▶ অধ্যায় ০১ ▶ <title>` on every
page of a chapter, which makes the second segment a chapter key that changes
exactly at chapter boundaries. On the sample book this reproduces all twelve
chapters exactly, including the two whose key is a name rather than a number.

The breadcrumb must be read from the *line* that holds the arrow, not from the
whole header band: on later pages body text sits inside the band and welding it
on turns one chapter into a run of one-page fragments.
"""
from .. import textutil
from .candidate import Candidate
from .chapter_words import chapter_number

SOURCE = "breadcrumb"


def _breadcrumb_of(page, top_frac):
    for line in textutil.band_lines(page, top_frac=top_frac):
        if textutil.has_arrow(line):
            segments = [s for s in textutil.split_breadcrumb(line) if s]
            if len(segments) >= 2:
                return segments, line
    return None, None


def detect(doc, top_frac=0.08):
    """Group consecutive pages sharing a breadcrumb key into candidates."""
    keys = []
    for index in range(doc.page_count):
        segments, line = _breadcrumb_of(doc[index], top_frac)
        if segments is None:
            keys.append((None, None, None))
        else:
            # A named section prints only `<book> ▶ <name>`; there the key
            # doubles as the title.
            title = segments[2] if len(segments) >= 3 else segments[1]
            keys.append((segments[1], title, line))

    candidates, previous = [], object()
    for index, (key, title, line) in enumerate(keys):
        if key is None:
            previous = None
            continue
        if key == previous:
            continue
        previous = key
        candidates.append(Candidate(
            start_index=index,
            chapter_no=chapter_number(key),
            title=title,
            source=SOURCE,
            evidence=line,
        ))

    # A run's length is only known once the next run starts.
    for position, candidate in enumerate(candidates):
        next_start = (candidates[position + 1].start_index
                      if position + 1 < len(candidates) else doc.page_count)
        candidate.end_index = next_start
        length = next_start - candidate.start_index
        candidate.confidence = 0.95 if length >= 3 else 0.6
    return candidates
