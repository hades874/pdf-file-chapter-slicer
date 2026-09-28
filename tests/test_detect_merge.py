# -*- coding: utf-8 -*-
import pymupdf as fitz

from chapter_slicer import detect, pagemap
from tests.conftest import PageBuilder, build_pdf


def test_uses_the_breadcrumb_for_boundaries_on_a_masterbook(breadcrumb_doc):
    result = detect.run(breadcrumb_doc, pagemap.detect(breadcrumb_doc))
    assert result.primary == "breadcrumb"
    assert [c.start_index for c in result.chapters] == [2, 6, 10, 14]


def test_fills_a_missing_number_from_the_contents_page(breadcrumb_doc):
    """The named section has no অধ্যায় NN; only the contents page numbers it."""
    result = detect.run(breadcrumb_doc, pagemap.detect(breadcrumb_doc))
    assert [c.chapter_no for c in result.chapters] == [1, 2, 3, 4]


def test_fills_a_missing_title_from_the_contents_page(breadcrumb_doc):
    result = detect.run(breadcrumb_doc, pagemap.detect(breadcrumb_doc))
    assert all(c.title for c in result.chapters)


def test_records_front_matter_before_the_first_chapter(breadcrumb_doc):
    result = detect.run(breadcrumb_doc, pagemap.detect(breadcrumb_doc))
    assert result.front_matter == (0, 2)


def test_chapters_tile_the_book_without_gaps(breadcrumb_doc):
    result = detect.run(breadcrumb_doc, pagemap.detect(breadcrumb_doc))
    for earlier, later in zip(result.chapters, result.chapters[1:]):
        assert earlier.end_index == later.start_index
    assert result.chapters[-1].end_index == breadcrumb_doc.page_count


def test_prefers_the_outline_when_the_pdf_has_one(nctb_doc):
    result = detect.run(nctb_doc, pagemap.detect(nctb_doc))
    assert result.primary == "outline"
    assert [c.start_index for c in result.chapters] == [2, 7, 12]


def test_agreement_between_sources_raises_confidence(nctb_doc):
    """Outline and headings agree on all three openers."""
    result = detect.run(nctb_doc, pagemap.detect(nctb_doc))
    assert all(c.confidence >= 0.9 for c in result.chapters)


def test_falls_back_to_plain_headers_when_nothing_else_fires(plain_header_doc):
    result = detect.run(plain_header_doc, pagemap.detect(plain_header_doc))
    assert result.primary == "headers"
    assert len(result.chapters) == 3


def test_renumbers_and_flags_when_numbers_are_not_a_clean_run():
    """A book numbered 1, 5, 9 gets sequential numbers plus a flag."""
    pages = [PageBuilder().text(300, "cover", size=10, font="ascii")]
    for number in (1, 5, 9):
        for _ in range(4):
            page = PageBuilder().text(300, "body", size=10, font="ascii")
            pages.append(page)
    data = build_pdf(pages, toc=[[1, f"Chapter {n}", 1 + i * 4 + 1]
                                 for i, n in enumerate((1, 5, 9))])
    doc = fitz.open("pdf", data)

    result = detect.run(doc, pagemap.detect(doc))

    assert [c.chapter_no for c in result.chapters] == [1, 2, 3]
    assert all("renumbered" in c.flags for c in result.chapters)


def test_flags_a_suspiciously_short_chapter(breadcrumb_doc):
    result = detect.run(breadcrumb_doc, pagemap.detect(breadcrumb_doc))
    short = [c for c in result.chapters if c.end_index - c.start_index < 3]
    assert short and all("short" in c.flags for c in short)


def test_reports_what_every_source_found(breadcrumb_doc):
    """The diagnostic that makes a zero-chapter result debuggable."""
    result = detect.run(breadcrumb_doc, pagemap.detect(breadcrumb_doc))
    assert set(result.sources) == {"outline", "breadcrumb", "contents", "headings", "headers"}
    assert result.sources["breadcrumb"] == 4
    assert result.sources["outline"] == 0


def test_returns_no_chapters_for_a_book_with_no_signal(image_only_doc):
    result = detect.run(image_only_doc, pagemap.detect(image_only_doc))
    assert result.chapters == []
