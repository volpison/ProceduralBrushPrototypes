# SPDX-FileCopyrightText: 2026 Nick Volpison (aka Nelson Volpiano Neto) and contributors
# SPDX-License-Identifier: CC0-1.0

"""The radial alpha profile of one round dab (pure maths, no state)."""
from __future__ import annotations

import numpy as np


def radial_alpha(dist: np.ndarray, radius: float, hardness: float) -> np.ndarray:
    """Alpha 0..1 (before Flow and pressure) at each distance from the dab centre.

    The transition band is never narrower than 1 px, so hard brushes (and
    nearly-hard ones) are always anti-aliased and move smoothly instead of
    popping between pixels.
    """
    h = min(max(hardness, 0.0), 1.0)
    inner, outer = radius * h, radius
    if outer - inner <= 1.0:
        mid = 0.5 * (inner + outer)
        outer = mid + 0.5
        return np.clip(outer - dist, 0.0, 1.0)              # exact 1-px linear ramp
    t = np.clip((dist - inner) / (outer - inner), 0.0, 1.0)
    return 1.0 - t * t * (3.0 - 2.0 * t)                    # smoothstep falloff
