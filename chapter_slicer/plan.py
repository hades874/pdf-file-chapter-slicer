# -*- coding: utf-8 -*-
"""The plan file: what `slice` will write, in a form a human can correct first.

Detection is never perfect on real textbooks, so it does not get to write PDFs
directly. It writes this JSON, you read it, fix whatever it got wrong, and
`slice` then does exactly what the file says and nothing else.
"""
import hashlib
import json
from pathlib import Path

from . import naming

SCHEMA_VERSION = 1


class InvalidPlan(ValueError):
    """Raised when a plan file cannot be sliced as written."""


def file_hash(path):
    """SHA-256 of a file, read in chunks so large books do not load at once."""
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def build(pdf_path, doc, detection, page_map, grade, subject, year,
          template=naming.DEFAULT_TEMPLATE, edition=None):
    """Turn a DetectionResult into the plan dictionary."""
    pdf_path = Path(pdf_path)
    chapters = []
    for chapter in detection.chapters:
        chapters.append({
            "chapter_no": chapter.chapter_no,
            "name": naming.build_name(grade, subject, chapter.chapter_no, year,
                                      template=template, edition=edition),
            "title": chapter.title,
            "start_index": chapter.start_index,
            "end_index": chapter.end_index,
            "start_printed": page_map.printed_for(chapter.start_index),
            "end_printed": page_map.printed_for(chapter.end_index - 1),
            "source": chapter.source,
            "confidence": round(chapter.confidence, 3),
            "flags": list(chapter.flags),
        })

    front_matter = None
    if detection.front_matter:
        front_matter = {"start_index": detection.front_matter[0],
                        "end_index": detection.front_matter[1]}

    return {
        "schema_version": SCHEMA_VERSION,
        "pdf": {
            "path": str(pdf_path),
            "page_count": doc.page_count,
            "sha256": file_hash(pdf_path),
        },
        "book": {"grade": grade, "subject": subject, "year": int(year),
                 "edition": naming.validate_edition(edition)},
        "naming": {"template": template},
        "page_map": page_map.to_dict(),
        "detection": {
            "primary": detection.primary,
            "sources": detection.sources,
            "contents_page_index": detection.contents_index,
        },
        "front_matter": front_matter,
        "chapters": chapters,
        "warnings": list(detection.warnings),
    }


def save(data, path):
    """Write the plan as UTF-8 JSON, unescaped so Bangla stays readable."""
    Path(path).write_text(
        json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def validate(data):
    """Raise InvalidPlan unless the plan can be sliced exactly as written."""
    if data.get("schema_version") != SCHEMA_VERSION:
        raise InvalidPlan(
            "unsupported plan schema_version {!r}; this tool writes version {}"
            .format(data.get("schema_version"), SCHEMA_VERSION))

    chapters = data.get("chapters") or []
    if not chapters:
        raise InvalidPlan("plan has no chapters to slice")

    page_count = data.get("pdf", {}).get("page_count")
    seen_names = {}
    previous = None

    for position, chapter in enumerate(chapters, 1):
        label = chapter.get("name") or "chapter #{}".format(position)
        start = chapter.get("start_index")
        end = chapter.get("end_index")

        if not isinstance(start, int) or not isinstance(end, int):
            raise InvalidPlan(
                "{}: start_index and end_index must be whole numbers".format(label))
        if start < 0:
            raise InvalidPlan("{}: start_index {} is before the first page".format(label, start))
        if end <= start:
            raise InvalidPlan(
                "{}: end_index {} must be greater than start_index {}".format(label, end, start))
        if page_count is not None and end > page_count:
            raise InvalidPlan(
                "{}: end_index {} is beyond the {}-page PDF".format(label, end, page_count))
        if previous is not None and start < previous["end_index"]:
            raise InvalidPlan(
                "{} starts on page {} but {} already runs to page {} -- chapters overlap"
                .format(label, start + 1, previous["name"], previous["end_index"]))

        name = chapter.get("name")
        if not name:
            raise InvalidPlan("{}: missing output name".format(label))
        if name in seen_names:
            raise InvalidPlan(
                "two chapters would both be written as {!r}: entries {} and {}"
                .format(name, seen_names[name], position))
        seen_names[name] = position
        previous = {"name": label, "end_index": end}

    return True
