# -*- coding: utf-8 -*-
"""Settings for one book: command-line flags over an optional config file.

Keeping a per-book JSON around turns a repeat run into one short command,
which matters when the same book gets re-sliced after a boundary fix.
"""
import json
from pathlib import Path

from . import naming

REQUIRED = ("grade", "subject", "year")

DEFAULTS = {
    "top_frac": 0.08,
    "min_pages": 1,
    "page_offset": None,
    "edition": None,
    "template": naming.DEFAULT_TEMPLATE,
}

KNOWN_KEYS = set(REQUIRED) | set(DEFAULTS)


class MissingSetting(ValueError):
    """Raised when a book's settings are incomplete or misspelled."""


def load_config(path):
    path = Path(path)
    if not path.is_file():
        raise MissingSetting("no config file at {}".format(path))
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise MissingSetting("{} is not valid JSON: {}".format(path.name, error)) from None
    if not isinstance(data, dict):
        raise MissingSetting("{} must contain a JSON object".format(path.name))
    return data


def resolve(cli_values, config_path=None):
    """Merge defaults, config file and CLI flags. CLI wins, then config."""
    settings = dict(DEFAULTS)

    if config_path:
        from_file = load_config(config_path)
        unknown = sorted(set(from_file) - KNOWN_KEYS)
        if unknown:
            raise MissingSetting(
                "unknown setting(s) in {}: {}. Valid keys are: {}"
                .format(Path(config_path).name, ", ".join(unknown),
                        ", ".join(sorted(KNOWN_KEYS))))
        settings.update(from_file)

    settings.update({key: value for key, value in (cli_values or {}).items()
                     if value is not None})

    missing = [key for key in REQUIRED if settings.get(key) is None]
    if missing:
        raise MissingSetting(
            "missing required setting(s): {}. Pass {} on the command line, or "
            "put them in a --config file."
            .format(", ".join(missing),
                    " ".join("--" + key for key in missing)))

    settings["grade"] = naming.validate_grade(settings["grade"])
    settings["year"] = naming.validate_year(settings["year"])
    return settings
