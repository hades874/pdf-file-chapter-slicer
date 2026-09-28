# -*- coding: utf-8 -*-
"""Synthetic PDF fixtures.

Built in memory with PyMuPDF so detectors can be tested without shipping sample
books. Bangla text and Bangla numerals round-trip through get_text() exactly
when a Bengali-capable font is installed; when none is, Bangla fixtures skip.

Breadcrumb lines mix fonts on purpose: the real book draws the ▶ separator in
CambriaMath and the words in Kalpurush, so a fixture using one font for both
would not exercise the same span-grouping path.
"""
import os

import pymupdf as fitz
import pytest

ARROW = "\u25b6"
ADHYAY = "\u0985\u09a7\u09cd\u09af\u09be\u09df"          # অধ্যায়, precomposed য়
BOOK_TITLE = "\u0989\u09ce\u09aa\u09be\u09a6\u09a8"      # উৎপাদন
DEKHO = "\u09a6\u09c7\u0996\u09cb"                       # দেখো
CHAPTER_EN = "Chapter"

BANGLA_FONTS = [
    r"C:\Windows\Fonts\kalpurush.ttf",
    r"C:\Windows\Fonts\Nirmala.ttf",
    r"C:\Windows\Fonts\vrinda.ttf",
    "/usr/share/fonts/truetype/lohit-bengali/Lohit-Bengali.ttf",
]
SYMBOL_FONTS = [
    r"C:\Windows\Fonts\seguisym.ttf",
    r"C:\Windows\Fonts\cambria.ttc",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
]


def _first_existing(paths):
    for path in paths:
        if os.path.exists(path):
            return path
    return None


@pytest.fixture(scope="session")
def bangla_font():
    path = _first_existing(BANGLA_FONTS)
    if path is None:
        pytest.skip("no Bengali-capable font installed")
    return path


@pytest.fixture(scope="session")
def symbol_font():
    path = _first_existing(SYMBOL_FONTS)
    if path is None:
        pytest.skip("no font with the U+25B6 arrow glyph installed")
    return path


def bn_digits(number, width=2):
    """Render an int with Bangla numerals, zero padded to `width`."""
    digits = "\u09e6\u09e7\u09e8\u09e9\u09ea\u09eb\u09ec\u09ed\u09ee\u09ef"
    return "".join(digits[int(d)] for d in str(number).zfill(width))


class PageBuilder:
    """Collects text placements for one synthetic page.

    `runs` are (text, font_key) tuples laid out left to right on a single
    baseline, which is how a real breadcrumb with a symbol separator looks.
    """

    def __init__(self):
        self.items = []   # (x, y, text, size, font_key)
        self.runs = []    # (x, y, [(text, font_key)], size)

    def text(self, y, value, size=10, x=60, font="bn"):
        self.items.append((x, y, value, size, font))
        return self

    def line(self, y, runs, size=10, x=60):
        """Queue a run-sequence; build_pdf lays it out once real font metrics exist."""
        self.runs.append((x, y, runs, size))
        return self


def build_pdf(pages, bangla=None, symbol=None, toc=None, labels=None):
    """Return PDF bytes built from a list of PageBuilder."""
    doc = fitz.open()
    metrics = {
        "bn": fitz.Font(fontfile=bangla) if bangla else fitz.Font("helv"),
        "sym": fitz.Font(fontfile=symbol) if symbol else fitz.Font("helv"),
        "ascii": fitz.Font("helv"),
    }
    for builder in pages:
        page = doc.new_page(width=612, height=763)
        if bangla:
            page.insert_font(fontname="bn", fontfile=bangla)
        if symbol:
            page.insert_font(fontname="sym", fontfile=symbol)
        for x, y, value, size, font_key in builder.items:
            kwargs = {"fontsize": size}
            if font_key in ("bn", "sym"):
                kwargs["fontname"] = font_key
            page.insert_text((x, y), value, **kwargs)
        for x, y, runs, size in builder.runs:
            for value, font_key in runs:
                kwargs = {"fontsize": size}
                if font_key in ("bn", "sym"):
                    kwargs["fontname"] = font_key
                page.insert_text((x, y), value, **kwargs)
                x += metrics[font_key].text_length(value, fontsize=size) + 3
    if toc:
        doc.set_toc(toc)
    if labels:
        doc.set_page_labels(labels)
    data = doc.tobytes()
    doc.close()
    return data


# --- 10MS Masterbook shape ---------------------------------------------------

#: (title, first printed page, last printed page). Printed == 1-based PDF page.
BREADCRUMB_SECTIONS = [
    ("\u0995", 3, 6),        # ক
    ("\u0996", 7, 10),       # খ
    ("\u0997", 11, 14),      # গ
    ("\u09ae\u09a1\u09c7\u09b2", 15, 16),   # মডেল -- a *named* section, no number
]


@pytest.fixture
def breadcrumb_book(bangla_font, symbol_font):
    """Front matter + contents page + 3 numbered chapters + 1 named section."""
    pages = [PageBuilder().text(300, "cover", size=20, font="ascii")]

    contents = PageBuilder()
    y = 120
    for index, (title, start, end) in enumerate(BREADCRUMB_SECTIONS, 1):
        contents.text(y, title, size=11)
        contents.text(y + 14, bn_digits(index), size=11)
        contents.text(y + 28, f"{bn_digits(start, 1)}-{bn_digits(end, 1)}", size=11)
        y += 48
    pages.append(contents)

    for index, (title, start, end) in enumerate(BREADCRUMB_SECTIONS, 1):
        for printed in range(start, end + 1):
            page = PageBuilder()
            if index <= 3:
                runs = [(BOOK_TITLE, "bn"), (ARROW, "sym"),
                        (f"{ADHYAY} {bn_digits(index)}", "bn"),
                        (ARROW, "sym"), (title, "bn")]
            else:
                # A named section: two segments only, as the real book prints
                # its board-solutions and model-test parts.
                runs = [(BOOK_TITLE, "bn"), (ARROW, "sym"), (title, "bn")]
            page.line(38, runs)
            # body text intruding into the header band (trap 2)
            page.text(64, f"{DEKHO} body line", size=10)
            page.text(730, str(printed), size=10, font="ascii")
            pages.append(page)

    return build_pdf(pages, bangla=bangla_font, symbol=symbol_font)


@pytest.fixture
def breadcrumb_doc(breadcrumb_book):
    doc = fitz.open("pdf", breadcrumb_book)
    yield doc
    doc.close()


# --- NCTB textbook shape -----------------------------------------------------

PROTHOM = "\u09aa\u09cd\u09b0\u09a5\u09ae"              # প্রথম
DWITIYO = "\u09a6\u09cd\u09ac\u09bf\u09a4\u09c0\u09af\u09bc"   # দ্বিতীয়

#: (0-based start page, big heading text, title)
NCTB_CHAPTERS = [
    (2, f"{PROTHOM} {ADHYAY}", "\u0995"),                  # প্রথম অধ্যায়
    (7, f"{DWITIYO} {ADHYAY}", "\u0996"),                  # দ্বিতীয় অধ্যায়
    (12, f"{ADHYAY} {bn_digits(3)}", "\u0997"),            # অধ্যায় ০৩
]


@pytest.fixture
def nctb_book(bangla_font):
    """Textbook shape: large chapter-opener headings, an outline, page labels.

    Includes the two false positives that matter: a body-text cross-reference
    to another chapter, and a listing page naming several chapters at once.
    """
    starts = {start: (heading, title) for start, heading, title in NCTB_CHAPTERS}
    pages = []
    for index in range(17):
        page = PageBuilder()
        if index == 1:
            # A listing page: several chapters named at once, in large type.
            for row, (_, heading, _) in enumerate(NCTB_CHAPTERS):
                page.text(150 + row * 40, heading, size=16)
        elif index in starts:
            heading, title = starts[index]
            page.text(120, heading, size=24)
            page.text(160, title, size=18)
            page.text(300, "body text here", size=10, font="ascii")
        else:
            page.text(200, "body text here", size=10, font="ascii")
            if index == 9:
                # A cross-reference in running text must not start a chapter.
                page.text(230, f"{DEKHO} {ADHYAY} {bn_digits(3)}", size=10)
        page.text(730, str(index + 1), size=9, font="ascii")
        pages.append(page)

    toc = [[1, f"Chapter {i}", start + 1] for i, (start, _, _) in enumerate(NCTB_CHAPTERS, 1)]
    return build_pdf(pages, bangla=bangla_font, toc=toc)


@pytest.fixture
def nctb_doc(nctb_book):
    doc = fitz.open("pdf", nctb_book)
    yield doc
    doc.close()


@pytest.fixture
def image_only_doc():
    """A book with no text layer at all -- a scan."""
    doc = fitz.open()
    for _ in range(6):
        page = doc.new_page(width=612, height=763)
        page.draw_rect(fitz.Rect(100, 100, 300, 300), fill=(0.5, 0.5, 0.5))
    data = doc.tobytes()
    doc.close()
    out = fitz.open("pdf", data)
    yield out
    out.close()


@pytest.fixture
def plain_header_doc(bangla_font):
    """A book whose only chapter signal is a running header with no arrows."""
    sections = [("\u0995", 4), ("\u0996", 5), ("\u0997", 4)]   # ক, খ, গ
    pages = [PageBuilder().text(300, "cover", size=20, font="ascii"),
             PageBuilder().text(300, "preface", size=12, font="ascii")]
    for title, length in sections:
        for _ in range(length):
            page = PageBuilder()
            page.text(38, f"{BOOK_TITLE} {title}", size=10)
            page.text(300, "body text", size=10, font="ascii")
            pages.append(page)
    doc = fitz.open("pdf", build_pdf(pages, bangla=bangla_font))
    yield doc
    doc.close()
