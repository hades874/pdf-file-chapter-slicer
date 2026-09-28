# -*- coding: utf-8 -*-
import json

import pytest

from chapter_slicer import detect, pagemap, plan


@pytest.fixture
def built_plan(breadcrumb_doc, tmp_path):
    source = tmp_path / "book.pdf"
    source.write_bytes(breadcrumb_doc.tobytes())
    mapping = pagemap.detect(breadcrumb_doc)
    result = detect.run(breadcrumb_doc, mapping)
    return plan.build(source, breadcrumb_doc, result, mapping,
                      grade="hsc", subject="mkt1", year=2026)


def test_names_every_chapter_with_the_agreed_schema(built_plan):
    names = [c["name"] for c in built_plan["chapters"]]
    assert names == ["hsc-mkt1-ch01-2026", "hsc-mkt1-ch02-2026",
                     "hsc-mkt1-ch03-2026", "hsc-mkt1-ch04-2026"]


def test_records_both_page_systems(built_plan):
    first = built_plan["chapters"][0]
    assert (first["start_index"], first["end_index"]) == (2, 6)
    assert (first["start_printed"], first["end_printed"]) == (3, 6)


def test_records_the_source_pdf_hash(built_plan):
    assert len(built_plan["pdf"]["sha256"]) == 64


def test_records_front_matter_without_emitting_it(built_plan):
    assert built_plan["front_matter"] == {"start_index": 0, "end_index": 2}
    assert all(c["start_index"] >= 2 for c in built_plan["chapters"])


def test_survives_a_json_round_trip(built_plan, tmp_path):
    path = tmp_path / "plan.json"
    plan.save(built_plan, path)
    assert plan.load(path) == built_plan


def test_is_written_as_readable_utf8_json(built_plan, tmp_path):
    """A human edits this file, so Bangla titles must stay readable."""
    path = tmp_path / "plan.json"
    plan.save(built_plan, path)
    text = path.read_text(encoding="utf-8")
    assert "\u0995" in text
    json.loads(text)


def test_validate_accepts_a_freshly_built_plan(built_plan):
    plan.validate(built_plan)


def test_validate_rejects_overlapping_chapters(built_plan):
    built_plan["chapters"][1]["start_index"] = 3
    with pytest.raises(plan.InvalidPlan, match="overlap"):
        plan.validate(built_plan)


def test_validate_rejects_a_backwards_span(built_plan):
    built_plan["chapters"][0]["end_index"] = 1
    with pytest.raises(plan.InvalidPlan):
        plan.validate(built_plan)


def test_validate_rejects_a_page_beyond_the_pdf(built_plan):
    built_plan["chapters"][-1]["end_index"] = 9999
    with pytest.raises(plan.InvalidPlan, match="beyond"):
        plan.validate(built_plan)


def test_validate_rejects_duplicate_output_names(built_plan):
    built_plan["chapters"][1]["name"] = built_plan["chapters"][0]["name"]
    with pytest.raises(plan.InvalidPlan, match="hsc-mkt1-ch01-2026"):
        plan.validate(built_plan)


def test_validate_rejects_an_empty_chapter_list(built_plan):
    built_plan["chapters"] = []
    with pytest.raises(plan.InvalidPlan):
        plan.validate(built_plan)


def test_validate_names_the_offending_chapter(built_plan):
    """An edited plan must say which entry is wrong, not just that one is."""
    built_plan["chapters"][2]["start_index"] = 1
    with pytest.raises(plan.InvalidPlan, match="hsc-mkt1-ch03-2026"):
        plan.validate(built_plan)
