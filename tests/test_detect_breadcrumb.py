# -*- coding: utf-8 -*-
from chapter_slicer.detect import breadcrumb
from tests.conftest import ADHYAY, bn_digits


def test_finds_one_candidate_per_breadcrumb_run(breadcrumb_doc):
    candidates = breadcrumb.detect(breadcrumb_doc)
    assert len(candidates) == 4


def test_candidates_start_where_each_section_starts(breadcrumb_doc):
    starts = [c.start_index for c in breadcrumb.detect(breadcrumb_doc)]
    assert starts == [2, 6, 10, 14]


def test_parses_the_chapter_number_from_the_breadcrumb(breadcrumb_doc):
    numbers = [c.chapter_no for c in breadcrumb.detect(breadcrumb_doc)]
    assert numbers[:3] == [1, 2, 3]


def test_a_named_section_yields_no_number(breadcrumb_doc):
    """Board-solutions and model-test sections carry a name, not অধ্যায় NN."""
    assert breadcrumb.detect(breadcrumb_doc)[3].chapter_no is None


def test_captures_the_chapter_title_from_the_last_segment(breadcrumb_doc):
    titles = [c.title for c in breadcrumb.detect(breadcrumb_doc)]
    assert titles[0] == "\u0995"      # ক
    assert titles[1] == "\u0996"      # খ


def test_front_matter_yields_no_candidate(breadcrumb_doc):
    """Cover and contents page have no breadcrumb."""
    assert all(c.start_index >= 2 for c in breadcrumb.detect(breadcrumb_doc))


def test_reports_its_source(breadcrumb_doc):
    assert {c.source for c in breadcrumb.detect(breadcrumb_doc)} == {"breadcrumb"}


def test_body_text_in_the_header_band_does_not_split_a_run(breadcrumb_doc):
    """Trap 2 at detector level: every fixture page has a body line in the band."""
    runs = breadcrumb.detect(breadcrumb_doc)
    assert len(runs) == 4, "band text leaking into the breadcrumb would explode this"


def test_a_two_segment_breadcrumb_uses_its_name_as_the_title(breadcrumb_doc):
    """A named section prints `<book> ▶ <name>` with no third segment.

    Without a fallback its title comes out empty, which is how chapters 11 and
    12 of the real book lost their names.
    """
    named = breadcrumb.detect(breadcrumb_doc)[3]
    assert named.title == "\u09ae\u09a1\u09c7\u09b2"   # মডেল
