# -*- coding: utf-8 -*-
"""Write one PDF per chapter, from a plan and nothing else.

This step makes no decisions. Everything it needs was settled in the plan
file, which means a boundary you corrected by hand is honoured exactly as
written.
"""
import csv
from pathlib import Path

import pymupdf as fitz

from . import naming, plan as plan_module

MANIFEST_COLUMNS = [
    "chapter_no", "file", "title",
    "start_pdf_page", "end_pdf_page", "pages",
    "start_printed", "end_printed",
    "source", "confidence", "flags",
]


class StalePlan(RuntimeError):
    """Raised when the PDF no longer matches the one the plan was built from."""


def _stem(data):
    book = data["book"]
    return naming.book_stem(book["grade"], book["subject"], book["year"],
                            book.get("edition"))


def default_out_dir(data):
    return Path("output") / _stem(data)


def manifest_name(data):
    return _stem(data) + "-manifest.csv"


def _check_source(data, force):
    pdf_path = Path(data["pdf"]["path"])
    if not pdf_path.is_file():
        raise FileNotFoundError(
            "the plan points at {} but that file is missing".format(pdf_path))

    expected = data["pdf"].get("sha256")
    if expected and not force:
        actual = plan_module.file_hash(pdf_path)
        if actual != expected:
            raise StalePlan(
                "{} has changed since this plan was made (sha256 {}... now {}...). "
                "Re-run `plan`, or pass --force to slice anyway."
                .format(pdf_path.name, expected[:12], actual[:12]))
    return pdf_path


def slice_pdf(data, out_dir=None, force=False):
    """Write every chapter in `data`. Returns the paths written, in order."""
    plan_module.validate(data)
    pdf_path = _check_source(data, force)

    out_dir = Path(out_dir) if out_dir else default_out_dir(data)
    out_dir.mkdir(parents=True, exist_ok=True)

    written, rows = [], []
    with fitz.open(pdf_path) as source:
        for chapter in data["chapters"]:
            target = out_dir / (chapter["name"] + ".pdf")
            chunk = fitz.open()
            chunk.insert_pdf(source,
                             from_page=chapter["start_index"],
                             to_page=chapter["end_index"] - 1)
            chunk.save(target)
            chunk.close()
            written.append(target)

            rows.append({
                "chapter_no": chapter["chapter_no"],
                "file": target.name,
                "title": chapter.get("title") or "",
                "start_pdf_page": chapter["start_index"] + 1,
                "end_pdf_page": chapter["end_index"],
                "pages": chapter["end_index"] - chapter["start_index"],
                "start_printed": chapter.get("start_printed") or "",
                "end_printed": chapter.get("end_printed") or "",
                "source": chapter.get("source") or "",
                "confidence": chapter.get("confidence") or "",
                "flags": " ".join(chapter.get("flags") or []),
            })

    # utf-8-sig so Excel opens the Bangla titles correctly.
    with open(out_dir / manifest_name(data), "w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=MANIFEST_COLUMNS)
        writer.writeheader()
        writer.writerows(rows)

    return written
