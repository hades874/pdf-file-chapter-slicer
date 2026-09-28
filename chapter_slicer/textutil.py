# -*- coding: utf-8 -*-
"""Text normalisation shared by every detector.

Two traps, both confirmed against a real 10 Minute School Masterbook:

1. Bengali nukta characters are Unicode composition exclusions, so the same word
   can arrive as precomposed য় (U+09DF) or as য + nukta (U+09AF U+09BC). Raw
   string comparison between the two fails and detection silently returns
   nothing. Everything must go through `normalize` first -- patterns included.
2. Clipping a band off a page and reading it as one blob mixes body text into
   the header. Detectors must work on lines, which is why `band_lines` groups
   spans by line rather than returning raw clip text.
"""
import re
import unicodedata

BANGLA_DIGITS = "\u09e6\u09e7\u09e8\u09e9\u09ea\u09eb\u09ec\u09ed\u09ee\u09ef"
_DIGIT_TRANSLATION = str.maketrans(BANGLA_DIGITS, "0123456789")
_ZERO_WIDTH = dict.fromkeys(map(ord, "\u200b\u200c\u200d\ufeff"), None)

#: Breadcrumb separators seen in the wild.
ARROWS = "\u25b6\u25ba\u27a4\u27a3\u2192\u00bb>"

_ANY_DIGIT = f"[0-9{BANGLA_DIGITS}]"


def normalize(text):
    """NFC-normalise, drop zero-width characters, collapse whitespace."""
    if not text:
        return ""
    text = unicodedata.normalize("NFC", text).translate(_ZERO_WIDTH)
    return re.sub(r"\s+", " ", text).strip()


def ascii_digits(text):
    """Map Bangla numerals onto ASCII ones, leaving everything else alone."""
    return (text or "").translate(_DIGIT_TRANSLATION)


def parse_int(text):
    """First integer in `text`, written in either numeral system, else None."""
    match = re.search(r"\d+", ascii_digits(text or ""))
    return int(match.group()) if match else None


def band_lines(page, top_frac=None, bottom_frac=None):
    """Lines of text in a horizontal band of `page`.

    Spans are joined per line so a detector never sees the header and a stray
    body line welded into one string. Pass `top_frac` for a band measured from
    the top of the page, `bottom_frac` for one measured from the bottom.
    """
    import pymupdf as fitz

    rect = page.rect
    if top_frac is not None:
        clip = fitz.Rect(rect.x0, rect.y0, rect.x1, rect.y0 + rect.height * top_frac)
    elif bottom_frac is not None:
        clip = fitz.Rect(rect.x0, rect.y1 - rect.height * bottom_frac, rect.x1, rect.y1)
    else:
        clip = rect

    lines = []
    for block in page.get_text("dict", clip=clip).get("blocks", []):
        for line in block.get("lines", []):
            text = normalize("".join(span["text"] for span in line.get("spans", [])))
            if text:
                lines.append(text)
    return lines


def split_breadcrumb(line):
    """Split a breadcrumb line on any arrow, returning normalised segments."""
    parts = re.split(f"[{re.escape(ARROWS)}]", line)
    return [normalize(p) for p in parts]


def has_arrow(line):
    return any(arrow in line for arrow in ARROWS)
