# -*- coding: utf-8 -*-
import pymupdf as fitz

from chapter_slicer.detect import outline
from tests.conftest import PageBuilder, build_pdf


def test_reads_one_candidate_per_top_level_bookmark(nctb_doc):
    assert len(outline.detect(nctb_doc)) == 3


def test_converts_one_based_bookmark_pages_to_zero_based_indices(nctb_doc):
    assert [c.start_index for c in outline.detect(nctb_doc)] == [2, 7, 12]


def test_parses_the_chapter_number_from_the_bookmark_title(nctb_doc):
    assert [c.chapter_no for c in outline.detect(nctb_doc)] == [1, 2, 3]


def test_reports_its_source(nctb_doc):
    assert {c.source for c in outline.detect(nctb_doc)} == {"outline"}


def test_finds_nothing_when_the_pdf_has_no_outline(breadcrumb_doc):
    """The sample Masterbook has no bookmarks at all."""
    assert outline.detect(breadcrumb_doc) == []


def test_uses_the_shallowest_level_that_has_several_entries():
    """A book whose level 1 is a single 'Contents' node must not yield one chapter."""
    pages = [PageBuilder().text(300, f"p{i}", size=10, font="ascii") for i in range(12)]
    data = build_pdf(pages, toc=[
        [1, "Contents", 1],
        [2, "Chapter 1", 3],
        [2, "Chapter 2", 7],
        [2, "Chapter 3", 10],
    ])
    doc = fitz.open("pdf", data)
    candidates = outline.detect(doc)
    assert [c.start_index for c in candidates] == [2, 6, 9]
