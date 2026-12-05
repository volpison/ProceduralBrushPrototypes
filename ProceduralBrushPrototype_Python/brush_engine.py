# SPDX-FileCopyrightText: 2026 Nick Volpison (aka Nelson Volpiano Neto) and contributors
# SPDX-License-Identifier: CC0-1.0
#
# PUBLIC-DOMAIN DEDICATION
# 
# This project is dedicated to the public domain under CC0 1.0 Universal,
# to the extent permitted by law:
# https://creativecommons.org/publicdomain/zero/1.0/
# 
# The source code was generated primarily with the assistance of
# artificial intelligence. Human contributions, where copyrightable,
# are included in the dedication to the extent the relevant rights
# can be waived.
# 
# Third-party components, dependencies, and other materials may remain
# subject to their respective licenses and rights. See the relevant
# notices for details.
# 
# WARRANTY DISCLAIMER
# 
# THE SOFTWARE IS PROVIDED "AS IS" AND THE AUTHOR DISCLAIMS ALL
# WARRANTIES WITH REGARD TO THIS SOFTWARE INCLUDING ALL IMPLIED WARRANTIES
# OF MERCHANTABILITY AND FITNESS. IN NO EVENT SHALL THE AUTHOR BE LIABLE
# FOR ANY SPECIAL, DIRECT, INDIRECT, OR CONSEQUENTIAL DAMAGES OR ANY
# DAMAGES WHATSOEVER RESULTING FROM LOSS OF USE, DATA OR PROFITS, WHETHER IN
# AN ACTION OF CONTRACT, NEGLIGENCE OR OTHER TORTIOUS ACTION, ARISING OUT
# OF OR IN CONNECTION WITH THE USE OR PERFORMANCE OF THIS SOFTWARE.

"""Qt-free procedural brush engine with true sub-pixel dab placement.

Conventions
-----------
* Document space is continuous. Pixel (i, j) covers [i, i+1) x [j, j+1) and its
  CENTRE is at (i + 0.5, j + 0.5). A dab at document position (cx, cy) is
  therefore centred exactly under a cursor reported at (cx, cy).
* Dabs are evaluated analytically at their fractional centre (no pre-rendered
  tip, no rounding), so every sub-pixel offset gives a different, correct
  anti-aliased footprint.

Stroke model (Photoshop-like Flow vs Opacity)
---------------------------------------------
* Each dab adds ``dab_alpha * flow`` to a per-stroke float coverage buffer
  using "over" accumulation:  cov = cov + a * (1 - cov).
* The layer pixels are always recomputed from a snapshot taken at stroke
  start:  result = over(base, colour, cov * opacity).
  This avoids the 8-bit rounding drift of compositing each dab into a uint8
  buffer, and makes Opacity a true ceiling for the whole stroke.
"""
from __future__ import annotations

import math
import time

import numpy as np

import stroke_io
from dab_profile import radial_alpha
from spline import centripetal_catmull_rom
from stabilizer import LOWPASS_MAX_S, STRING_MAX_PX, Stabilizer  # noqa: F401  (re-exported)
from stroke_io import NPZ_SCHEMA_VERSION  # noqa: F401  (re-exported)

Rect = tuple[int, int, int, int]  # x0, y0, x1, y1 (document pixels, x1/y1 exclusive)


class BrushEngine:
    def __init__(self, width: int, height: int):
        self.width = width
        self.height = height
        self.buffer = np.full((height, width, 4), 255, dtype=np.uint8)  # RGBA

        # Brush parameters
        self.size = 42.0          # diameter in document pixels
        self.hardness = 0.72      # 0..1
        self.spacing = 0.13       # fraction of diameter
        self.flow = 1.0           # 0..1, per-dab
        self.opacity = 1.0        # 0..1, per-stroke ceiling
        self.color = (25, 25, 25)
        self.min_step = 0.5       # never space dabs closer than this (pixels)
        # Pencil-style pixel snapping for tiny hard brushes (size <= 1.5 px and
        # hardness >= 95%). OFF by default: snapping moves every dab to a pixel
        # centre, which removes all fractional coverage and turns the stroke into
        # a 1-bit, aliased line. Turn it on only to study that behaviour.
        self.snap_tiny_hard = False
        # How overlapping dabs combine inside one stroke:
        #   "buildup" = classic over  (cov + a*(1-cov))  — denser overlaps
        #   "max"     = cov = max(cov, a)                — no extra darkening
        self.accum_mode = "buildup"

        # Pressure dynamics, independent like Photoshop's Shape Dynamics (size)
        # and Transfer (opacity). With both off, pressure is recorded only.
        self.pressure_size = True       # pressure scales the dab diameter
        self.pressure_opacity = True    # pressure scales the dab alpha
        self.pressure_min_size = 0.18   # diameter fraction at pressure 0

        # Stroke smoothing. `stabilizer` is the strength, 0 (off) .. 1 (max).
        #   "string"  : the tip hangs on a rope of length  strength * STRING_MAX_PX
        #               (document px). The tip only moves when the pointer pulls the
        #               rope taut, so lag is bounded by the rope and does NOT depend
        #               on how many input events per second the device produces.
        #   "lowpass" : exponential low-pass with time constant
        #               strength * LOWPASS_MAX_S, driven by event timestamps
        #               (follow = 1 - exp(-dt / tau)), so it is also rate independent.
        # `stabilizer_catch_up`: on release the tip glides to the pointer so the
        # stroke ends where the pen was lifted (like Photoshop's "Catch-up on Stroke
        # End"). Off = the stroke stops wherever the tip happens to be.
        self.stabilizer = 0.0
        self.stabilizer_mode = "string"
        self.stabilizer_catch_up = True

        # Stroke state
        # Each input point: (x, y, pressure, tilt_x_deg, tilt_y_deg, t_s)
        self._active = False
        self._pts: list[tuple[float, float, float, float, float, float]] = []
        self._next_seg = 0
        self._carry = 0.0         # distance still to travel until the next dab
        self._base: np.ndarray | None = None
        self._cov: np.ndarray | None = None
        self._dirty: Rect | None = None

        # Debug / study: last completed stroke geometry
        # input (raw): (x, y, pressure, tilt_x, tilt_y, t_s)
        self.last_input_pts: list[tuple[float, float, float, float, float, float]] = []
        # stabilized path fed to spacing/dabs: (x, y, pressure, tilt_x, tilt_y, t_s)
        self.last_stabilized_pts: list[tuple[float, float, float, float, float, float]] = []
        # dabs: (x, y, pressure, diameter, dab_alpha, peak_alpha, t_s)
        self.last_dab_centres: list[tuple] = []
        self._dab_centres: list[tuple] = []
        self._raw_pts: list[tuple[float, float, float, float, float, float]] = []
        self._t0 = 0.0            # stroke start (seconds, same clock as event times)
        self._last_t = 0.0        # seconds since stroke start of the newest input
        self._stabilizer = Stabilizer()

    # ------------------------------------------------------------------
    @property
    def step(self) -> float:
        return max(self.size * self.spacing, self.min_step)

    def clear(self):
        self.buffer[:] = 255
        self._active = False
        self._base = None
        self._cov = None
        self._pts = []
        self._raw_pts = []
        self._dab_centres = []
        self.last_input_pts = []
        self.last_stabilized_pts = []
        self.last_dab_centres = []
        self._mark(0, 0, self.width, self.height)

    def take_dirty(self) -> Rect | None:
        d, self._dirty = self._dirty, None
        return d

    def _mark(self, x0, y0, x1, y1):
        d = self._dirty
        self._dirty = (x0, y0, x1, y1) if d is None else (
            min(d[0], x0), min(d[1], y0), max(d[2], x1), max(d[3], y1))

    # ------------------------------------------------------------------
    # Stroke API (all coordinates are continuous document coordinates)
    # ------------------------------------------------------------------
    def begin_stroke(self, x: float, y: float, pressure: float = 1.0,
                     tilt_x: float = 0.0, tilt_y: float = 0.0,
                     t: float | None = None):
        """`t` is the event time in seconds (any clock, only differences matter).
        If omitted, time.perf_counter() is used."""
        self._t0 = time.perf_counter() if t is None else t
        self._last_t = 0.0
        self._base = self.buffer.copy()
        self._cov = np.zeros((self.height, self.width), dtype=np.float32)
        self._stabilizer.reset(x, y)
        raw = (x, y, pressure, tilt_x, tilt_y, 0.0)
        self._raw_pts = [raw]
        self._pts = [raw]   # first point is never lagged
        self._next_seg = 0
        self._active = True
        self._dab_centres = []
        self._stamp(x, y, pressure, 0.0)
        self._carry = self.step

    def add_point(self, x: float, y: float, pressure: float = 1.0,
                  tilt_x: float = 0.0, tilt_y: float = 0.0,
                  t: float | None = None):
        if not self._active:
            return
        # Thin on raw motion so we keep the real pointer trail for debug
        if self._raw_pts:
            lx, ly = self._raw_pts[-1][0], self._raw_pts[-1][1]
            if math.hypot(x - lx, y - ly) < 1e-3:
                return
        now = time.perf_counter() if t is None else t
        ts = max(now - self._t0, self._last_t)
        self._last_t = ts
        self._raw_pts.append((x, y, pressure, tilt_x, tilt_y, ts))
        sx, sy = self._stabilizer.step(x, y, ts, self.stabilizer, self.stabilizer_mode)
        if self.stabilizer > 1e-6:
            px, py = self._pts[-1][0], self._pts[-1][1]
            if math.hypot(sx - px, sy - py) < 1e-9:
                return          # rope still slack: the tip did not move
        self._pts.append((sx, sy, pressure, tilt_x, tilt_y, ts))
        while len(self._pts) >= self._next_seg + 3:
            self._render_segment(self._next_seg)
            self._next_seg += 1

    def end_stroke(self, x: float | None = None, y: float | None = None,
                   pressure: float = 1.0, tilt_x: float = 0.0, tilt_y: float = 0.0,
                   t: float | None = None):
        if not self._active:
            return
        if x is not None and y is not None:
            self.add_point(x, y, pressure, tilt_x, tilt_y, t)
        if self.stabilizer > 1e-6 and self.stabilizer_catch_up:
            self._catch_up()
        while self._next_seg + 1 < len(self._pts):
            self._render_segment(self._next_seg)
            self._next_seg += 1
        self._active = False
        self._base = None
        self._cov = None
        self.last_input_pts = list(self._raw_pts)
        self.last_stabilized_pts = list(self._pts)
        self.last_dab_centres = list(self._dab_centres)
        self._pts = []
        self._raw_pts = []
        self._dab_centres = []

    def _catch_up(self):
        """Glide the tip in a straight line to the last raw pointer position."""
        tx, ty = self._pts[-1][0], self._pts[-1][1]
        gx, gy, pr, tix, tiy, ts = self._raw_pts[-1]
        dist = math.hypot(gx - tx, gy - ty)
        if dist < 1e-3:
            return
        n = max(1, math.ceil(dist / 8.0))       # a point every <= 8 px keeps the
        for k in range(1, n + 1):               # spline close to the straight line
            f = k / n
            self._pts.append((tx + (gx - tx) * f, ty + (gy - ty) * f, pr, tix, tiy, ts))

    # ------------------------------------------------------------------
    # Spline -> evenly spaced dabs
    # ------------------------------------------------------------------
    def _render_segment(self, i: int):
        pts = self._pts
        p1 = np.array(pts[i][:2], dtype=np.float64)
        p2 = np.array(pts[i + 1][:2], dtype=np.float64)
        # Mirror the missing neighbour at stroke start/end: clean end tangents.
        p0 = np.array(pts[i - 1][:2], dtype=np.float64) if i > 0 else 2 * p1 - p2
        p3 = (np.array(pts[i + 2][:2], dtype=np.float64)
              if i + 2 < len(pts) else 2 * p2 - p1)
        pr1, pr2 = pts[i][2], pts[i + 1][2]  # pressure
        t1, t2 = pts[i][5], pts[i + 1][5]    # seconds since stroke start

        chord = float(np.hypot(*(p2 - p1)))
        if chord < 1e-9:
            return

        step = self.step
        n = int(min(max(math.ceil(chord / (step * 0.25)), 8), 4096)) + 1
        curve, u = centripetal_catmull_rom(p0, p1, p2, p3, n)

        # Arc length along the sampled curve, then place dabs at exact
        # multiples of `step` by interpolating *between* samples. The leftover
        # distance (`_carry`) rolls over into the next span, so spacing stays
        # uniform across span boundaries.
        seg = np.hypot(np.diff(curve[:, 0]), np.diff(curve[:, 1]))
        cum = np.concatenate(([0.0], np.cumsum(seg)))
        total = float(cum[-1])
        if total < 1e-9:
            return
        if self._carry > total:
            self._carry -= total
            return

        s = np.arange(self._carry, total + 1e-9, step)
        if s.size == 0:
            self._carry -= total
            return
        xs = np.interp(s, cum, curve[:, 0])
        ys = np.interp(s, cum, curve[:, 1])
        us = np.interp(s, cum, u)
        ps = pr1 + (pr2 - pr1) * us
        ts = t1 + (t2 - t1) * us        # a dab inherits the time the pen passed it
        for x, y, p, t in zip(xs, ys, ps, ts):
            self._stamp(float(x), float(y), float(p), float(t))
        self._carry = float(s[-1]) + step - total

    # ------------------------------------------------------------------
    # One dab, evaluated analytically at a fractional centre
    # ------------------------------------------------------------------
    def _stamp(self, cx: float, cy: float, pressure: float, t: float = 0.0):
        if self._cov is None or self._base is None:
            return
        pressure = min(max(pressure, 0.0), 1.0)
        if self.pressure_size:
            m = self.pressure_min_size
            diameter = self.size * (m + (1.0 - m) * pressure)
        else:
            diameter = self.size

        # Tiny hard pencil path (only when user enables Snap 1px).
        tiny_hard = (
            self.snap_tiny_hard and self.size <= 1.5 and self.hardness >= 0.95
        )
        if tiny_hard:
            cx = math.floor(cx) + 0.5   # snap to the pixel centre
            cy = math.floor(cy) + 0.5

        dab_alpha = self.flow * (pressure if self.pressure_opacity else 1.0)
        # Record for debug overlay / CSV (after snap so we see the real centre used).
        # peak_alpha (index 5) is filled in below once the profile is evaluated.
        rec = [cx, cy, pressure, diameter, dab_alpha, 0.0, t]
        self._dab_centres.append(rec)

        r = diameter * 0.5
        if r < 0.05:
            return

        reach = r + 1.5  # radius + anti-alias margin
        x0 = max(0, math.floor(cx - reach))
        x1 = min(self.width, math.ceil(cx + reach))
        y0 = max(0, math.floor(cy - reach))
        y1 = min(self.height, math.ceil(cy + reach))
        if x0 >= x1 or y0 >= y1:
            return

        # Distance from each PIXEL CENTRE (i + 0.5) to the fractional dab centre.
        dx = (np.arange(x0, x1) + 0.5 - cx).astype(np.float32)
        dy = (np.arange(y0, y1) + 0.5 - cy).astype(np.float32)[:, None]
        dist = np.sqrt(dx * dx + dy * dy)

        # Radial profile (see dab_profile.py), then Flow and pressure.
        alpha = radial_alpha(dist, r, self.hardness)
        alpha *= dab_alpha
        rec[5] = float(alpha.max())

        # Accumulate stroke coverage, then recomposite this ROI from the snapshot.
        # When Snap 1px is active, force Max so repeated hits on the same pixel
        # still respect Flow instead of racing to full opacity under Build-up.
        cov = self._cov[y0:y1, x0:x1]
        use_max = (self.accum_mode == "max") or tiny_hard
        if use_max:
            np.maximum(cov, alpha, out=cov)
        else:
            # classic build-up (Photoshop-style "over")
            cov += alpha * (1.0 - cov)
        e = (cov * self.opacity)[..., None]

        base = self._base[y0:y1, x0:x1].astype(np.float32)
        ba = base[..., 3:4] * (1.0 / 255.0)
        out_a = e + ba * (1.0 - e)
        col = np.asarray(self.color, dtype=np.float32)
        rgb = (col * e + base[..., :3] * ba * (1.0 - e)) / np.maximum(out_a, 1e-6)

        out = self.buffer[y0:y1, x0:x1]
        out[..., :3] = np.clip(rgb + 0.5, 0, 255).astype(np.uint8)
        out[..., 3] = np.clip(out_a[..., 0] * 255.0 + 0.5, 0, 255).astype(np.uint8)
        self._mark(x0, y0, x1, y1)

    def export_stroke_csv(self, path: str) -> bool:
        """Write last stroke input samples, smoothed path and dab records to CSV.

        Returns False (and writes nothing) when there is no stroke yet.
        The columns are described in docs/technical/file-format.md.
        """
        if not self.last_input_pts and not self.last_dab_centres:
            return False
        meta = [self.size, self.hardness, self.spacing, self.flow,
                self.opacity, self.accum_mode,
                int(self.pressure_size), int(self.pressure_opacity),
                int(self.snap_tiny_hard), self.stabilizer,
                self.stabilizer_mode, int(self.stabilizer_catch_up)]
        stroke_io.write_csv(path, self.last_input_pts, self.last_stabilized_pts,
                            self.last_dab_centres, meta)
        return True

    def export_stroke_npz(self, path: str) -> bool:
        """Write last stroke as a compressed NPZ that loads WITHOUT pickle.

        Returns False (and writes nothing) when there is no stroke yet.
        Read it back with BrushEngine.load_stroke_npz(path).
        """
        if not self.last_input_pts and not self.last_dab_centres:
            return False
        settings = {
            "brush_size": float(self.size),
            "hardness": float(self.hardness),
            "spacing": float(self.spacing),
            "flow": float(self.flow),
            "opacity": float(self.opacity),
            "accum_mode": str(self.accum_mode),
            "pressure_size": bool(self.pressure_size),
            "pressure_opacity": bool(self.pressure_opacity),
            "pressure_min_size": float(self.pressure_min_size),
            "snap_tiny_hard": bool(self.snap_tiny_hard),
            "stabilizer": float(self.stabilizer),
            "stabilizer_mode": str(self.stabilizer_mode),
            "stabilizer_catch_up": bool(self.stabilizer_catch_up),
            "min_step": float(self.min_step),
            "color": [int(c) for c in self.color],
        }
        stroke_io.write_npz(path, self.last_input_pts, self.last_stabilized_pts,
                            self.last_dab_centres, settings)
        return True

    @staticmethod
    def load_stroke_npz(path: str) -> dict:
        """Load a stroke written by export_stroke_npz (pickle is never enabled).

        Returns {"inputs", "stabilized", "dabs": ndarrays, "settings": dict,
        "schema": int}.
        """
        return stroke_io.read_npz(path)
