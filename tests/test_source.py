# -*- coding: utf-8 -*-
import pytest

from chapter_slicer import source


def test_opens_a_normal_pdf(breadcrumb_doc, tmp_path):
    path = tmp_path / "book.pdf"
    path.write_bytes(breadcrumb_doc.tobytes())
    with source.open_pdf(path) as doc:
        assert doc.page_count == 16


def test_reports_a_missing_file_by_name(tmp_path):
    with pytest.raises(source.UnusablePDF, match="nope.pdf"):
        source.open_pdf(tmp_path / "nope.pdf")


def test_rejects_a_file_that_is_not_a_pdf(tmp_path):
    path = tmp_path / "book.pdf"
    path.write_text("this is not a pdf", encoding="utf-8")
    with pytest.raises(source.UnusablePDF):
        source.open_pdf(path)


def test_rejects_a_scan_with_no_text_layer(image_only_doc, tmp_path):
    """OCR is out of scope; failing loudly beats emitting garbage slices."""
    path = tmp_path / "scan.pdf"
    path.write_bytes(image_only_doc.tobytes())
    with pytest.raises(source.UnusablePDF, match="text layer"):
        source.open_pdf(path)


def test_a_book_with_a_few_blank_pages_is_still_usable(breadcrumb_doc, tmp_path):
    """The real book has 2 empty pages out of 280 and must open fine."""
    path = tmp_path / "book.pdf"
    path.write_bytes(breadcrumb_doc.tobytes())
    with source.open_pdf(path) as doc:
        assert doc.page_count
