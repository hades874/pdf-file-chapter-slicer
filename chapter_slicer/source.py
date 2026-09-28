# -*- coding: utf-8 -*-
"""Opening a book, and refusing the ones this tool cannot handle.

The failure worth guarding hardest is a scan: every detector reads text, so a
PDF with no text layer produces zero chapters or, worse, a plausible-looking
handful. Saying so plainly beats writing garbage slices.
"""
from pathlib import Path

import pymupdf as fitz

#: Fraction of pages that must carry text for the book to be worth scanning.
MIN_TEXT_PAGE_RATIO = 0.05


class UnusablePDF(RuntimeError):
    """Raised when a PDF cannot be sliced, with the reason spelled out."""


def _text_page_ratio(doc, sample=60):
    """Fraction of a sample of pages that carry any text."""
    step = max(1, doc.page_count // sample)
    indices = list(range(0, doc.page_count, step))
    if not indices:
        return 0.0
    with_text = sum(1 for i in indices if doc[i].get_text().strip())
    return with_text / len(indices)


def open_pdf(path, require_text=True):
    """Open `path`, or raise UnusablePDF explaining why it cannot be used."""
    path = Path(path)
    if not path.is_file():
        raise UnusablePDF("no such file: {}".format(path))

    try:
        doc = fitz.open(path)
    except Exception as error:
        raise UnusablePDF("could not open {} as a PDF: {}".format(path.name, error)) from None

    if doc.needs_pass:
        doc.close()
        raise UnusablePDF(
            "{} is password protected; decrypt it first".format(path.name))

    if not doc.page_count:
        doc.close()
        raise UnusablePDF("{} has no pages".format(path.name))

    if require_text and _text_page_ratio(doc) < MIN_TEXT_PAGE_RATIO:
        doc.close()
        raise UnusablePDF(
            "{} has no text layer -- it looks like a scan. Chapter detection "
            "reads text, and OCR is not supported, so slicing it would produce "
            "meaningless files.".format(path.name))

    return doc
