# -*- coding: utf-8 -*-
import pymupdf as fitz
import pytest

from chapter_slicer import pagemap
from tests.conftest import PageBuilder, build_pdf


def _numbered_book(offset, count=24, extra_noise=False):
    """Book whose printed page N sits at 1-based PDF page N + offset."""
    pages = []
    for index in range(count):
        page = PageBuilder()
        printed = index + 1 - offset
        if printed >= 1:
            page.text(730, str(printed), size=10, font="ascii")
        if extra_noise:
            # body numbers bleeding into the footer band, as in the real book
            page.text(722, "(3) 190.50 taka 1500", size=9, font="ascii")
        page.text(300, f"body {index}", size=10, font="ascii")
        pages.append(page)
    return fitz.open("pdf", build_pdf(pages))


def test_detects_zero_offset_when_printed_equals_pdf_page():
    doc = _numbered_book(offset=0)
    mapping = pagemap.detect(doc)
    assert mapping.source == "detected-footer"
    assert mapping.printed_for(0) == 1
    assert mapping.printed_for(10) == 11


def test_detects_a_front_matter_offset():
    doc = _numbered_book(offset=8)
    mapping = pagemap.detect(doc)
    assert mapping.printed_for(8) == 1
    assert mapping.printed_for(20) == 13


def test_ignores_body_numbers_that_bleed_into_the_footer_band():
    """The real book has stray numbers in the band; the modal vote must win."""
    doc = _numbered_book(offset=0, extra_noise=True)
    mapping = pagemap.detect(doc)
    assert mapping.printed_for(10) == 11


def test_front_matter_before_the_first_printed_number_has_no_printed_page():
    doc = _numbered_book(offset=8)
    mapping = pagemap.detect(doc)
    assert mapping.printed_for(0) is None


def test_manual_offset_overrides_detection():
    doc = _numbered_book(offset=0)
    mapping = pagemap.detect(doc, override_offset=5)
    assert mapping.source == "manual"
    assert mapping.printed_for(10) == 6


def test_uses_embedded_page_labels_when_present():
    pages = [PageBuilder().text(300, f"p{i}", size=10, font="ascii") for i in range(6)]
    data = build_pdf(pages, labels=[
        {"startpage": 0, "prefix": "", "style": "r", "firstpagenum": 1},
        {"startpage": 2, "prefix": "", "style": "D", "firstpagenum": 1},
    ])
    doc = fitz.open("pdf", data)
    mapping = pagemap.detect(doc)
    assert mapping.source == "labels"
    assert mapping.printed_for(0) == "i"
    assert mapping.printed_for(2) == 1


def test_reports_no_mapping_when_the_book_has_no_page_numbers():
    pages = [PageBuilder().text(300, "text only", size=10, font="ascii") for _ in range(6)]
    doc = fitz.open("pdf", build_pdf(pages))
    mapping = pagemap.detect(doc)
    assert mapping.source == "none"
    assert mapping.printed_for(3) is None


def test_splits_into_segments_when_the_offset_changes_mid_book():
    """Inserted plates shift the offset partway; one global offset would be wrong."""
    pages = []
    for index in range(30):
        printed = index + 1 if index < 15 else index + 1 - 4
        page = PageBuilder().text(730, str(printed), size=10, font="ascii")
        page.text(300, f"body {index}", size=10, font="ascii")
        pages.append(page)
    doc = fitz.open("pdf", build_pdf(pages))

    mapping = pagemap.detect(doc)

    assert len(mapping.segments) == 2
    assert mapping.printed_for(5) == 6
    assert mapping.printed_for(20) == 17


def test_a_contents_page_does_not_become_its_own_segment():
    """The contents page lists page RANGES, not its own number.

    Those numbers vote for a nonsense offset. Because the page precedes every
    real segment it cannot be merged backwards, so it must be discarded rather
    than left as a one-page segment that reports a wrong printed page.
    """
    pages = [PageBuilder().text(300, "cover", size=10, font="ascii")]
    contents = PageBuilder()
    for row, (start, end) in enumerate([(9, 40), (41, 72), (73, 98)]):
        contents.text(720 + row, f"{start}-{end}", size=9, font="ascii")
    pages.append(contents)
    for index in range(2, 26):
        page = PageBuilder().text(730, str(index + 1), size=10, font="ascii")
        page.text(300, f"body {index}", size=10, font="ascii")
        pages.append(page)
    doc = fitz.open("pdf", build_pdf(pages))

    mapping = pagemap.detect(doc)

    assert len(mapping.segments) == 1
    assert mapping.printed_for(1) is None
    assert mapping.printed_for(10) == 11


def test_index_for_printed_is_the_inverse_of_printed_for():
    doc = _numbered_book(offset=8)
    mapping = pagemap.detect(doc)
    assert mapping.index_for_printed(1) == 8
    assert mapping.printed_for(mapping.index_for_printed(13)) == 13


def test_index_for_printed_returns_none_outside_the_book():
    doc = _numbered_book(offset=8)
    mapping = pagemap.detect(doc)
    assert mapping.index_for_printed(9999) is None
