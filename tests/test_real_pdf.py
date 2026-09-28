# -*- coding: utf-8 -*-
"""Regression test against a real book.

The expected values below were established by inspecting
`pdf/Marketing 1st Paper.pdf` directly -- a 10 Minute School Masterbook,
উৎপাদন ব্যবস্থাপনা ও বিপণন ১ম পত্র, HSC 2026 -- and cross-checking the
breadcrumb headers against the book's own printed contents page, which agree
on all twelve chapters. Skipped when the PDF is not present.
"""
from pathlib import Path

import pytest

from chapter_slicer import cli, detect, pagemap, plan, slicer, source

BOOK = Path(__file__).resolve().parent.parent / "pdf" / "Marketing 1st Paper.pdf"

#: (chapter number, first printed page, last printed page). Printed page
#: equals the 1-based PDF page in this book.
EXPECTED = [
    (1, 9, 40), (2, 41, 72), (3, 73, 98), (4, 99, 120),
    (5, 121, 145), (6, 146, 168), (7, 169, 197), (8, 198, 214),
    (9, 215, 232), (10, 233, 254), (11, 255, 266), (12, 267, 280),
]

pytestmark = pytest.mark.skipif(not BOOK.is_file(), reason="sample book not present")


@pytest.fixture(scope="module")
def doc():
    handle = source.open_pdf(BOOK)
    yield handle
    handle.close()


@pytest.fixture(scope="module")
def result(doc):
    return detect.run(doc, pagemap.detect(doc))


def test_the_book_is_the_one_these_expectations_describe(doc):
    assert doc.page_count == 280


def test_page_offset_is_zero(doc):
    mapping = pagemap.detect(doc)
    assert mapping.source == "detected-footer"
    assert mapping.segments[-1]["offset"] == 0


def test_finds_exactly_twelve_chapters(result):
    assert len(result.chapters) == 12


def test_the_breadcrumb_header_is_the_primary_source(result):
    """This book has no outline and no large chapter-opener headings."""
    assert result.primary == "breadcrumb"
    assert result.sources["outline"] == 0
    assert result.sources["headings"] == 0


def test_every_chapter_boundary_matches_the_printed_contents_page(result):
    actual = [(c.chapter_no, c.start_index + 1, c.end_index) for c in result.chapters]
    assert actual == EXPECTED


def test_the_two_named_sections_are_numbered_from_the_contents_page(result):
    """Chapters 11 and 12 carry a name, not অধ্যায় NN, in their header."""
    for chapter in result.chapters[-2:]:
        assert "contents" in chapter.source
        assert chapter.title


def test_front_matter_is_the_first_eight_pages(result):
    assert result.front_matter == (0, 8)


def test_detection_raises_no_warnings(result):
    assert result.warnings == []


def test_printed_pages_match_pdf_pages(doc, result):
    mapping = pagemap.detect(doc)
    for chapter, (_, printed_start, printed_end) in zip(result.chapters, EXPECTED):
        assert mapping.printed_for(chapter.start_index) == printed_start
        assert mapping.printed_for(chapter.end_index - 1) == printed_end


def test_end_to_end_produces_the_agreed_filenames(doc, tmp_path):
    mapping = pagemap.detect(doc)
    built = plan.build(BOOK, doc, detect.run(doc, mapping), mapping,
                       grade="hsc", subject="mkt1", year=2026)
    written = slicer.slice_pdf(built, out_dir=tmp_path / "out")

    assert [p.name for p in written] == [
        "hsc-mkt1-ch{:02d}-2026.pdf".format(number) for number, _, _ in EXPECTED]


def test_end_to_end_slices_account_for_every_body_page(doc, tmp_path):
    """272 pages of chapters plus 8 of front matter is the whole book."""
    import pymupdf as fitz

    mapping = pagemap.detect(doc)
    built = plan.build(BOOK, doc, detect.run(doc, mapping), mapping,
                       grade="hsc", subject="mkt1", year=2026)
    written = slicer.slice_pdf(built, out_dir=tmp_path / "out")

    total = 0
    for path in written:
        with fitz.open(path) as chunk:
            total += chunk.page_count
    assert total == 272
    assert total + 8 == doc.page_count


def test_cli_round_trip_on_the_real_book(tmp_path, capsys):
    plan_path = tmp_path / "plan.json"
    assert cli.main(["plan", str(BOOK), "--grade", "hsc", "--subject", "mkt1",
                     "--year", "2026", "--out", str(plan_path)]) == 0
    assert cli.main(["slice", str(plan_path),
                     "--out-dir", str(tmp_path / "out")]) == 0
    assert (tmp_path / "out" / "hsc-mkt1-ch01-2026.pdf").is_file()
    assert (tmp_path / "out" / "hsc-mkt1-2026-manifest.csv").is_file()
