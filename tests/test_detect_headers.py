# -*- coding: utf-8 -*-
from chapter_slicer.detect import headers


def test_groups_consecutive_pages_sharing_a_header(plain_header_doc):
    assert [c.start_index for c in headers.detect(plain_header_doc)] == [2, 6, 11]


def test_spans_run_to_the_next_header_change(plain_header_doc):
    first = headers.detect(plain_header_doc)[0]
    assert first.end_index == 6


def test_pages_without_a_header_start_no_run(plain_header_doc):
    """Cover and preface carry no header."""
    assert all(c.start_index >= 2 for c in headers.detect(plain_header_doc))


def test_reports_its_source(plain_header_doc):
    assert {c.source for c in headers.detect(plain_header_doc)} == {"headers"}


def test_merges_runs_shorter_than_min_pages(plain_header_doc):
    """min_pages folds a stray one-page header into the run before it."""
    assert len(headers.detect(plain_header_doc, min_pages=6)) < 3
