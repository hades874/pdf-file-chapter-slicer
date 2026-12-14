# Chapter Slicer

Splits a textbook PDF into one file per chapter, named
`grade-subject-chNN-year` — for example `hsc-mkt1-ch01-2026.pdf`.

Successor to `ref/chapter_slicing_from_book_pdf.py`, which split on
running-header changes alone. That single signal turns front matter, suggestion
pages and appendices into spurious chapters, ignores the PDF outline, and knows
nothing about the book's printed page numbers.

## Install

PyMuPDF and pytest are the only dependencies:

```
pip install -r requirements.txt
```

## Use

Two steps, deliberately. `plan` detects and writes JSON you can check and
correct; `slice` executes that JSON and makes no decisions of its own.

```
python -m chapter_slicer plan "pdf/Marketing 1st Paper.pdf" \
    --grade hsc --subject mkt1 --year 2026 --out plan.json
```

```
  #  name                  pdf pages      printed   pgs  source              conf  flags
  1  hsc-mkt1-ch01-2026         9-40         9-40    32  breadcrumb          0.99
  2  hsc-mkt1-ch02-2026        41-72        41-72    32  breadcrumb          0.99
 ...
 11  hsc-mkt1-ch11-2026      255-266      255-266    12  breadcrumb+contents 0.99
 12  hsc-mkt1-ch12-2026      267-280      267-280    14  breadcrumb+contents 0.99

front matter: pages 1-8 (not sliced)
page map: detected-footer (confidence 100%)
```

Read the table. If a boundary is wrong, edit `start_index` / `end_index` in
`plan.json` and slice — detection does not run again:

```
python -m chapter_slicer slice plan.json
```

Output lands in `output/hsc-mkt1-2026/` alongside a manifest CSV carrying both
page systems, the detection source and the confidence for every chapter.

`python -m chapter_slicer subjects` lists the valid subject codes. Unknown
codes are rejected with a suggestion, because a typo would otherwise misname a
whole book.

## Workspace (OB27_MasterBook)

```
python -m chapter_slicer init          # creates OB27_MasterBook/{books,plans,output}
```

```
OB27_MasterBook/
  books/    drop each individual book PDF here
  plans/    hsc-mkt1-2026.json ... one editable plan per book
  output/   hsc-mkt1-2026/  hsc-mkt1-ch01-2026.pdf ... + manifest CSV
```

```
python -m chapter_slicer plan "Marketing 1st Paper.pdf" --grade hsc --subject mkt1 --year 2026
python -m chapter_slicer slice OB27_MasterBook/plans/hsc-mkt1-2026.json
```

A bare filename is looked up in `books/`; the plan lands in `plans/`; `slice`
writes to `output/<grade>-<subject>-<year>/`. `--out`, `--out-dir` and
`--workspace` override any of this. The `books/` and `output/` folders are
git-ignored.

### Options

| Flag | Meaning |
|---|---|
| `--config book.json` | grade/subject/year and tuning in a file; CLI flags win |
| `--page-offset N` | force the printed-page offset instead of detecting it |
| `--top-frac 0.12` | header band height, as a fraction of page height |
| `--min-pages 2` | merge running-header runs shorter than this |
| `--force` | slice even though the PDF changed since the plan was made |

`year` is the **exam/session** year, not the print year.

## How chapters are found

Five sources run independently; the best-supported one sets the boundaries,
and the others fill in numbers and titles it could not see and vouch for (or
question) its answers.

| Source | Signal | Typical book |
|---|---|---|
| `outline` | PDF bookmarks | some NCTB textbooks |
| `breadcrumb` | `<book> ▶ অধ্যায় ০১ ▶ <title>` in the running header | 10MS Masterbooks |
| `contents` | the book's own printed contents page | most guides |
| `headings` | a large chapter title on the opening page | NCTB textbooks |
| `headers` | plain running-header changes (the old method) | last resort |

A chapter carries flags — `short`, `long`, `low-confidence`, `renumbered` — so
the plan table tells you what to look at rather than making you check all of it.

When nothing is found, the tool prints what each of the five sources saw
instead of failing silently. A PDF with no text layer is refused outright: OCR
is not supported, and garbage slices are worse than none.

### Two traps this handles

Both were found against the real sample book, and either one silently produces
no chapters:

1. **Bengali nukta normalization.** The PDF spells অধ্যায় with precomposed য়
   (U+09DF); typed by hand it is usually য + nukta (U+09AF U+09BC). Those are
   different strings. Bengali nukta characters are Unicode composition
   exclusions, so NFC yields the decomposed form. Every pattern and every
   extracted string goes through `textutil.normalize` first.
2. **Band text is not header text.** Clipping the top of a page and reading the
   clip as one blob welds intruding body text onto the header. On the sample
   book that turned 26 pages into 26 one-page "chapters". Detectors read the
   *line* that holds the breadcrumb, never the raw clip.

## Printed pages vs PDF pages

A book's printed page 1 is rarely the PDF's first page, so both are recorded.
The offset is taken from embedded page labels when present; otherwise every
standalone number in the footer votes for an offset and the global mode wins.
No small-offset assumption is made — that would be circular. Stray numbers
bleeding in from body text vote differently on every page and never accumulate,
while the real page number votes identically throughout. Books whose offset
changes partway (inserted plates) get multiple segments.

## Layout

```
chapter_slicer/
  cli.py          plan / slice / subjects
  config.py       config file + CLI flags
  source.py       opening a book; refusing scans and encrypted files
  subjects.py     subject registry, typo suggestions
  naming.py       grade-subject-chNN-year
  textutil.py     NFC, Bangla digits, line extraction
  pagemap.py      printed page <-> PDF index
  plan.py         plan JSON: build, save, load, validate
  slicer.py       write the PDFs and the manifest
  detect/         the five sources, plus the merge in __init__.py
```

## Tests

```
python -m pytest
```

140 tests. Most run against synthetic PDFs built in memory, including Bangla
text and Bangla numerals, so the suite needs no sample book — though the
Bangla fixtures skip if no Bengali-capable font is installed.

`tests/test_real_pdf.py` is a regression test against
`pdf/Marketing 1st Paper.pdf`, asserting the twelve chapter boundaries that
were verified by hand against the book's printed contents page. It skips when
that file is absent.

## Scope

- One book per run. `plan` and `slice` are plain functions over one PDF, so a
  folder loop is a small addition rather than a rewrite.
- Front matter is recorded in the plan but not sliced. Add an entry by hand if
  you want it.
- No OCR. Scans are detected and refused.
- The `outline` and `headings` detectors are unit-tested against synthetic
  fixtures but have not yet been calibrated against a real NCTB textbook.
