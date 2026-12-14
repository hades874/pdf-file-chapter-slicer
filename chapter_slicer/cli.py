# -*- coding: utf-8 -*-
"""Command line: `plan`, `slice`, `subjects`.

Two steps on purpose. `plan` detects and writes JSON for you to check; `slice`
executes that JSON. Nothing is written to disk by `plan` except the plan
itself, and nothing is detected by `slice`.
"""
import argparse
import sys
from pathlib import Path

from . import config, detect, naming, pagemap, plan as plan_module, slicer, source, subjects


def _print_table(data, stream):
    """The review table: everything needed to spot a bad boundary at a glance."""
    chapters = data["chapters"]
    width = max(len(c["name"]) for c in chapters)
    stream.write("\n{:>3}  {:<{w}}  {:>11}  {:>11}  {:>4}  {:<18} {:>5}  {}\n".format(
        "#", "name", "pdf pages", "printed", "pgs", "source", "conf", "flags", w=width))
    stream.write("-" * (width + 70) + "\n")
    for position, chapter in enumerate(chapters, 1):
        pdf_range = "{}-{}".format(chapter["start_index"] + 1, chapter["end_index"])
        printed = "{}-{}".format(chapter.get("start_printed") or "?",
                                 chapter.get("end_printed") or "?")
        stream.write("{:>3}  {:<{w}}  {:>11}  {:>11}  {:>4}  {:<18} {:>5.2f}  {}\n".format(
            position, chapter["name"], pdf_range, printed,
            chapter["end_index"] - chapter["start_index"],
            chapter.get("source") or "", chapter.get("confidence") or 0.0,
            " ".join(chapter.get("flags") or []), w=width))

    front = data.get("front_matter")
    if front:
        stream.write("\nfront matter: pages {}-{} (not sliced)\n".format(
            front["start_index"] + 1, front["end_index"]))
    page_map = data.get("page_map", {})
    stream.write("page map: {} (confidence {:.0%})\n".format(
        page_map.get("source"), page_map.get("confidence") or 0.0))
    for warning in data.get("warnings") or []:
        stream.write("warning: {}\n".format(warning))


def _explain_no_chapters(result, stream):
    """Say what every source saw, so a zero-chapter run is debuggable."""
    stream.write("No chapters detected. What each source found:\n")
    for name, count in result.sources.items():
        stream.write("  {:<12} {} candidate(s)\n".format(name, count))
    stream.write(
        "\nIf the book has running headers, try a larger --top-frac (e.g. 0.12 or\n"
        "0.20). If it is a scan with an invisible text layer, this tool cannot\n"
        "slice it.\n")


#: Default workspace: books go in `books/`, plans in `plans/`, chapters in `output/`.
DEFAULT_WORKSPACE = "OB27_MasterBook"
WORKSPACE_DIRS = ("books", "plans", "output")
#: Edition tag applied to books found in <workspace>/books (the 10MS MasterBooks).
DEFAULT_EDITION = "mb"


def _in_books(pdf, workspace):
    books = (Path(workspace) / "books").resolve()
    return books in Path(pdf).resolve().parents


def _resolve_book(pdf, workspace):
    """A bare filename is looked up in <workspace>/books; real paths are kept."""
    path = Path(pdf)
    if path.is_file() or path.parent != Path("."):
        return str(path)
    candidate = Path(workspace) / "books" / path
    return str(candidate) if candidate.is_file() else str(path)


def _workspace_of(plan_path):
    """<ws>/plans/x.json belongs to <ws> when <ws>/books exists; else None."""
    parent = Path(plan_path).resolve().parent
    if parent.name == "plans" and (parent.parent / "books").is_dir():
        return parent.parent
    return None


def _locate_pdf(data, plan_path):
    """Find the book when the plan's recorded path is relative to somewhere else.

    Tried in order: as recorded (relative to the cwd), relative to the plan's
    own folder, relative to its workspace, then by filename in <workspace>/books.
    """
    recorded = Path(data["pdf"]["path"])
    if recorded.is_file():
        return
    plan_dir = Path(plan_path).resolve().parent
    workspace = _workspace_of(plan_path)
    candidates = [plan_dir / recorded]
    if workspace:
        candidates += [workspace / recorded, workspace / "books" / recorded.name]
    for candidate in candidates:
        if candidate.is_file():
            data["pdf"]["path"] = str(candidate)
            return


def command_init(args, stream, error_stream):
    root = Path(args.workspace)
    for name in WORKSPACE_DIRS:
        (root / name).mkdir(parents=True, exist_ok=True)
    stream.write("Workspace ready at {}/\n".format(root))
    stream.write("  books/    put the individual book PDFs here\n")
    stream.write("  plans/    one editable plan per book (written by `plan`)\n")
    stream.write("  output/   sliced chapters, one folder per book\n")
    return 0


def command_plan(args, stream, error_stream):
    settings = config.resolve(
        {"grade": args.grade, "subject": args.subject, "year": args.year,
         "top_frac": args.top_frac, "min_pages": args.min_pages,
         "page_offset": args.page_offset, "edition": args.edition},
        args.config)
    subjects.validate(settings["subject"])

    args.pdf = _resolve_book(args.pdf, args.workspace)
    edition = settings["edition"]
    if edition is None and _in_books(args.pdf, args.workspace):
        edition = DEFAULT_EDITION          # books in the MasterBook workspace
    edition = naming.validate_edition(edition)
    if args.out is None:
        plans_dir = Path(args.workspace) / "plans"
        plans_dir.mkdir(parents=True, exist_ok=True)
        args.out = str(plans_dir / (naming.book_stem(
            settings["grade"], settings["subject"], settings["year"], edition) + ".json"))

    doc = source.open_pdf(args.pdf)
    try:
        page_map = pagemap.detect(doc, override_offset=settings["page_offset"])
        result = detect.run(doc, page_map,
                            top_frac=settings["top_frac"],
                            min_pages=settings["min_pages"])
        if not result.chapters:
            _explain_no_chapters(result, error_stream)
            return 2

        data = plan_module.build(
            args.pdf, doc, result, page_map,
            grade=settings["grade"], subject=settings["subject"],
            year=settings["year"], template=settings["template"],
            edition=edition)
    finally:
        doc.close()

    plan_module.validate(data)
    plan_module.save(data, args.out)
    _print_table(data, stream)
    stream.write("\nPlan written to {}\n".format(args.out))
    stream.write("Check it, fix anything wrong, then run:\n")
    stream.write("  python -m chapter_slicer slice {}\n".format(args.out))
    return 0


def command_slice(args, stream, error_stream):
    data = plan_module.load(args.plan)
    _locate_pdf(data, args.plan)
    out_dir = args.out_dir
    if out_dir is None:
        workspace = _workspace_of(args.plan)
        if workspace:
            out_dir = workspace / "output" / slicer.default_out_dir(data).name
    written = slicer.slice_pdf(data, out_dir=out_dir, force=args.force)
    out_dir = written[0].parent
    stream.write("Wrote {} chapter(s) to {}\n".format(len(written), out_dir))
    for path in written:
        stream.write("  {}\n".format(path.name))
    stream.write("  {}\n".format(slicer.manifest_name(data)))
    return 0


def command_subjects(args, stream, error_stream):
    registry = subjects.load_registry()
    stream.write("{} subject codes:\n".format(len(registry)))
    for code in sorted(registry):
        stream.write("  {:<9} {}\n".format(code, registry[code]))
    return 0


def build_parser():
    parser = argparse.ArgumentParser(
        prog="python -m chapter_slicer",
        description="Split a textbook PDF into per-chapter files.")
    sub = parser.add_subparsers(dest="command", required=True)

    i = sub.add_parser("init", help="create the workspace folders")
    i.add_argument("--workspace", default=DEFAULT_WORKSPACE)
    i.set_defaults(handler=command_init)

    p = sub.add_parser("plan", help="detect chapters and write an editable plan")
    p.add_argument("pdf", help="path to the book, or a filename inside <workspace>/books")
    p.add_argument("--workspace", default=DEFAULT_WORKSPACE,
                   help="workspace folder (default: %(default)s)")
    p.add_argument("--grade", help="e.g. hsc, ssc")
    p.add_argument("--subject", help="subject code, e.g. mkt1")
    p.add_argument("--edition",
                   help="tag after the subject, e.g. mb -> ssc-phy-mb-ch01-2027 "
                        "(default: mb for books in <workspace>/books; 'none' disables)")
    p.add_argument("--year", type=int, help="exam/session year, e.g. 2026")
    p.add_argument("--config", help="JSON file with grade/subject/year and tuning")
    p.add_argument("--out", help="plan path (default: <workspace>/plans/<grade>-<subject>-<year>.json)")
    p.add_argument("--page-offset", type=int, dest="page_offset",
                   help="force printed-page offset instead of detecting it")
    p.add_argument("--top-frac", type=float, dest="top_frac",
                   help="header band height as a fraction of the page")
    p.add_argument("--min-pages", type=int, dest="min_pages",
                   help="merge header runs shorter than this")
    p.set_defaults(handler=command_plan)

    s = sub.add_parser("slice", help="write the PDFs described by a plan")
    s.add_argument("plan", help="path to plan.json")
    s.add_argument("--out-dir", dest="out_dir",
                   help="where to write the chapters (default: <workspace>/output/<book> "
                        "when the plan is in <workspace>/plans, else ./output/<book>)")
    s.add_argument("--force", action="store_true",
                   help="slice even if the PDF changed since the plan was made")
    s.set_defaults(handler=command_slice)

    c = sub.add_parser("subjects", help="list valid subject codes")
    c.set_defaults(handler=command_subjects)

    return parser


#: Errors that are the user's to fix, reported as one line rather than a traceback.
EXPECTED_ERRORS = (
    source.UnusablePDF,
    subjects.UnknownSubject,
    config.MissingSetting,
    plan_module.InvalidPlan,
    slicer.StalePlan,
    FileNotFoundError,
    ValueError,
)


def main(argv=None, stream=None, error_stream=None):
    stream = stream or sys.stdout
    error_stream = error_stream or sys.stderr
    args = build_parser().parse_args(argv)
    try:
        return args.handler(args, stream, error_stream)
    except EXPECTED_ERRORS as error:
        error_stream.write("error: {}\n".format(error))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
