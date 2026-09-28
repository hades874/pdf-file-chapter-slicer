# -*- coding: utf-8 -*-
from chapter_slicer.detect import headings


def test_finds_a_candidate_at_each_chapter_opener(nctb_doc):
    assert [c.start_index for c in headings.detect(nctb_doc)] == [2, 7, 12]


def test_reads_bangla_ordinal_words_as_chapter_numbers(nctb_doc):
    """প্রথম অধ্যায় is chapter 1 even though no digit appears."""
    assert [c.chapter_no for c in headings.detect(nctb_doc)] == [1, 2, 3]


def test_ignores_a_cross_reference_in_running_text(nctb_doc):
    """Page 9 says 'দেখো অধ্যায় ০৩' at body size; that is not a chapter start."""
    assert 9 not in [c.start_index for c in headings.detect(nctb_doc)]


def test_ignores_a_page_that_lists_several_chapters(nctb_doc):
    """Page 1 names three chapters in large type -- a listing, not an opener."""
    assert 1 not in [c.start_index for c in headings.detect(nctb_doc)]


def test_reports_its_source(nctb_doc):
    assert {c.source for c in headings.detect(nctb_doc)} == {"headings"}


def test_finds_nothing_in_a_book_with_no_large_headings(breadcrumb_doc):
    """The sample Masterbook has no chapter-opener headings at all."""
    assert headings.detect(breadcrumb_doc) == []
