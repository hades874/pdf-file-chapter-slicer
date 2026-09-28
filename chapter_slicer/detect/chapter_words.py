# -*- coding: utf-8 -*-
"""Chapter-heading vocabulary, shared by the text-based detectors.

Every pattern is NFC-normalised at import time. Skipping that step makes
অধ্যায় written with precomposed য় (U+09DF) fail to match the same word typed
as য + nukta, which silently yields zero chapters.
"""
import re

from .. import textutil

ADHYAY = textutil.normalize("\u0985\u09a7\u09cd\u09af\u09be\u09df")     # অধ্যায়
PORICHCHED = textutil.normalize("\u09aa\u09b0\u09bf\u099a\u09cd\u099b\u09c7\u09a6")  # পরিচ্ছেদ

#: Bangla ordinal words, প্রথম (1st) through পঞ্চদশ (15th).
ORDINALS = {
    "\u09aa\u09cd\u09b0\u09a5\u09ae": 1,            # প্রথম
    "\u09a6\u09cd\u09ac\u09bf\u09a4\u09c0\u09af\u09bc": 2,   # দ্বিতীয়
    "\u09a4\u09c3\u09a4\u09c0\u09af\u09bc": 3,      # তৃতীয়
    "\u099a\u09a4\u09c1\u09b0\u09cd\u09a5": 4,      # চতুর্থ
    "\u09aa\u099e\u09cd\u099a\u09ae": 5,            # পঞ্চম
    "\u09b7\u09b7\u09cd\u09a0": 6,                  # ষষ্ঠ
    "\u09b8\u09aa\u09cd\u09a4\u09ae": 7,            # সপ্তম
    "\u0985\u09b7\u09cd\u099f\u09ae": 8,            # অষ্টম
    "\u09a8\u09ac\u09ae": 9,                        # নবম
    "\u09a6\u09b6\u09ae": 10,                       # দশম
    "\u098f\u0995\u09be\u09a6\u09b6": 11,           # একাদশ
    "\u09a6\u09cd\u09ac\u09be\u09a6\u09b6": 12,     # দ্বাদশ
    "\u09a4\u09cd\u09b0\u09af\u09bc\u09cb\u09a6\u09b6": 13,  # ত্রয়োদশ
    "\u099a\u09a4\u09c1\u09b0\u09cd\u09a6\u09b6": 14,        # চতুর্দশ
    "\u09aa\u099e\u09cd\u099a\u09a6\u09b6": 15,     # পঞ্চদশ
}
ORDINALS = {textutil.normalize(word): value for word, value in ORDINALS.items()}

_DIGITS = f"[0-9{textutil.BANGLA_DIGITS}]+"
_BN_WORD = f"(?:{ADHYAY}|{PORICHCHED})"
_ORDINAL_ALT = "|".join(re.escape(word) for word in ORDINALS)

#: "অধ্যায় ০১" / "পরিচ্ছেদ ৩" / "Chapter 7" / "CHAPTER 7"
NUMBER_AFTER = re.compile(rf"(?:{_BN_WORD}|[Cc][Hh][Aa][Pp][Tt][Ee][Rr])\s*[:\-.]?\s*({_DIGITS})")
#: "৩য় অধ্যায়" -- the number leads
NUMBER_BEFORE = re.compile(rf"({_DIGITS})\s*\S{{0,3}}?\s*{_BN_WORD}")
#: "প্রথম অধ্যায়" -- an ordinal word leads
ORDINAL_BEFORE = re.compile(rf"({_ORDINAL_ALT})\s+{_BN_WORD}")
#: Roman numerals, English books only: "Chapter IV"
ROMAN_AFTER = re.compile(r"[Cc][Hh][Aa][Pp][Tt][Ee][Rr]\s+([IVXLivxl]+)\b")

_ROMAN_VALUES = {"i": 1, "v": 5, "x": 10, "l": 50}


def _roman_to_int(text):
    total, previous = 0, 0
    for char in reversed(text.lower()):
        value = _ROMAN_VALUES.get(char)
        if value is None:
            return None
        total = total - value if value < previous else total + value
        previous = max(previous, value)
    return total or None


def chapter_number(text):
    """Chapter number stated in `text`, or None.

    `text` must already be normalised; patterns here are.
    """
    if not text:
        return None
    for pattern in (NUMBER_AFTER, NUMBER_BEFORE):
        match = pattern.search(text)
        if match:
            return textutil.parse_int(match.group(1))
    match = ORDINAL_BEFORE.search(text)
    if match:
        return ORDINALS[match.group(1)]
    match = ROMAN_AFTER.search(text)
    if match:
        return _roman_to_int(match.group(1))
    return None


def mentions_chapter(text):
    """True when `text` refers to a chapter at all, numbered or not."""
    return chapter_number(text) is not None or ADHYAY in (text or "")


def all_chapter_numbers(text):
    """Every distinct chapter number mentioned -- used to spot listing pages."""
    found = set()
    for pattern in (NUMBER_AFTER, NUMBER_BEFORE):
        for match in pattern.finditer(text or ""):
            value = textutil.parse_int(match.group(1))
            if value is not None:
                found.add(value)
    for match in ORDINAL_BEFORE.finditer(text or ""):
        found.add(ORDINALS[match.group(1)])
    return found
