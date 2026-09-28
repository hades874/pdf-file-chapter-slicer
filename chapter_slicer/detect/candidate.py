# -*- coding: utf-8 -*-
"""The one shape every detector returns."""
from dataclasses import dataclass, field


@dataclass
class Candidate:
    """A possible chapter start, as seen by one detection source."""

    start_index: int            # 0-based PDF page where the chapter begins
    chapter_no: int = None      # parsed number, when the source knows one
    title: str = None
    source: str = ""
    confidence: float = 0.5
    evidence: str = ""          # the text that triggered this candidate
    end_index: int = None       # exclusive; only sources that know spans set it
    flags: list = field(default_factory=list)   # things a human should check
