# -*- coding: utf-8 -*-
"""Output filenames: grade-subject-chNN-year, e.g. hsc-mkt1-ch01-2026."""
import re

from .subjects import validate as validate_subject

DEFAULT_TEMPLATE = "{grade}-{subject}-ch{chapter:02d}-{year}"

_SAFE_GRADE = re.compile(r"^[a-z0-9]+$")


def validate_grade(grade):
    candidate = (grade or "").strip().lower()
    if not _SAFE_GRADE.match(candidate):
        raise ValueError(
            f"invalid grade {grade!r}: use letters and digits only, e.g. hsc, ssc, class9"
        )
    return candidate


def validate_year(year):
    """Exam/session year, four digits."""
    try:
        value = int(year)
    except (TypeError, ValueError):
        raise ValueError(f"invalid year {year!r}: expected a 4-digit number") from None
    if not 1000 <= value <= 9999:
        raise ValueError(f"invalid year {year!r}: expected 4 digits, e.g. 2026")
    return value


def validate_chapter(chapter):
    try:
        value = int(chapter)
    except (TypeError, ValueError):
        raise ValueError(f"invalid chapter number {chapter!r}") from None
    if value < 1:
        raise ValueError(f"invalid chapter number {chapter!r}: must be 1 or greater")
    return value


def build_name(grade, subject, chapter, year, template=DEFAULT_TEMPLATE):
    """Build the stem of a chapter filename (no extension)."""
    return template.format(
        grade=validate_grade(grade),
        subject=validate_subject(subject),
        chapter=validate_chapter(chapter),
        year=validate_year(year),
    )
