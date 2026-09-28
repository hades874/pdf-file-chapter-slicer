# -*- coding: utf-8 -*-
"""Map the book's printed page numbers onto PDF page indices.

A textbook's printed page 1 is rarely the PDF's first page, so a chapter's
"pages 9-40" and its PDF page range are different things. Both belong in the
manifest.

Detection deliberately avoids assuming the offset is small: every standalone
number found in a page's footer votes for an offset, and the global mode wins.
Numbers that bleed in from body text vote for a *different* offset on every
page, so they never accumulate, while the true page number votes for the same
offset on every page.
"""
import re
from dataclasses import dataclass, field

from . import textutil

#: A run of pages must be at least this long to count as its own segment.
MIN_SEGMENT_PAGES = 3
_STANDALONE_NUMBER = re.compile(r"(?<!\d)(\d{1,4})(?!\d)")


@dataclass
class PageMap:
    """Printed-page lookup for one document."""

    source: str                      # labels | detected-footer | manual | none
    confidence: float = 0.0
    segments: list = field(default_factory=list)   # {from_index, to_index, offset}
    labels: list = field(default_factory=list)

    def printed_for(self, index):
        """Printed page for a 0-based PDF index, or None if unknown."""
        if self.source == "labels":
            if 0 <= index < len(self.labels):
                label = self.labels[index]
                if not label:
                    return None
                return int(label) if label.isdigit() else label
            return None

        for segment in self.segments:
            if segment["from_index"] <= index <= segment["to_index"]:
                printed = index + 1 - segment["offset"]
                return printed if printed >= 1 else None
        return None

    def index_for_printed(self, printed):
        """0-based PDF index of a printed page, or None if it is not in the book."""
        if self.source == "labels":
            target = str(printed)
            for index, label in enumerate(self.labels):
                if label == target:
                    return index
            return None

        for segment in self.segments:
            index = int(printed) + segment["offset"] - 1
            if segment["from_index"] <= index <= segment["to_index"]:
                return index
        return None

    def to_dict(self):
        return {
            "source": self.source,
            "confidence": round(self.confidence, 4),
            "segments": self.segments,
            "labels": self.labels if self.source == "labels" else [],
        }

    @classmethod
    def from_dict(cls, data):
        return cls(
            source=data.get("source", "none"),
            confidence=data.get("confidence", 0.0),
            segments=data.get("segments", []),
            labels=data.get("labels", []),
        )


def _numbers_in_band(page, bottom_frac, top_frac):
    """Standalone integers in the footer band, falling back to the header band."""
    for kwargs in ({"bottom_frac": bottom_frac}, {"top_frac": top_frac}):
        found = set()
        for line in textutil.band_lines(page, **kwargs):
            for match in _STANDALONE_NUMBER.finditer(textutil.ascii_digits(line)):
                value = int(match.group(1))
                if 1 <= value <= 2000:
                    found.add(value)
        if found:
            return found
    return set()


def _segments_from_offsets(per_page):
    """Group a per-page offset list into contiguous segments."""
    segments = []
    for index, offset in enumerate(per_page):
        if offset is None:
            continue
        if segments and segments[-1]["offset"] == offset and segments[-1]["to_index"] == index - 1:
            segments[-1]["to_index"] = index
        else:
            segments.append({"from_index": index, "to_index": index, "offset": offset})

    if len(segments) <= 1:
        return segments

    # Runs too short to be real are noise: absorb them into the preceding
    # segment, or drop them when they lead the book. A contents page listing
    # page ranges is the common case -- it votes for a nonsense offset and has
    # nothing before it to merge into.
    merged = []
    for segment in segments:
        length = segment["to_index"] - segment["from_index"] + 1
        if length >= MIN_SEGMENT_PAGES:
            merged.append(segment)
        elif merged:
            merged[-1]["to_index"] = segment["to_index"]
    return merged or segments


def detect(doc, override_offset=None, bottom_frac=0.08, top_frac=0.08):
    """Best-source-wins page map: manual > embedded labels > detected footers."""
    if override_offset is not None:
        return PageMap(
            source="manual",
            confidence=1.0,
            segments=[{"from_index": 0, "to_index": doc.page_count - 1,
                       "offset": int(override_offset)}],
        )

    if doc.get_page_labels():
        labels = [doc[i].get_label() or "" for i in range(doc.page_count)]
        if any(labels):
            return PageMap(source="labels", confidence=1.0, labels=labels)

    candidates = [_numbers_in_band(doc[i], bottom_frac, top_frac)
                  for i in range(doc.page_count)]

    votes = {}
    for index, numbers in enumerate(candidates):
        for number in numbers:
            votes[index + 1 - number] = votes.get(index + 1 - number, 0) + 1
    if not votes:
        return PageMap(source="none")

    # Each page keeps whichever of its candidate offsets is best supported overall.
    per_page = []
    for index, numbers in enumerate(candidates):
        offsets = [index + 1 - number for number in numbers]
        per_page.append(max(offsets, key=lambda o: votes[o]) if offsets else None)

    voters = sum(1 for offset in per_page if offset is not None)
    best = max(votes.values())
    return PageMap(
        source="detected-footer",
        confidence=best / voters if voters else 0.0,
        segments=_segments_from_offsets(per_page),
    )
