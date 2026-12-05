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

NPZ_SCHEMA_VERSION = 2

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


def write_npz(path: str, inputs: list, stabilized: list, dabs: list, settings: dict) -> None:
    """Write the stroke as a compressed NPZ that loads WITHOUT pickle.

    Arrays (float64, so a replay reproduces the dabs exactly):
      inputs      (N, 6)  - x, y, pressure, tilt_x, tilt_y, t_s   (raw pointer)
      stabilized  (M, 6)  - same layout (what spacing/dabs followed)
      dabs        (K, 7)  - x, y, pressure, diameter, dab_alpha, peak_alpha, t_s
      schema      ()      - int, NPZ_SCHEMA_VERSION
      settings    ()      - JSON text (plain unicode string, not an object array)
    """
    np.savez_compressed(
        path,
        inputs=_to_f64(inputs, 6),
        stabilized=_to_f64(stabilized, 6),
        dabs=_to_f64(dabs, 7),
        schema=np.int64(NPZ_SCHEMA_VERSION),
        settings=np.array(json.dumps(settings)),     # 0-d unicode, no pickle
    )


def read_npz(path: str) -> dict:
    """Load a stroke written by write_npz (pickle is never enabled).

    Returns {"inputs", "stabilized", "dabs": ndarrays, "settings": dict,
    "schema": int}.
    """
    with np.load(path, allow_pickle=False) as z:
        if "schema" not in z.files:
            raise ValueError(
                "Old-format stroke file (no schema field; its settings were "
                "stored as a pickled object array). Re-export it with this version.")
        return {
            "schema": int(z["schema"]),
            "inputs": z["inputs"],
            "stabilized": z["stabilized"],
            "dabs": z["dabs"],
            "settings": json.loads(str(z["settings"])),
        }
