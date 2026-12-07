"""Shared illustrative scan trajectory, not a motor command profile."""

import math


PERIOD_SECONDS = 12.0
FRAMES_PER_SECOND = 12


def scan_angles(fraction):
    """Two azimuth turns with a smooth 5-to-85-to-5 degree elevation sweep."""
    phase = fraction % 1.0
    return 720 * phase, 5 + 80 * math.sin(math.pi * phase) ** 2
