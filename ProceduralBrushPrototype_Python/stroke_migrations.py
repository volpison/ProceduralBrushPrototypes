# SPDX-FileCopyrightText: 2026 Nick Volpison (aka Nelson Volpiano Neto) and contributors
# SPDX-License-Identifier: CC0-1.0

"""Turns an older stroke file's content into the current one, one version at a time.

A migration step works on the loaded content (a dict, see stroke_io.read_npz) and
turns version n into n+1. Never edit a step that has been released: add a new step
and a test (tests/test_stroke_migrations.py). The versions are listed in
docs/technical/file-format.md.
"""
from __future__ import annotations

from typing import Callable

CURRENT_SCHEMA = 3


def migrate_2_to_3(doc: dict) -> dict:
    """Version 3 adds the `header` (file_type, schema_version, min_reader_version).

    Everything else in a version 2 file is already what version 3 holds.
    """
    doc["header"]["schema_version"] = 3
    return doc


MIGRATIONS: dict[int, Callable[[dict], dict]] = {
    2: migrate_2_to_3,
}


def migrate(doc: dict) -> dict:
    """Apply every step from the file's version up to CURRENT_SCHEMA.

    A file that is already current, or newer (an additive change from a later
    version), is returned as it is: unknown content is kept, never dropped.
    """
    version = int(doc["header"]["schema_version"])
    while version < CURRENT_SCHEMA:
        doc = MIGRATIONS[version](doc)
        after = int(doc["header"]["schema_version"])
        if after != version + 1:       # a step that does not advance would loop for ever
            raise RuntimeError(
                f"Migration step {version} gave version {after}, expected {version + 1}.")
        version = after
    return doc
