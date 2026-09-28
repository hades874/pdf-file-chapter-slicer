# -*- coding: utf-8 -*-
"""Subject-code registry.

Codes form part of every output filename, so a typo would quietly produce a
whole book's worth of misnamed files. Validation is strict and suggests the
closest known code instead.
"""
import difflib
import json
from pathlib import Path

REGISTRY_PATH = Path(__file__).resolve().parent.parent / "subjects.json"

_cache = None


class UnknownSubject(ValueError):
    """Raised when a subject code is not in the registry."""


def load_registry(path=None):
    """Return {code: human name}, read once and cached."""
    global _cache
    if path is not None:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    if _cache is None:
        _cache = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
    return _cache


def validate(code, path=None):
    """Return the canonical code, or raise UnknownSubject with a suggestion."""
    registry = load_registry(path)
    candidate = (code or "").strip().lower()
    if candidate in registry:
        return candidate

    close = difflib.get_close_matches(candidate, registry, n=3, cutoff=0.6)
    hint = f" Did you mean: {', '.join(close)}?" if close else ""
    raise UnknownSubject(
        f"unknown subject code {code!r}.{hint}"
        f" Run `python -m chapter_slicer subjects` to list all {len(registry)} codes,"
        f" or add it to {REGISTRY_PATH.name}."
    )
