# -*- coding: utf-8 -*-
"""Chapters from the book's own printed contents page.

On the sample book this page lists all twelve chapters as title / number /
printed range, and it is the only source that numbers the two sections whose
running header carries a name instead of `অধ্যায় NN`. Its page ranges are
*printed* pages, so they are converted through the page map.

The page is also recorded as front matter: it mentions every chapter, so any
detector left to its own devices would happily turn it into a chapter itself.
"""
import re

from .. import textutil
from .candidate import Candidate

SOURCE = "contents"

#: How far into the book to look for a contents page.
MAX_SCAN_PAGES = 15
#: A page needs at least this many parsable rows to be the contents page.
MIN_ROWS = 3

_DIGITS = f"[0-9{textutil.BANGLA_DIGITS}]"
_NUMBER_ONLY = re.compile(rf"^{_DIGITS}{{1,3}}$")
_RANGE_ONLY = re.compile(rf"^({_DIGITS}{{1,4}})\s*[-\u2013\u2014]\s*({_DIGITS}{{1,4}})$")
_ROW_ON_ONE_LINE = re.compile(
    rf"^(?P<title>.+?)\s+(?P<no>{_DIGITS}{{1,3}})\s+"
    rf"(?P<start>{_DIGITS}{{1,4}})\s*[-\u2013\u2014]\s*(?P<end>{_DIGITS}{{1,4}})$"
)


def _rows_on_page(page):
    """Parse (chapter_no, title, printed_start, printed_end) rows from a page."""
    lines = [line for line in textutil.band_lines(page) if line]
    rows = []

    index = 0
    while index < len(lines):
        # Layout used by the sample book: three consecutive lines.
        if (index + 2 < len(lines)
                and _NUMBER_ONLY.match(lines[index + 1])
                and _RANGE_ONLY.match(lines[index + 2])):
            start, end = _RANGE_ONLY.match(lines[index + 2]).groups()
            rows.append((
                textutil.parse_int(lines[index + 1]),
                lines[index],
                textutil.parse_int(start),
                textutil.parse_int(end),
            ))
            index += 3
            continue

        # Layout where the whole row sits on one line.
        match = _ROW_ON_ONE_LINE.match(lines[index])
        if match:
            rows.append((
                textutil.parse_int(match.group("no")),
                match.group("title").strip(" .\u2026"),
                textutil.parse_int(match.group("start")),
                textutil.parse_int(match.group("end")),
            ))
        index += 1

    return rows


def detect(doc, page_map, max_scan_pages=MAX_SCAN_PAGES):
    """Return (candidates, contents_page_index).

    `page_map` converts the printed ranges into PDF indices; without a usable
    map the rows cannot be placed and nothing is returned.
    """
    best_rows, best_index = [], None
    for index in range(min(max_scan_pages, doc.page_count)):
        rows = _rows_on_page(doc[index])
        if len(rows) >= MIN_ROWS and len(rows) > len(best_rows):
            best_rows, best_index = rows, index

    if best_index is None:
        return [], None

    candidates = []
    for chapter_no, title, printed_start, printed_end in best_rows:
        start_index = page_map.index_for_printed(printed_start)
        if start_index is None:
            continue
        end_index = page_map.index_for_printed(printed_end)
        candidates.append(Candidate(
            start_index=start_index,
            chapter_no=chapter_no,
            title=title,
            source=SOURCE,
            confidence=0.8,
            evidence=f"{title} {chapter_no} {printed_start}-{printed_end}",
            end_index=end_index + 1 if end_index is not None else None,
        ))

    return candidates, best_index
