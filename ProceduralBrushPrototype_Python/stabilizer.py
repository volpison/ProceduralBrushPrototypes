# SPDX-FileCopyrightText: 2026 Nick Volpison (aka Nelson Volpiano Neto) and contributors
# SPDX-License-Identifier: CC0-1.0

"""Stroke smoothing: the drawing tip follows the pointer on a rope or through a low-pass.

Pure logic (data in, data out): the only state is the tip position and the time of
the previous update. See docs/technical/architecture.md.

  "string"  : the tip hangs on a rope of length  strength * STRING_MAX_PX
              (document px). The tip only moves when the pointer pulls the
              rope taut, so lag is bounded by the rope and does NOT depend
              on how many input events per second the device produces.
  "lowpass" : exponential low-pass with time constant
              strength * LOWPASS_MAX_S, driven by event timestamps
              (follow = 1 - exp(-dt / tau)), so it is also rate independent.
"""
from __future__ import annotations

import math

STRING_MAX_PX = 80.0     # rope length at 100 % strength (document px)
LOWPASS_MAX_S = 0.15     # time constant at 100 % strength (seconds)


class Stabilizer:
    def __init__(self):
        self.x = 0.0
        self.y = 0.0
        self.t = 0.0          # time of the previous update (s)

    def reset(self, x: float, y: float) -> None:
        """Start a stroke with the tip on the pointer."""
        self.x, self.y = x, y
        self.t = 0.0

    def step(self, x: float, y: float, ts: float, strength: float, mode: str) -> tuple[float, float]:
        """Move the tip toward the pointer (x, y) at time `ts` (seconds since stroke
        start) and return the tip. Strength 0 = identity."""
        s = min(max(strength, 0.0), 1.0)
        if s <= 1e-6:
            self.x, self.y = x, y
        elif mode == "lowpass":
            dt = max(ts - self.t, 0.0)
            follow = 1.0 - math.exp(-dt / (s * LOWPASS_MAX_S))
            self.x += (x - self.x) * follow
            self.y += (y - self.y) * follow
        else:  # "string"
            rope = s * STRING_MAX_PX
            dx, dy = x - self.x, y - self.y
            d = math.hypot(dx, dy)
            if d > rope:
                k = (d - rope) / d          # pull the tip until the rope is taut
                self.x += dx * k
                self.y += dy * k
        self.t = ts
        return self.x, self.y
