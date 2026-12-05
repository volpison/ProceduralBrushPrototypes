# SPDX-FileCopyrightText: 2026 Nick Volpison (aka Nelson Volpiano Neto) and contributors
# SPDX-License-Identifier: CC0-1.0

"""Behaviour of the brush engine: dab placement, accumulation, pressure, smoothing.

The engine imports NumPy and no Qt, so these tests need no display.
Run from the ProceduralBrushPrototype_Python folder:  python -m unittest discover -s tests
"""
import math
import unittest

import numpy as np

from brush_engine import BrushEngine

INK = 25  # the engine's default colour value; the sheet starts at 255


def coverage(engine):
    """Ink coverage 0..1 of every pixel (red channel of the default grey brush)."""
    return (255.0 - engine.buffer[..., 0].astype(float)) / (255.0 - INK)


def centroid(cov):
    ys, xs = np.mgrid[0:cov.shape[0], 0:cov.shape[1]]
    total = cov.sum()
    return (cov * (xs + 0.5)).sum() / total, (cov * (ys + 0.5)).sum() / total


def one_dab(x, y, size, hardness, width=200, height=200):
    e = BrushEngine(width, height)
    e.size, e.hardness = float(size), hardness
    e.begin_stroke(x, y)
    e.end_stroke()
    return e


def drag(engine, x0, x1, y, dx=5.0, dt=0.008, pressure=1.0):
    """A straight horizontal drag sampled like a pointer, ending at x1."""
    engine.begin_stroke(x0, y, pressure, t=0.0)
    x, k = x0 + dx, 1
    while x < x1:
        engine.add_point(x, y, pressure, t=dt * k)
        x, k = x + dx, k + 1
    engine.end_stroke(x1, y, pressure, t=dt * k)


class DabPlacement(unittest.TestCase):
    def test_dab_centre_of_mass_is_where_it_was_asked(self):
        for size in (9, 42):
            for hardness in (0.0, 0.3, 1.0):
                for x, y in ((100.0, 100.0), (100.25, 100.75), (100.5, 100.5), (100.9, 100.1)):
                    with self.subTest(size=size, hardness=hardness, at=(x, y)):
                        cx, cy = centroid(coverage(one_dab(x, y, size, hardness)))
                        self.assertAlmostEqual(cx, x, delta=0.01)
                        self.assertAlmostEqual(cy, y, delta=0.01)

    def test_moving_a_hard_line_by_a_fraction_changes_edge_pixels_gradually(self):
        columns = []
        for k in range(11):
            e = BrushEngine(300, 200)
            e.size, e.hardness = 20.0, 1.0
            drag(e, 60.0, 250.0, 100.0 + 0.1 * k)
            columns.append(e.buffer[:, 150, 0].astype(int))
        for a, b in zip(columns, columns[1:]):
            self.assertLess(np.abs(a - b).max(), 60)  # no pixel jumps from ink to white

    def test_a_stroke_cross_section_is_centred_on_the_path(self):
        for shift in (0.0, 0.3, 0.7):
            with self.subTest(shift=shift):
                e = BrushEngine(400, 200)
                e.size, e.hardness = 20.0, 0.72
                drag(e, 60.0, 340.0, 100.0 + shift)
                col = coverage(e)[:, 200]
                rows = np.arange(e.height) + 0.5
                self.assertAlmostEqual((col * rows).sum() / col.sum(), 100.0 + shift, delta=0.05)

    def test_dabs_are_spaced_evenly_along_a_straight_line(self):
        e = BrushEngine(400, 100)
        e.size, e.spacing, e.hardness = 20.0, 0.25, 1.0   # step = 5 px
        drag(e, 20.0, 300.0, 50.0, dx=7.0)
        xs = np.array([d[0] for d in e.last_dab_centres])
        self.assertGreater(len(xs), 40)
        np.testing.assert_allclose(np.diff(xs), 5.0, atol=1e-6)

    def test_spacing_never_goes_below_half_a_pixel(self):
        e = BrushEngine(100, 100)
        e.size, e.spacing = 1.0, 0.01
        self.assertEqual(e.step, 0.5)


class TinyHardBrush(unittest.TestCase):
    """A 1 px hard brush must keep partial coverage unless pixel snapping is chosen."""

    def stroke_levels(self, snap):
        e = BrushEngine(300, 200)
        e.size, e.hardness, e.snap_tiny_hard = 1.0, 1.0, snap
        e.begin_stroke(20.0, 100.3, t=0.0)
        for k in range(1, 47):
            x = 20.0 + 5.0 * k
            e.add_point(x, 100.3 + (x - 20.0) * 0.15, t=0.008 * k)
        e.end_stroke()
        cov = coverage(e)
        return len(np.unique(np.round(cov[cov > 0.004], 2)))

    def test_snapping_is_off_by_default(self):
        self.assertFalse(BrushEngine(10, 10).snap_tiny_hard)

    def test_without_snapping_the_line_is_anti_aliased(self):
        self.assertGreater(self.stroke_levels(snap=False), 10)

    def test_with_snapping_the_line_has_at_most_two_levels(self):
        self.assertLessEqual(self.stroke_levels(snap=True), 2)


class FlowOpacityAccumulation(unittest.TestCase):
    def core_value(self, **settings):
        e = BrushEngine(300, 100)
        e.size, e.hardness = 30.0, 1.0
        for name, value in settings.items():
            setattr(e, name, value)
        drag(e, 50.0, 250.0, 50.0)
        return int(e.buffer[50, 150, 0])

    def test_opacity_is_a_ceiling_for_the_whole_stroke(self):
        # half opacity over a white sheet: 255 - 0.5 * (255 - 25) = 140
        self.assertAlmostEqual(self.core_value(opacity=0.5), 140, delta=1)

    def test_overlapping_dabs_build_up_but_max_does_not(self):
        buildup = self.core_value(flow=0.3, accum_mode="buildup")
        biggest = self.core_value(flow=0.3, accum_mode="max")
        self.assertAlmostEqual(biggest, 255 - 0.3 * 230, delta=1)  # one dab's worth
        self.assertLess(buildup, biggest)                          # darker: layers add up

    def test_the_sheet_is_returned_untouched_where_nothing_was_painted(self):
        e = one_dab(100.0, 100.0, 10, 1.0)
        self.assertEqual(int(e.buffer[0, 0, 0]), 255)
        self.assertEqual(int(e.buffer[199, 199, 3]), 255)


class Pressure(unittest.TestCase):
    def thickness_and_darkest(self, pressure_size, pressure_opacity, pressure):
        e = BrushEngine(300, 100)
        e.size, e.hardness = 30.0, 1.0
        e.pressure_size, e.pressure_opacity = pressure_size, pressure_opacity
        drag(e, 30.0, 250.0, 50.0, pressure=pressure)
        col = e.buffer[:, 140, 0].astype(float)
        return int((col < 250).sum()), int(col.min())

    def test_pressure_size_and_pressure_opacity_are_independent(self):
        self.assertEqual(self.thickness_and_darkest(False, False, 0.5), (30, 25))
        thick, darkest = self.thickness_and_darkest(True, False, 0.5)
        self.assertEqual((thick, darkest), (18, 25))          # smaller, still full ink
        thick, darkest = self.thickness_and_darkest(False, True, 0.5)
        self.assertEqual(thick, 30)                           # same size ...
        self.assertGreater(darkest, 25)                       # ... a little lighter

    def test_full_pressure_gives_the_same_result_whatever_the_switches(self):
        results = {self.thickness_and_darkest(a, b, 1.0) for a in (False, True) for b in (False, True)}
        self.assertEqual(len(results), 1)

    def test_dab_records_follow_the_switches(self):
        e = BrushEngine(300, 100)
        e.size, e.flow = 30.0, 0.8
        drag(e, 30.0, 120.0, 50.0, pressure=0.5)
        _x, _y, _p, diameter, dab_alpha, _peak, _t = e.last_dab_centres[3]
        self.assertAlmostEqual(diameter, 30 * (0.18 + 0.82 * 0.5), places=6)
        self.assertAlmostEqual(dab_alpha, 0.8 * 0.5, places=6)


class Smoothing(unittest.TestCase):
    def run_drag(self, strength, hz, mode="string", catch_up=True, speed=600.0, duration=0.5):
        e = BrushEngine(900, 200)
        e.size, e.hardness = 20.0, 1.0
        e.stabilizer, e.stabilizer_mode, e.stabilizer_catch_up = strength, mode, catch_up
        dt = 1.0 / hz
        n = int(duration * hz)
        e.begin_stroke(50.0, 100.0, t=0.0)
        mid = None
        for k in range(1, n + 1):
            e.add_point(50.0 + speed * dt * k, 100.0, t=dt * k)
            if k == n // 2:
                mid = e._raw_pts[-1][0] - e._pts[-1][0]   # the lag in the middle of the stroke
        lift = 50.0 + speed * dt * n
        e.end_stroke(lift, 100.0, t=dt * n + dt)
        inked = np.where(e.buffer[100, :, 0] < 128)[0]
        return mid, lift - (inked.max() + 1 - e.size / 2)

    def test_the_string_lag_is_the_rope_whatever_the_device_rate(self):
        for hz in (60, 125, 250, 1000):
            with self.subTest(hz=hz):
                lag, _ = self.run_drag(0.7, hz)
                self.assertAlmostEqual(lag, 0.7 * 80.0, delta=0.5)

    def test_the_low_pass_lag_hardly_depends_on_the_device_rate(self):
        lags = [self.run_drag(0.7, hz, mode="lowpass")[0] for hz in (60, 125, 250, 1000)]
        self.assertLess(max(lags) - min(lags), 6.0)

    def test_the_stroke_ends_where_the_pen_was_lifted_when_catching_up(self):
        for mode in ("string", "lowpass"):
            for hz in (60, 1000):
                with self.subTest(mode=mode, hz=hz):
                    _, short_by = self.run_drag(1.0, hz, mode=mode, catch_up=True)
                    self.assertLess(abs(short_by), 3.0)

    def test_without_catch_up_the_stroke_stops_at_the_smoothed_tip(self):
        _, short_by = self.run_drag(1.0, 125, catch_up=False)
        self.assertGreater(short_by, 60.0)

    def test_a_stroke_shorter_than_the_rope_is_still_drawn_with_catch_up(self):
        for catch_up, expect_long in ((True, True), (False, False)):
            with self.subTest(catch_up=catch_up):
                e = BrushEngine(300, 100)
                e.size, e.hardness = 6.0, 1.0
                e.stabilizer, e.stabilizer_catch_up = 1.0, catch_up
                e.begin_stroke(50.0, 50.0, t=0.0)
                for k in range(1, 8):
                    e.add_point(50.0 + 3.0 * k, 50.0, t=0.008 * k)
                e.end_stroke(71.0, 50.0, t=0.06)
                width = int((e.buffer[50, :, 0] < 128).sum())
                self.assertEqual(width > 20, expect_long)

    def test_no_smoothing_keeps_the_raw_path(self):
        e = BrushEngine(300, 100)
        drag(e, 30.0, 200.0, 50.0)
        raw = [p[:2] for p in e.last_input_pts]
        stabilized = [p[:2] for p in e.last_stabilized_pts]
        self.assertEqual(raw, stabilized)


class StrokeRecords(unittest.TestCase):
    def test_times_are_in_order_and_dabs_stay_inside_the_stroke(self):
        e = BrushEngine(300, 100)
        drag(e, 30.0, 250.0, 50.0)
        inputs = [p[5] for p in e.last_input_pts]
        dabs = [d[6] for d in e.last_dab_centres]
        self.assertEqual(inputs, sorted(inputs))
        self.assertEqual(dabs, sorted(dabs))
        self.assertLessEqual(dabs[-1], inputs[-1] + 1e-9)

    def test_a_dab_outside_the_sheet_is_recorded_and_changes_nothing(self):
        e = BrushEngine(50, 50)
        e.size = 10.0
        e.begin_stroke(-100.0, -100.0)
        e.end_stroke()
        self.assertEqual(len(e.last_dab_centres), 1)
        self.assertEqual(int(e.buffer.min()), 255)

    def test_clear_wipes_the_sheet_and_forgets_the_last_stroke(self):
        e = one_dab(100.0, 100.0, 20, 1.0)
        self.assertLess(int(e.buffer.min()), 255)
        e.clear()
        self.assertEqual(int(e.buffer.min()), 255)
        self.assertEqual(e.last_dab_centres, [])


if __name__ == "__main__":
    unittest.main()
