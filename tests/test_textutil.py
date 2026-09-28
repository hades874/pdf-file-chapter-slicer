# -*- coding: utf-8 -*-
"""Text normalisation: the two encoding traps confirmed against the real PDF."""
import pytest

from chapter_slicer import textutil as tu

# অধ্যায় as the real PDF spells it: precomposed য় (U+09DF)
ADHYAY_PRECOMPOSED = "\u0985\u09a7\u09cd\u09af\u09be\u09df"
# অধ্যায় as a human usually types it: য + nukta
ADHYAY_DECOMPOSED = "\u0985\u09a7\u09cd\u09af\u09be\u09af\u09bc"


def test_normalize_makes_both_spellings_of_adhyay_equal():
    """Trap 1: these differ as raw strings; unnormalised matching finds 0 chapters."""
    assert ADHYAY_PRECOMPOSED != ADHYAY_DECOMPOSED
    assert tu.normalize(ADHYAY_PRECOMPOSED) == tu.normalize(ADHYAY_DECOMPOSED)


def test_normalize_strips_zero_width_characters():
    assert tu.normalize("a\u200bb\u200c\u200dc\ufeff") == "abc"


def test_normalize_collapses_whitespace_and_trims():
    assert tu.normalize("  a \n\t b  ") == "a b"


def test_ascii_digits_translates_bangla_numerals():
    bangla = "০১২৩৪৫৬৭৮৯"
    assert tu.ascii_digits(bangla) == "0123456789"


def test_ascii_digits_leaves_ascii_untouched():
    assert tu.ascii_digits("chapter 07") == "chapter 07"


def test_parse_int_reads_bangla_numerals():
    assert tu.parse_int("\u09e6\u09e7") == 1
    assert tu.parse_int("\u09e7\u09e8") == 12


def test_parse_int_reads_ascii_numerals():
    assert tu.parse_int("07") == 7


def test_parse_int_returns_none_for_no_digits():
    assert tu.parse_int("\u0985\u09a7\u09cd\u09af\u09be\u09df") is None


# --- trap 2: band text is not header text -----------------------------------

def test_band_lines_keeps_header_and_body_as_separate_lines(breadcrumb_doc):
    """A body line inside the header band must not be welded onto the header."""
    page = breadcrumb_doc[2]  # first chapter page
    lines = tu.band_lines(page, top_frac=0.10)

    arrowed = [line for line in lines if tu.has_arrow(line)]
    assert len(arrowed) == 1, f"expected exactly one breadcrumb line, got {lines}"
    assert "\u09a6\u09c7\u0996\u09cb" not in arrowed[0]  # দেখো, the body word


def test_split_breadcrumb_yields_chapter_key_as_second_segment(breadcrumb_doc):
    page = breadcrumb_doc[2]
    line = next(l for l in tu.band_lines(page, top_frac=0.10) if tu.has_arrow(l))

    segments = tu.split_breadcrumb(line)

    assert len(segments) == 3
    assert segments[1] == tu.normalize("\u0985\u09a7\u09cd\u09af\u09be\u09df \u09e6\u09e7")


def test_band_lines_reads_footer_page_number(breadcrumb_doc):
    page = breadcrumb_doc[2]  # printed page 3
    lines = tu.band_lines(page, bottom_frac=0.08)
    assert "3" in lines
