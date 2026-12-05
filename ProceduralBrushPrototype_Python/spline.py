# SPDX-FileCopyrightText: 2026 Nick Volpison (aka Nelson Volpiano Neto) and contributors
# SPDX-License-Identifier: CC0-1.0

"""Centripetal Catmull-Rom spline sampling (pure maths, no state)."""
from __future__ import annotations

import math

import numpy as np


def centripetal_catmull_rom(p0, p1, p2, p3, n, alpha=0.5):
    """Sample the p1->p2 span of a centripetal Catmull-Rom spline.

    Returns (points[n, 2], u[n]) with u running 0..1 along the span.
    Centripetal parameterisation (alpha=0.5) avoids the overshoot, loops and
    cusps that the uniform version produces when mouse samples are unevenly
    spaced (fast flick followed by a slow move).
    """

    def knot(t, a, b):
        return t + max(math.hypot(b[0] - a[0], b[1] - a[1]), 1e-4) ** alpha

    t0 = 0.0
    t1 = knot(t0, p0, p1)
    t2 = knot(t1, p1, p2)
    t3 = knot(t2, p2, p3)

    t = np.linspace(t1, t2, n)[:, None]
    a1 = ((t1 - t) * p0 + (t - t0) * p1) / (t1 - t0)
    a2 = ((t2 - t) * p1 + (t - t1) * p2) / (t2 - t1)
    a3 = ((t3 - t) * p2 + (t - t2) * p3) / (t3 - t2)
    b1 = ((t2 - t) * a1 + (t - t0) * a2) / (t2 - t0)
    b2 = ((t3 - t) * a2 + (t - t1) * a3) / (t3 - t1)
    c = ((t2 - t) * b1 + (t - t1) * b2) / (t2 - t1)
    return c, (t[:, 0] - t1) / (t2 - t1)
