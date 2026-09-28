# -*- coding: utf-8 -*-
import csv

import pymupdf as fitz
import pytest

from chapter_slicer import detect, pagemap, plan, slicer


@pytest.fixture
def plan_on_disk(breadcrumb_doc, tmp_path):
    source = tmp_path / "book.pdf"
    source.write_bytes(breadcrumb_doc.tobytes())
    doc = fitz.open(source)
    mapping = pagemap.detect(doc)
    built = plan.build(source, doc, detect.run(doc, mapping), mapping,
                       grade="hsc", subject="mkt1", year=2026)
    doc.close()
    return built, tmp_path


def test_writes_one_pdf_per_chapter(plan_on_disk):
    built, tmp_path = plan_on_disk
    out_dir = tmp_path / "out"
    written = slicer.slice_pdf(built, out_dir=out_dir)
    assert len(written) == 4


def test_uses_the_agreed_filenames(plan_on_disk):
    built, tmp_path = plan_on_disk
    written = slicer.slice_pdf(built, out_dir=tmp_path / "out")
    assert [p.name for p in written] == [
        "hsc-mkt1-ch01-2026.pdf", "hsc-mkt1-ch02-2026.pdf",
        "hsc-mkt1-ch03-2026.pdf", "hsc-mkt1-ch04-2026.pdf"]


def test_each_file_has_exactly_the_pages_of_its_span(plan_on_disk):
    built, tmp_path = plan_on_disk
    written = slicer.slice_pdf(built, out_dir=tmp_path / "out")
    for chapter, path in zip(built["chapters"], written):
        with fitz.open(path) as chunk:
            assert chunk.page_count == chapter["end_index"] - chapter["start_index"]


def test_slices_carry_the_right_content(plan_on_disk):
    """First page of chapter 2 must be the source's page at its start_index."""
    built, tmp_path = plan_on_disk
    written = slicer.slice_pdf(built, out_dir=tmp_path / "out")
    with fitz.open(built["pdf"]["path"]) as source, fitz.open(written[1]) as chunk:
        expected = source[built["chapters"][1]["start_index"]].get_text()
        assert chunk[0].get_text() == expected


def test_writes_a_manifest_with_both_page_systems(plan_on_disk):
    built, tmp_path = plan_on_disk
    slicer.slice_pdf(built, out_dir=tmp_path / "out")
    manifest = tmp_path / "out" / "hsc-mkt1-2026-manifest.csv"
    rows = list(csv.DictReader(manifest.read_text(encoding="utf-8-sig").splitlines()))
    assert len(rows) == 4
    assert rows[0]["file"] == "hsc-mkt1-ch01-2026.pdf"
    assert rows[0]["start_printed"] == "3"
    assert rows[0]["start_pdf_page"] == "3"


def test_refuses_a_plan_whose_pdf_has_changed(plan_on_disk):
    built, tmp_path = plan_on_disk
    built["pdf"]["sha256"] = "0" * 64
    with pytest.raises(slicer.StalePlan):
        slicer.slice_pdf(built, out_dir=tmp_path / "out")


def test_force_overrides_the_hash_check(plan_on_disk):
    built, tmp_path = plan_on_disk
    built["pdf"]["sha256"] = "0" * 64
    assert slicer.slice_pdf(built, out_dir=tmp_path / "out", force=True)


def test_rejects_an_invalid_plan_before_writing_anything(plan_on_disk):
    built, tmp_path = plan_on_disk
    built["chapters"][1]["start_index"] = 0        # overlaps chapter 1
    out_dir = tmp_path / "out"
    with pytest.raises(plan.InvalidPlan):
        slicer.slice_pdf(built, out_dir=out_dir)
    assert not out_dir.exists() or not list(out_dir.glob("*.pdf"))


def test_default_output_directory_is_named_for_the_book(plan_on_disk, tmp_path, monkeypatch):
    built, _ = plan_on_disk
    monkeypatch.chdir(tmp_path)
    written = slicer.slice_pdf(built)
    assert written[0].parent.name == "hsc-mkt1-2026"
