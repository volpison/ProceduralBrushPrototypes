# SPDX-FileCopyrightText: 2026 Nick Volpison (aka Nelson Volpiano Neto) and contributors
# SPDX-License-Identifier: CC0-1.0

"""Reading and writing stroke files (CSV and NPZ): the engine's one door to the disk.

The engine hands over plain lists and a settings mapping; nothing here knows about
brushes. The formats are described in docs/technical/file-format.md.
"""
from __future__ import annotations

import csv
import json

import numpy as np

from app_version import __version__
from stroke_migrations import CURRENT_SCHEMA, migrate

FILE_TYPE = "procedural-brush-stroke"
NPZ_SCHEMA_VERSION = CURRENT_SCHEMA
# The lowest program version that reads this layout safely. Raise it only when an
# older program would misread a file, not for every added field (CONVENTIONS section 3).
MIN_READER_VERSION = "0.1.0"

_KNOWN_ARRAYS = ("inputs", "stabilized", "dabs")
_KNOWN_KEYS = (*_KNOWN_ARRAYS, "header", "settings", "schema")


class StrokeFileError(ValueError):
    """A stroke file that cannot be opened. The message says what to do next."""


CSV_FIXED_COLUMNS = [
    "kind", "index", "t_ms", "x", "y", "pressure",
    "tilt_x_deg", "tilt_y_deg", "diameter", "dab_alpha", "peak_alpha",
]
CSV_SETTING_COLUMNS = [
    "brush_size", "hardness", "spacing", "flow", "opacity", "accum_mode",
    "pressure_size", "pressure_opacity", "snap_tiny_hard", "stabilizer",
    "stabilizer_mode", "stabilizer_catch_up",
]


def write_csv(path: str, inputs: list, stabilized: list, dabs: list, meta: list) -> None:
    """Write the stroke as CSV. `meta` holds the values of CSV_SETTING_COLUMNS, in order.

    inputs / stabilized rows: (x, y, pressure, tilt_x, tilt_y, t_s)
    dab rows: (x, y, pressure, diameter, dab_alpha, peak_alpha, t_s)
    """
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow([*CSV_FIXED_COLUMNS, *CSV_SETTING_COLUMNS])
        for i, (x, y, pr, tx, ty, ts) in enumerate(inputs):
            w.writerow(["input", i, f"{ts * 1000.0:.3f}", x, y, pr, tx, ty,
                        "", "", "", *meta])
        for i, (x, y, pr, tx, ty, ts) in enumerate(stabilized):
            w.writerow(["stabilized", i, f"{ts * 1000.0:.3f}", x, y, pr, tx, ty,
                        "", "", "", *meta])
        for i, (x, y, pr, diam, da, pa, ts) in enumerate(dabs):
            w.writerow(["dab", i, f"{ts * 1000.0:.3f}", x, y, pr, "", "",
                        f"{diam:.4f}", f"{da:.5f}", f"{pa:.5f}", *meta])


def _to_f64(rows: list, ncols: int) -> np.ndarray:
    if not rows:
        return np.zeros((0, ncols), dtype=np.float64)
    return np.asarray(rows, dtype=np.float64)


def write_npz(path: str, inputs: list, stabilized: list, dabs: list, settings: dict,
              header_extra: dict | None = None, extra_arrays: dict | None = None) -> None:
    """Write the stroke as a compressed NPZ that loads WITHOUT pickle.

    Keys (arrays are float64, so a replay reproduces the dabs exactly):
      header      ()      - JSON text: file_type, schema_version, min_reader_version
      inputs      (N, 6)  - x, y, pressure, tilt_x, tilt_y, t_s   (raw pointer)
      stabilized  (M, 6)  - same layout (what spacing/dabs followed)
      dabs        (K, 7)  - x, y, pressure, diameter, dab_alpha, peak_alpha, t_s
      settings    ()      - JSON text (plain unicode string, not an object array)

    `header_extra` and `extra_arrays` write back what a newer version stored and this
    one does not understand (see read_npz): unknown content is kept, never dropped.
    """
    # Writing back a newer file must not make it look older than it is.
    kept = header_extra or {}
    newer_schema = max(NPZ_SCHEMA_VERSION, int(kept.get("schema_version", 0)))
    needs = max((_version_tuple(MIN_READER_VERSION), _version_tuple(kept.get("min_reader_version", "0"))))
    header = {**kept,
              "file_type": FILE_TYPE,
              "schema_version": newer_schema,
              "min_reader_version": ".".join(str(n) for n in needs)}
    np.savez_compressed(
        path,
        **(extra_arrays or {}),
        header=np.array(json.dumps(header)),         # 0-d unicode, no pickle
        inputs=_to_f64(inputs, 6),
        stabilized=_to_f64(stabilized, 6),
        dabs=_to_f64(dabs, 7),
        settings=np.array(json.dumps(settings)),
    )


def _version_tuple(text: str) -> tuple[int, ...]:
    """"0.2.10" -> (0, 2, 10). A tail such as "-beta" is ignored."""
    parts = []
    for piece in str(text).split("-")[0].split("."):
        if not piece.isdigit():
            raise StrokeFileError(
                f'The file asks for a program version written "{text}", which this '
                "program cannot read. It may be damaged; export the stroke again.")
        parts.append(int(piece))
    return tuple(parts)


def read_npz(path: str) -> dict:
    """Load a stroke written by write_npz, from this or an older version.

    Returns {"inputs", "stabilized", "dabs": ndarrays, "settings": dict,
    "header": dict, "schema": int, "extra_arrays": dict}. `settings`, `header` and
    `extra_arrays` hold every field in the file, including ones this version does
    not know; pass them to write_npz to keep them. Pickle is never enabled.

    Raises StrokeFileError, with a message for the person, when the file is not a
    stroke, is too old to read, or needs a newer version of the program.
    """
    try:
        archive = np.load(path, allow_pickle=False)
    except Exception as problem:
        raise StrokeFileError(
            "This file could not be read as a stroke. It may be damaged or may "
            "not be a stroke file; choose another file.") from problem
    if not hasattr(archive, "files"):          # a single array (.npy), not an archive
        raise StrokeFileError(
            "This is not a stroke file made by this program. Open a file saved "
            "with the BIN button.")
    with archive as z:
        files = set(z.files)
        if "header" in files:
            header = _json(z["header"], "header")
        elif "schema" in files and "settings" in files:
            # Version 2 had a bare version number and no marker for the file type.
            header = {"file_type": FILE_TYPE, "schema_version": int(z["schema"]),
                      "min_reader_version": MIN_READER_VERSION}
        elif "inputs" in files and "settings" in files:
            raise StrokeFileError(
                "Old-format stroke file (no schema field; its settings were "
                "stored as a pickled object array). Re-export it with this version.")
        else:
            raise StrokeFileError(
                "This is not a stroke file made by this program. Open a file saved "
                "with the BIN button.")

        if header.get("file_type") != FILE_TYPE:
            raise StrokeFileError(
                f'This file is a "{header.get("file_type")}" file, not a stroke file. '
                "Choose a stroke saved with the BIN button.")
        needs = _version_tuple(header.get("min_reader_version", "0"))
        if needs > _version_tuple(__version__):
            raise StrokeFileError(
                f"This stroke needs version {header['min_reader_version']} or newer of "
                f"the program, and this is version {__version__}. Update the program "
                "to open it; the file has not been changed.")
        missing = [k for k in (*_KNOWN_ARRAYS, "settings") if k not in files]
        if missing:
            raise StrokeFileError(
                f"This stroke file is incomplete (missing: {', '.join(missing)}). "
                "Export the stroke again.")

        doc = {
            "header": header,
            "inputs": z["inputs"],
            "stabilized": z["stabilized"],
            "dabs": z["dabs"],
            "settings": _json(z["settings"], "settings"),
            "extra_arrays": {k: z[k] for k in sorted(files - set(_KNOWN_KEYS))},
        }
    doc = migrate(doc)
    doc["schema"] = int(doc["header"]["schema_version"])
    return doc


def _json(value: np.ndarray, what: str) -> dict:
    try:
        parsed = json.loads(str(value))
    except ValueError as problem:
        raise StrokeFileError(
            f"The {what} of this stroke file is damaged. Export the stroke again.") from problem
    if not isinstance(parsed, dict):
        raise StrokeFileError(
            f"The {what} of this stroke file is damaged. Export the stroke again.")
    return parsed
