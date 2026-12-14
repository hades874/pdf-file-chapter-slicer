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


# --- workspace layout -------------------------------------------------------

PLAN_ARGS = ["--grade", "hsc", "--subject", "mkt1", "--year", "2026"]


@pytest.fixture
def ascii_book(tmp_path):
    """Three chapters told apart only by running header: needs no Bengali font."""
    pages = []
    for header in ("Alpha", "Beta", "Gamma"):
        for number in range(4):
            pages.append(PageBuilder()
                         .text(30, "Physics Book - {}".format(header), font="ascii")
                         .text(300, "body text {}".format(number), font="ascii"))
    path = tmp_path / "ascii-book.pdf"
    path.write_bytes(build_pdf(pages))
    return path


@pytest.fixture
def workspace(ascii_book, tmp_path):
    root = tmp_path / "ws"
    assert cli.main(["init", "--workspace", str(root)]) == 0
    (root / "books" / "book.pdf").write_bytes(ascii_book.read_bytes())
    return root


def test_init_creates_the_three_folders(tmp_path):
    root = tmp_path / "ws"
    assert cli.main(["init", "--workspace", str(root)]) == 0
    for name in ("books", "plans", "output"):
        assert (root / name).is_dir()


def test_init_is_safe_to_repeat(tmp_path):
    root = tmp_path / "ws"
    cli.main(["init", "--workspace", str(root)])
    (root / "books" / "keep.pdf").write_bytes(b"x")
    assert cli.main(["init", "--workspace", str(root)]) == 0
    assert (root / "books" / "keep.pdf").exists()


def test_plan_finds_a_bare_filename_in_books_and_writes_to_plans(workspace):
    code = cli.main(["plan", "book.pdf", "--workspace", str(workspace)] + PLAN_ARGS)
    assert code == 0
    assert (workspace / "plans" / "hsc-mkt1-mb-2026.json").is_file()


def test_slice_defaults_to_the_workspace_output_folder(workspace):
    cli.main(["plan", "book.pdf", "--workspace", str(workspace)] + PLAN_ARGS)
    plan_file = workspace / "plans" / "hsc-mkt1-mb-2026.json"
    assert cli.main(["slice", str(plan_file)]) == 0
    out = workspace / "output" / "hsc-mkt1-mb-2026"
    assert (out / "hsc-mkt1-mb-ch01-2026.pdf").is_file()
    assert (out / "hsc-mkt1-mb-2026-manifest.csv").is_file()


def test_slice_works_from_another_working_directory(workspace, tmp_path, monkeypatch):
    """The plan records a cwd-relative path; slicing must not depend on the cwd."""
    monkeypatch.chdir(workspace.parent)
    cli.main(["plan", "book.pdf", "--workspace", "ws"] + PLAN_ARGS)
    assert json.loads((workspace / "plans" / "hsc-mkt1-mb-2026.json")
                      .read_text(encoding="utf-8"))["pdf"]["path"].startswith("ws")

    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    monkeypatch.chdir(elsewhere)
    assert cli.main(["slice", str(workspace / "plans" / "hsc-mkt1-mb-2026.json")]) == 0
    assert (workspace / "output" / "hsc-mkt1-mb-2026" / "hsc-mkt1-mb-ch01-2026.pdf").is_file()


def test_workspace_books_are_tagged_mb_in_every_name(workspace):
    cli.main(["plan", "book.pdf", "--workspace", str(workspace)] + PLAN_ARGS)
    plan_file = workspace / "plans" / "hsc-mkt1-mb-2026.json"
    data = json.loads(plan_file.read_text(encoding="utf-8"))
    assert data["book"]["edition"] == "mb"
    assert data["chapters"][0]["name"] == "hsc-mkt1-mb-ch01-2026"
    cli.main(["slice", str(plan_file)])
    assert (workspace / "output" / "hsc-mkt1-mb-2026"
            / "hsc-mkt1-mb-2026-manifest.csv").is_file()


def test_edition_none_turns_the_tag_off(workspace):
    cli.main(["plan", "book.pdf", "--workspace", str(workspace),
              "--edition", "none"] + PLAN_ARGS)
    assert (workspace / "plans" / "hsc-mkt1-2026.json").is_file()


def test_explicit_edition_overrides_the_default(workspace):
    cli.main(["plan", "book.pdf", "--workspace", str(workspace),
              "--edition", "sol"] + PLAN_ARGS)
    assert (workspace / "plans" / "hsc-mkt1-sol-2026.json").is_file()


def test_books_outside_the_workspace_are_not_tagged(ascii_book, tmp_path):
    out = tmp_path / "p.json"
    cli.main(["plan", str(ascii_book), "--out", str(out)] + PLAN_ARGS)
    data = json.loads(out.read_text(encoding="utf-8"))
    assert data["book"]["edition"] is None
    assert data["chapters"][0]["name"] == "hsc-mkt1-ch01-2026"


def test_slice_of_a_plan_outside_a_workspace_keeps_the_old_default(
        ascii_book, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    out = tmp_path / "plan.json"
    cli.main(["plan", str(ascii_book), "--out", str(out)] + PLAN_ARGS)
    assert cli.main(["slice", str(out)]) == 0
    assert (tmp_path / "output" / "hsc-mkt1-2026" / "hsc-mkt1-ch01-2026.pdf").is_file()


def test_a_plans_folder_without_books_is_not_a_workspace(ascii_book, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "plans").mkdir()
    out = tmp_path / "plans" / "p.json"
    cli.main(["plan", str(ascii_book), "--out", str(out)] + PLAN_ARGS)
    assert cli.main(["slice", str(out)]) == 0
    assert (tmp_path / "output" / "hsc-mkt1-2026").is_dir()
