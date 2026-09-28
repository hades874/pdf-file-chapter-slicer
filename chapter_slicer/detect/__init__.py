# -*- coding: utf-8 -*-
"""Run every detection source and reconcile them into one chapter list.

No single signal survives contact with real textbooks, so five sources run
independently and the best-supported one sets the boundaries. Weaker sources
are not discarded: they fill in chapter numbers and titles the primary source
could not see, and their agreement (or silence) becomes the confidence score
and the warnings a human should check before slicing.
"""
import statistics
from dataclasses import dataclass, field

from . import breadcrumb, contents, headers, headings, outline
from .candidate import Candidate

#: Preference between sources, best first. Directness wins: a bookmark or a
#: per-page header is observed, while a contents table is a claim about the
#: book that also depends on the page map being right.
SOURCE_ORDER = ["outline", "breadcrumb", "contents", "headings", "headers"]
_WEIGHT = {name: (len(SOURCE_ORDER) - position) * 10
           for position, name in enumerate(SOURCE_ORDER)}

#: Two candidates this far apart or closer are talking about the same chapter.
AGREEMENT_SLACK = 2
#: A chapter shorter than this is worth a second look.
SHORT_CHAPTER_PAGES = 3
#: A gap larger than this multiple of the median chapter length may hide one.
GAP_RATIO = 1.8


@dataclass
class DetectionResult:
    chapters: list = field(default_factory=list)
    front_matter: tuple = None
    warnings: list = field(default_factory=list)
    sources: dict = field(default_factory=dict)
    primary: str = None
    contents_index: int = None


def _score(candidates):
    """How much to trust a source's candidate list. 0 means unusable."""
    if len(candidates) < 2:
        return 0
    lengths = [max(1, (c.end_index or 0) - c.start_index) for c in candidates]
    fragmented = sum(1 for length in lengths if length == 1) / len(lengths)
    if fragmented > 0.4:
        return 0        # a run of one-page "chapters" is noise, not structure
    score = _WEIGHT[candidates[0].source]
    numbers = [c.chapter_no for c in candidates if c.chapter_no is not None]
    if numbers == list(range(1, len(candidates) + 1)):
        score += 5
    if statistics.median(lengths) >= SHORT_CHAPTER_PAGES:
        score += 3
    return score


def _matching(candidate, others):
    """The candidate from another source that means the same chapter."""
    for other in others:
        if abs(other.start_index - candidate.start_index) <= AGREEMENT_SLACK:
            return other
    return None


def _apply_flags(chapters, warnings):
    lengths = [c.end_index - c.start_index for c in chapters]
    median_length = statistics.median(lengths) if lengths else 0

    for chapter in chapters:
        length = chapter.end_index - chapter.start_index
        if length < SHORT_CHAPTER_PAGES:
            chapter.flags.append("short")
        if median_length and length > median_length * 2.5:
            chapter.flags.append("long")
        if chapter.confidence < 0.7:
            chapter.flags.append("low-confidence")


def _renumber(chapters, warnings):
    """Give chapters 1..N when their own numbering is missing or broken."""
    numbers = [c.chapter_no for c in chapters]
    if all(n is not None for n in numbers) and numbers == list(range(1, len(chapters) + 1)):
        return
    stated = [n for n in numbers if n is not None]
    if stated and stated != sorted(stated):
        warnings.append("chapter numbers ran out of order; renumbered sequentially")
    else:
        warnings.append("chapter numbers were not a clean 1..N run; renumbered sequentially")
    for position, chapter in enumerate(chapters, 1):
        chapter.chapter_no = position
        chapter.flags.append("renumbered")


def _warn_about_gaps(chapters, others, warnings):
    """A chapter only a weaker source saw is reported, never silently inserted."""
    if len(chapters) < 2:
        return
    median_length = statistics.median([c.end_index - c.start_index for c in chapters])
    for earlier, later in zip(chapters, chapters[1:]):
        if later.start_index - earlier.start_index <= median_length * GAP_RATIO:
            continue
        for other in others:
            low = earlier.start_index + AGREEMENT_SLACK
            high = later.start_index - AGREEMENT_SLACK
            if low < other.start_index < high:
                warnings.append(
                    "{} sees a chapter starting on page {} that the chosen "
                    "source missed".format(other.source, other.start_index + 1)
                )
                break


def run(doc, page_map, top_frac=0.08, min_pages=1):
    """Detect chapters, reconciling all sources. Returns a DetectionResult."""
    found = {
        "outline": outline.detect(doc),
        "breadcrumb": breadcrumb.detect(doc, top_frac=top_frac),
        "headings": headings.detect(doc),
        "headers": headers.detect(doc, min_pages=min_pages),
    }
    contents_candidates, contents_index = contents.detect(doc, page_map)
    found["contents"] = contents_candidates

    result = DetectionResult(
        sources={name: len(items) for name, items in found.items()},
        contents_index=contents_index,
    )

    ranked = sorted(found.items(), key=lambda item: _score(item[1]), reverse=True)
    best_name, best_candidates = ranked[0]
    if _score(best_candidates) == 0:
        return result

    result.primary = best_name
    chapters = [
        Candidate(
            start_index=c.start_index,
            end_index=c.end_index,
            chapter_no=c.chapter_no,
            title=c.title,
            source=c.source,
            confidence=c.confidence,
            evidence=c.evidence,
        )
        for c in best_candidates
    ]

    # Weaker sources fill the blanks and vouch for the boundaries.
    for name in SOURCE_ORDER:
        if name == best_name or not found[name]:
            continue
        for chapter in chapters:
            match = _matching(chapter, found[name])
            if match is None:
                continue
            if chapter.chapter_no is None and match.chapter_no is not None:
                chapter.chapter_no = match.chapter_no
                if name not in chapter.source:
                    chapter.source = chapter.source + "+" + name
            if not chapter.title and match.title:
                chapter.title = match.title
            chapter.confidence = min(0.99, chapter.confidence + 0.04)

    chapters.sort(key=lambda c: c.start_index)
    for position, chapter in enumerate(chapters):
        chapter.end_index = (chapters[position + 1].start_index
                             if position + 1 < len(chapters) else doc.page_count)

    leftovers = [c for name, items in found.items() if name != best_name for c in items]
    _warn_about_gaps(chapters, leftovers, result.warnings)
    _renumber(chapters, result.warnings)
    _apply_flags(chapters, result.warnings)

    result.chapters = chapters
    if chapters and chapters[0].start_index > 0:
        result.front_matter = (0, chapters[0].start_index)
    return result
