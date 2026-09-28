# -*- coding: utf-8 -*-
import pymupdf as fitz

from chapter_slicer import pagemap
from chapter_slicer.detect import contents
from tests.conftest import PageBuilder, build_pdf


def test_finds_every_row_of_the_printed_contents_page(breadcrumb_doc):
    mapping = pagemap.detect(breadcrumb_doc)
    found, _ = contents.detect(breadcrumb_doc, mapping)
    assert len(found) == 4


def test_reads_chapter_numbers_written_in_bangla_numerals(breadcrumb_doc):
    mapping = pagemap.detect(breadcrumb_doc)
    found, _ = contents.detect(breadcrumb_doc, mapping)
    assert [c.chapter_no for c in found] == [1, 2, 3, 4]


def test_numbers_the_named_section_that_the_breadcrumb_cannot(breadcrumb_doc):
    """This is the only source that knows the named section is chapter 4."""
    mapping = pagemap.detect(breadcrumb_doc)
    found, _ = contents.detect(breadcrumb_doc, mapping)
    assert found[3].chapter_no == 4
    assert found[3].title == "\u09ae\u09a1\u09c7\u09b2"   # মডেল


def test_converts_printed_ranges_into_pdf_indices(breadcrumb_doc):
    mapping = pagemap.detect(breadcrumb_doc)
    found, _ = contents.detect(breadcrumb_doc, mapping)
    assert [c.start_index for c in found] == [2, 6, 10, 14]
    assert found[0].end_index == 6


def test_reports_which_page_was_the_contents_page(breadcrumb_doc):
    mapping = pagemap.detect(breadcrumb_doc)
    _, contents_index = contents.detect(breadcrumb_doc, mapping)
    assert contents_index == 1


def test_finds_nothing_in_a_book_with_no_contents_page():
    pages = [PageBuilder().text(300, f"body {i}", size=10, font="ascii") for i in range(10)]
    doc = fitz.open("pdf", build_pdf(pages))
    found, contents_index = contents.detect(doc, pagemap.PageMap(source="none"))
    assert found == []
    assert contents_index is None


def test_reports_its_source(breadcrumb_doc):
    mapping = pagemap.detect(breadcrumb_doc)
    found, _ = contents.detect(breadcrumb_doc, mapping)
    assert {c.source for c in found} == {"contents"}
