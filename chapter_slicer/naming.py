# -*- coding: utf-8 -*-
"""Output filenames: grade-subject-chNN-year, e.g. hsc-mkt1-ch01-2026.

An optional edition tag (e.g. ``mb`` for 10MS MasterBooks) follows the subject:
ssc-phy-mb-ch01-2027.
"""
import re

from .subjects import validate as validate_subject

DEFAULT_TEMPLATE = "{grade}-{subject}-ch{chapter:02d}-{year}"
EDITION_TEMPLATE = "{grade}-{subject}-{edition}-ch{chapter:02d}-{year}"

_SAFE_GRADE = re.compile(r"^[a-z0-9]+$")


def validate_grade(grade):
    candidate = (grade or "").strip().lower()
    if not _SAFE_GRADE.match(candidate):
        raise ValueError(
            f"invalid grade {grade!r}: use letters and digits only, e.g. hsc, ssc, class9"
        )
    return candidate


def validate_edition(edition):
    """Edition tag such as ``mb``; empty means none."""
    candidate = (edition or "").strip().lower()
    if candidate in ("", "none"):
        return None
    if not _SAFE_GRADE.match(candidate):
        raise ValueError(f"invalid edition {edition!r}: use letters and digits only, e.g. mb")
    return candidate


def book_stem(grade, subject, year, edition=None):
    """Prefix shared by the plan, output folder and manifest: ssc-phy-mb-2027."""
    parts = [grade, subject] + ([edition] if edition else []) + [str(year)]
    return "-".join(parts)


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


def build_name(grade, subject, chapter, year, template=DEFAULT_TEMPLATE, edition=None):
    """Build the stem of a chapter filename (no extension).

    With an edition and the default template, the edition template is used; a
    custom template may place ``{edition}`` itself.
    """
    edition = validate_edition(edition)
    if edition and template == DEFAULT_TEMPLATE:
        template = EDITION_TEMPLATE
    return template.format(
        edition=edition or "",
        grade=validate_grade(grade),
        subject=validate_subject(subject),
        chapter=validate_chapter(chapter),
        year=validate_year(year),
    )
