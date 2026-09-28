# -*- coding: utf-8 -*-
import json

import pytest

from chapter_slicer import config


def test_command_line_values_win_over_the_config_file(tmp_path):
    path = tmp_path / "book.json"
    path.write_text(json.dumps({"grade": "ssc", "subject": "phy1", "year": 2024}),
                    encoding="utf-8")
    resolved = config.resolve({"grade": "hsc"}, path)
    assert resolved["grade"] == "hsc"
    assert resolved["subject"] == "phy1"


def test_config_file_supplies_what_the_command_line_omits(tmp_path):
    path = tmp_path / "book.json"
    path.write_text(json.dumps({"grade": "hsc", "subject": "mkt1", "year": 2026}),
                    encoding="utf-8")
    resolved = config.resolve({}, path)
    assert resolved["year"] == 2026


def test_works_with_no_config_file_at_all():
    resolved = config.resolve({"grade": "hsc", "subject": "mkt1", "year": 2026}, None)
    assert resolved["subject"] == "mkt1"


def test_reports_every_missing_required_value_at_once():
    with pytest.raises(config.MissingSetting) as excinfo:
        config.resolve({"grade": "hsc"}, None)
    message = str(excinfo.value)
    assert "subject" in message and "year" in message


def test_rejects_an_unknown_key_so_typos_do_not_pass_silently(tmp_path):
    path = tmp_path / "book.json"
    path.write_text(json.dumps({"grade": "hsc", "subject": "mkt1",
                                "year": 2026, "yaer": 2027}), encoding="utf-8")
    with pytest.raises(config.MissingSetting, match="yaer"):
        config.resolve({}, path)


def test_supplies_defaults_for_optional_tuning_values():
    resolved = config.resolve({"grade": "hsc", "subject": "mkt1", "year": 2026}, None)
    assert resolved["top_frac"] > 0
    assert resolved["min_pages"] >= 1
    assert resolved["page_offset"] is None
