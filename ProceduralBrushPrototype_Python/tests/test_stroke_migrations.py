# SPDX-FileCopyrightText: 2026 Nick Volpison (aka Nelson Volpiano Neto) and contributors
# SPDX-License-Identifier: CC0-1.0

"""Compatibility of stroke files: older files open, newer or foreign files are refused clearly.

The files of older versions are built here by hand, exactly as that version wrote them,
so a migration step can never be edited by accident without a test failing.
"""
import json
import os
import tempfile
import unittest

import numpy as np

import stroke_io
from brush_engine import BrushEngine
from stroke_io import StrokeFileError
from stroke_migrations import CURRENT_SCHEMA, migrate

INPUTS = np.array([[10.5, 20.25, 0.5, 1.0, -2.0, 0.0], [12.5, 21.0, 0.6, 1.0, -2.0, 0.008]])
DABS = np.array([[10.5, 20.25, 0.5, 21.0, 0.5, 0.49, 0.0]])
SETTINGS = {"brush_size": 42.0, "hardness": 0.72, "stabilizer_mode": "string"}


class StrokeFileCompatibility(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)

    def path(self, name):
        return os.path.join(self.folder.name, name)

    @staticmethod
    def bytes_of(path):
        with open(path, "rb") as f:        # closed at once: Windows cannot delete an open file
            return f.read()

    def write_v2(self, name="v2.npz"):
        """A version 2 file, as the second prototype build wrote it."""
        np.savez_compressed(self.path(name), inputs=INPUTS, stabilized=INPUTS, dabs=DABS,
                            schema=np.int64(2), settings=np.array(json.dumps(SETTINGS)))
        return self.path(name)

    def write_future(self, header, settings=None, **extra_arrays):
        """A file from a later version: its own header and content."""
        np.savez_compressed(self.path("future.npz"), inputs=INPUTS, stabilized=INPUTS, dabs=DABS,
                            header=np.array(json.dumps(header)),
                            settings=np.array(json.dumps(settings or SETTINGS)), **extra_arrays)
        return self.path("future.npz")

    def good_header(self, **changes):
        return {"file_type": "procedural-brush-stroke", "schema_version": 4,
                "min_reader_version": "0.1.0", **changes}

    # ---- older files open ------------------------------------------------
    def test_a_version_2_file_opens_and_is_migrated_to_the_current_version(self):
        doc = BrushEngine.load_stroke_npz(self.write_v2())
        self.assertEqual(doc["schema"], CURRENT_SCHEMA)
        self.assertEqual(doc["header"]["file_type"], "procedural-brush-stroke")
        np.testing.assert_array_equal(doc["inputs"], INPUTS)
        np.testing.assert_array_equal(doc["dabs"], DABS)
        self.assertEqual(doc["settings"], SETTINGS)

    def test_migrating_a_current_document_changes_nothing(self):
        doc = {"header": {"schema_version": CURRENT_SCHEMA}, "settings": {"a": 1}}
        self.assertEqual(migrate(json.loads(json.dumps(doc))), doc)

    def test_every_step_moves_the_version_up_by_exactly_one(self):
        from stroke_migrations import MIGRATIONS
        self.assertEqual(sorted(MIGRATIONS), list(range(2, CURRENT_SCHEMA)))   # no gaps
        for version, step in MIGRATIONS.items():
            with self.subTest(step=version):
                doc = {"header": {"schema_version": version}}
                self.assertEqual(step(doc)["header"]["schema_version"], version + 1)

    def test_a_step_that_does_not_advance_is_reported_instead_of_looping(self):
        import stroke_migrations
        original = stroke_migrations.MIGRATIONS[2]
        stroke_migrations.MIGRATIONS[2] = lambda doc: doc
        self.addCleanup(stroke_migrations.MIGRATIONS.__setitem__, 2, original)
        with self.assertRaises(RuntimeError):
            migrate({"header": {"schema_version": 2}})

    def test_the_old_pickled_version_1_file_is_refused_with_what_to_do(self):
        np.savez_compressed(self.path("v1.npz"), inputs=INPUTS,
                            settings=np.asarray([json.dumps(SETTINGS)], dtype=object))
        with self.assertRaises(StrokeFileError) as caught:
            BrushEngine.load_stroke_npz(self.path("v1.npz"))
        self.assertIn("Re-export", str(caught.exception))

    # ---- foreign and damaged files are refused -----------------------------
    def test_a_file_of_another_kind_is_refused(self):
        other = self.write_future(self.good_header(file_type="recipe-book"))
        with self.assertRaises(StrokeFileError) as caught:
            BrushEngine.load_stroke_npz(other)
        self.assertIn("not a stroke file", str(caught.exception))

    def test_an_archive_that_is_not_a_stroke_is_refused(self):
        np.savez_compressed(self.path("x.npz"), pictures=np.zeros((3, 3)))
        with self.assertRaises(StrokeFileError) as caught:
            BrushEngine.load_stroke_npz(self.path("x.npz"))
        self.assertIn("not a stroke file", str(caught.exception))

    def test_text_or_a_single_array_is_refused(self):
        with open(self.path("t.npz"), "w", encoding="utf-8") as f:
            f.write("hello")
        np.save(self.path("a.npy"), np.zeros(3))
        for name in ("t.npz", "a.npy"):
            with self.subTest(file=name), self.assertRaises(StrokeFileError):
                BrushEngine.load_stroke_npz(self.path(name))

    def test_a_file_with_a_missing_part_is_refused(self):
        np.savez_compressed(self.path("m.npz"), inputs=INPUTS,
                            header=np.array(json.dumps(self.good_header())),
                            settings=np.array(json.dumps(SETTINGS)))
        with self.assertRaises(StrokeFileError) as caught:
            BrushEngine.load_stroke_npz(self.path("m.npz"))
        self.assertIn("incomplete", str(caught.exception))

    # ---- newer files ------------------------------------------------------
    def test_a_file_that_needs_a_newer_program_is_refused_and_left_alone(self):
        newer = self.write_future(self.good_header(min_reader_version="9.1.0"))
        before = self.bytes_of(newer)
        with self.assertRaises(StrokeFileError) as caught:
            BrushEngine.load_stroke_npz(newer)
        message = str(caught.exception)
        self.assertIn("9.1.0", message)
        self.assertIn("Update the program", message)
        self.assertEqual(self.bytes_of(newer), before)

    def test_a_newer_file_that_only_added_things_opens(self):
        path = self.write_future(self.good_header(), future_array=np.arange(3.0))
        doc = BrushEngine.load_stroke_npz(path)
        self.assertEqual(doc["schema"], 4)
        np.testing.assert_array_equal(doc["inputs"], INPUTS)

    def test_what_a_newer_version_added_is_kept_when_the_stroke_is_written_back(self):
        path = self.write_future(self.good_header(future_field="kept", min_reader_version="0.1.0"),
                                 settings={**SETTINGS, "roundness": 0.5},
                                 future_array=np.arange(3.0))
        doc = BrushEngine.load_stroke_npz(path)
        stroke_io.write_npz(self.path("back.npz"), doc["inputs"].tolist(), doc["stabilized"].tolist(),
                            doc["dabs"].tolist(), doc["settings"],
                            header_extra=doc["header"], extra_arrays=doc["extra_arrays"])
        again = BrushEngine.load_stroke_npz(self.path("back.npz"))
        self.assertEqual(again["header"]["future_field"], "kept")
        self.assertEqual(again["settings"]["roundness"], 0.5)
        np.testing.assert_array_equal(again["extra_arrays"]["future_array"], np.arange(3.0))
        self.assertEqual(again["schema"], 4)          # still says it holds version 4 content

    def test_a_garbled_version_number_is_refused_in_plain_words(self):
        path = self.write_future(self.good_header(min_reader_version="soon"))
        with self.assertRaises(StrokeFileError) as caught:
            BrushEngine.load_stroke_npz(path)
        self.assertIn("export the stroke again", str(caught.exception))


if __name__ == "__main__":
    unittest.main()
