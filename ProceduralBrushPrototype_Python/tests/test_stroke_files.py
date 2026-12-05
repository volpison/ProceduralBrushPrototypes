# SPDX-FileCopyrightText: 2026 Nick Volpison (aka Nelson Volpiano Neto) and contributors
# SPDX-License-Identifier: CC0-1.0

"""The CSV and NPZ files that hold the last stroke."""
import csv
import json
import math
import os
import tempfile
import unittest

import numpy as np

from brush_engine import BrushEngine


def painted_engine():
    e = BrushEngine(900, 300)
    e.size, e.spacing, e.stabilizer = 30.0, 0.05, 0.4
    e.begin_stroke(50.123456789, 150.0, 0.6, t=0.0)
    for k in range(1, 120):
        e.add_point(50.123456789 + k * 4.0123456789, 150.0 + 60.0 * math.sin(k / 15),
                    0.4 + 0.5 * abs(math.sin(k / 20)), t=k * 0.008)
    e.end_stroke()
    return e


class StrokeFiles(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.engine = painted_engine()

    def path(self, name):
        return os.path.join(self.folder.name, name)

    def test_nothing_is_written_before_a_stroke_exists(self):
        empty = BrushEngine(10, 10)
        self.assertFalse(empty.export_stroke_csv(self.path("a.csv")))
        self.assertFalse(empty.export_stroke_npz(self.path("a.npz")))
        self.assertEqual(os.listdir(self.folder.name), [])

    def test_csv_has_one_row_per_input_smoothed_point_and_dab(self):
        self.assertTrue(self.engine.export_stroke_csv(self.path("s.csv")))
        with open(self.path("s.csv"), newline="", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        count = lambda kind: sum(1 for r in rows if r["kind"] == kind)
        self.assertEqual(count("input"), len(self.engine.last_input_pts))
        self.assertEqual(count("stabilized"), len(self.engine.last_stabilized_pts))
        self.assertEqual(count("dab"), len(self.engine.last_dab_centres))
        self.assertEqual(list(rows[0])[:11], [
            "kind", "index", "t_ms", "x", "y", "pressure",
            "tilt_x_deg", "tilt_y_deg", "diameter", "dab_alpha", "peak_alpha"])
        self.assertEqual(rows[0]["brush_size"], "30.0")

    def test_npz_round_trip_is_exact(self):
        self.assertTrue(self.engine.export_stroke_npz(self.path("s.npz")))
        loaded = BrushEngine.load_stroke_npz(self.path("s.npz"))
        np.testing.assert_array_equal(loaded["inputs"], np.asarray(self.engine.last_input_pts))
        np.testing.assert_array_equal(loaded["stabilized"], np.asarray(self.engine.last_stabilized_pts))
        np.testing.assert_array_equal(loaded["dabs"], np.asarray(self.engine.last_dab_centres))
        self.assertEqual(loaded["settings"]["brush_size"], 30.0)
        self.assertEqual(loaded["settings"]["stabilizer_mode"], "string")

    def test_npz_loads_without_enabling_pickle(self):
        self.engine.export_stroke_npz(self.path("s.npz"))
        with np.load(self.path("s.npz"), allow_pickle=False) as archive:
            self.assertEqual(json.loads(str(archive["settings"]))["hardness"], 0.72)

    def test_a_new_file_says_what_it_is_and_which_version_may_open_it(self):
        self.engine.export_stroke_npz(self.path("s.npz"))
        with np.load(self.path("s.npz"), allow_pickle=False) as archive:
            header = json.loads(str(archive["header"]))
        self.assertEqual(header["file_type"], "procedural-brush-stroke")
        self.assertEqual(header["schema_version"], 3)
        self.assertEqual(header["min_reader_version"], "0.1.0")
        self.assertEqual(BrushEngine.load_stroke_npz(self.path("s.npz"))["schema"], 3)

    def test_an_old_file_without_a_schema_is_refused_in_plain_words(self):
        np.savez_compressed(self.path("old.npz"), inputs=np.zeros((1, 6)),
                            settings=np.asarray(["{}"], dtype=object))
        with self.assertRaises(ValueError) as caught:
            BrushEngine.load_stroke_npz(self.path("old.npz"))
        self.assertIn("Old-format", str(caught.exception))


if __name__ == "__main__":
    unittest.main()
