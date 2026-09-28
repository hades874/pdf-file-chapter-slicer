# -*- coding: utf-8 -*-
import json

import pymupdf as fitz
import pytest

from chapter_slicer import cli, plan
from tests.conftest import PageBuilder, build_pdf


@pytest.fixture
def book_path(breadcrumb_doc, tmp_path):
    path = tmp_path / "book.pdf"
    path.write_bytes(breadcrumb_doc.tobytes())
    return path


def test_subjects_command_lists_the_registry(capsys):
    assert cli.main(["subjects"]) == 0
    assert "mkt1" in capsys.readouterr().out


def test_plan_writes_a_plan_file(book_path, tmp_path):
    out = tmp_path / "plan.json"
    code = cli.main(["plan", str(book_path), "--grade", "hsc",
                     "--subject", "mkt1", "--year", "2026", "--out", str(out)])
    assert code == 0
    assert json.loads(out.read_text(encoding="utf-8"))["chapters"]


def test_plan_prints_a_review_table(book_path, tmp_path, capsys):
    cli.main(["plan", str(book_path), "--grade", "hsc", "--subject", "mkt1",
              "--year", "2026", "--out", str(tmp_path / "plan.json")])
    out = capsys.readouterr().out
    assert "hsc-mkt1-ch01-2026" in out
    assert "printed" in out.lower()


def test_plan_rejects_an_unknown_subject(book_path, tmp_path, capsys):
    code = cli.main(["plan", str(book_path), "--grade", "hsc", "--subject", "phys1",
                     "--year", "2026", "--out", str(tmp_path / "plan.json")])
    assert code != 0
    assert "phy1" in capsys.readouterr().err


def test_plan_refuses_a_scanned_pdf(image_only_doc, tmp_path, capsys):
    path = tmp_path / "scan.pdf"
    path.write_bytes(image_only_doc.tobytes())
    code = cli.main(["plan", str(path), "--grade", "hsc", "--subject", "mkt1",
                     "--year", "2026", "--out", str(tmp_path / "plan.json")])
    assert code != 0
    assert "text layer" in capsys.readouterr().err


def test_plan_explains_itself_when_it_finds_no_chapters(tmp_path, capsys):
    """No plan is written, and the diagnostics say what each source saw."""
    pages = [PageBuilder().text(300, "just body text", size=10, font="ascii")
             for _ in range(8)]
    path = tmp_path / "flat.pdf"
    path.write_bytes(build_pdf(pages))
    out = tmp_path / "plan.json"

    code = cli.main(["plan", str(path), "--grade", "hsc", "--subject", "mkt1",
                     "--year", "2026", "--out", str(out)])

    assert code != 0
    assert not out.exists()
    captured = capsys.readouterr()
    assert "breadcrumb" in (captured.out + captured.err)


def test_slice_writes_the_chapter_files(book_path, tmp_path):
    plan_path = tmp_path / "plan.json"
    cli.main(["plan", str(book_path), "--grade", "hsc", "--subject", "mkt1",
              "--year", "2026", "--out", str(plan_path)])
    out_dir = tmp_path / "out"

    assert cli.main(["slice", str(plan_path), "--out-dir", str(out_dir)]) == 0
    assert (out_dir / "hsc-mkt1-ch01-2026.pdf").is_file()


def test_slice_honours_a_hand_edited_boundary(book_path, tmp_path):
    """The whole point of the two-step flow."""
    plan_path = tmp_path / "plan.json"
    cli.main(["plan", str(book_path), "--grade", "hsc", "--subject", "mkt1",
              "--year", "2026", "--out", str(plan_path)])
    data = plan.load(plan_path)
    data["chapters"][0]["end_index"] = 5
    data["chapters"][1]["start_index"] = 5
    plan.save(data, plan_path)
    out_dir = tmp_path / "out"

    cli.main(["slice", str(plan_path), "--out-dir", str(out_dir)])

    with fitz.open(out_dir / "hsc-mkt1-ch01-2026.pdf") as chunk:
        assert chunk.page_count == 3


def test_slice_reports_an_invalid_plan_instead_of_crashing(book_path, tmp_path, capsys):
    plan_path = tmp_path / "plan.json"
    cli.main(["plan", str(book_path), "--grade", "hsc", "--subject", "mkt1",
              "--year", "2026", "--out", str(plan_path)])
    data = plan.load(plan_path)
    data["chapters"][1]["start_index"] = 0
    plan.save(data, plan_path)

    code = cli.main(["slice", str(plan_path), "--out-dir", str(tmp_path / "out")])

    assert code != 0
    assert "overlap" in capsys.readouterr().err


def test_page_offset_flag_overrides_detection(book_path, tmp_path):
    out = tmp_path / "plan.json"
    cli.main(["plan", str(book_path), "--grade", "hsc", "--subject", "mkt1",
              "--year", "2026", "--out", str(out), "--page-offset", "2"])
    data = json.loads(out.read_text(encoding="utf-8"))
    assert data["page_map"]["source"] == "manual"
