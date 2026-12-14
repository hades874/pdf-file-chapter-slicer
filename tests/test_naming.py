# -*- coding: utf-8 -*-
import pytest

from chapter_slicer import naming


def test_builds_the_agreed_schema():
    assert naming.build_name("hsc", "mkt1", 1, 2026) == "hsc-mkt1-ch01-2026"


def test_pads_chapter_number_to_two_digits():
    assert naming.build_name("hsc", "mkt1", 12, 2026) == "hsc-mkt1-ch12-2026"


def test_does_not_truncate_chapters_past_ninety_nine():
    assert naming.build_name("ssc", "phy1", 100, 2025) == "ssc-phy1-ch100-2025"


def test_accepts_a_custom_template():
    name = naming.build_name("hsc", "mkt1", 3, 2026,
                             template="{grade}_{subject}_ch{chapter:02d}_{year}")
    assert name == "hsc_mkt1_ch03_2026"


def test_lowercases_the_grade():
    assert naming.build_name("HSC", "mkt1", 1, 2026) == "hsc-mkt1-ch01-2026"


def test_rejects_an_unknown_subject():
    from chapter_slicer.subjects import UnknownSubject
    with pytest.raises(UnknownSubject):
        naming.build_name("hsc", "phys1", 1, 2026)


@pytest.mark.parametrize("year", [999, 26, 20260, "twenty"])
def test_rejects_a_year_that_is_not_four_digits(year):
    with pytest.raises(ValueError):
        naming.build_name("hsc", "mkt1", 1, year)


def test_rejects_a_grade_with_unsafe_characters():
    with pytest.raises(ValueError):
        naming.build_name("hsc/../x", "mkt1", 1, 2026)


def test_rejects_a_non_positive_chapter_number():
    with pytest.raises(ValueError):
        naming.build_name("hsc", "mkt1", 0, 2026)


def test_edition_follows_the_subject():
    assert naming.build_name("ssc", "phy", 1, 2027, edition="mb") == "ssc-phy-mb-ch01-2027"


def test_no_edition_leaves_the_name_unchanged():
    assert naming.build_name("ssc", "phy", 1, 2027, edition=None) == "ssc-phy-ch01-2027"


def test_edition_must_be_filename_safe():
    with pytest.raises(ValueError):
        naming.validate_edition("m b/")
