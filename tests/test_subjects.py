# -*- coding: utf-8 -*-
import pytest

from chapter_slicer import subjects


def test_registry_contains_the_marketing_paper_code():
    assert "mkt1" in subjects.load_registry()


def test_registry_entries_have_human_readable_names():
    assert subjects.load_registry()["phy1"]


def test_validate_accepts_a_known_code():
    assert subjects.validate("mkt1") == "mkt1"


def test_validate_is_case_insensitive():
    assert subjects.validate("MKT1") == "mkt1"


def test_validate_suggests_the_closest_code_for_a_typo():
    with pytest.raises(subjects.UnknownSubject) as excinfo:
        subjects.validate("phys1")
    assert "phy1" in str(excinfo.value)


def test_validate_rejects_nonsense_without_inventing_a_suggestion():
    with pytest.raises(subjects.UnknownSubject) as excinfo:
        subjects.validate("zzzzzz")
    assert "zzzzzz" in str(excinfo.value)
