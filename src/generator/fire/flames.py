"""Simulates the fire.

The flames are not physics: a few tongues of fire with a fixed place and size
are bent and torn by layers of noise that rise faster than they do. Everything
that moves completes a whole number of cycles per loop, so that the last frame
is followed by the first one without a jump.
"""
from typing import NamedTuple

import numpy as np

from c64 import BROWN, ORANGE, YELLOW
from painting.canvas import DITHER, NO_LOG
from painting.noise import noise3

# The four levels of a pixel in the flames
NO_FIRE, LEVEL_RED, LEVEL_ORANGE, LEVEL_YELLOW = range(4)
HEAT_THRESHOLDS = (0.16, 0.47, 0.86)        # where the levels start
GLOW_THRESHOLDS = (0.10, 0.17, 0.27)        # the same for the glow on the logs

REFERENCE_FRAMES = 90                       # all cycle counts are meant for a loop this long


class Tongue(NamedTuple):
    """One of the flames that make up the fire."""

    x: float                                # -1 is the left edge of the window, 1 the right one
    width: float
    height: float
    cycles: int                             # how often it pulsates per loop
    phase: float


TONGUES = (
    Tongue(-0.68, 0.15, 0.36, 5, 0.60),
    Tongue(0.70, 0.14, 0.38, 7, 0.20),
    Tongue(-0.52, 0.20, 0.50, 6, 0.10),
    Tongue(-0.27, 0.24, 0.76, 3, 0.55),
    Tongue(0.03, 0.29, 0.98, 2, 0.00),
    Tongue(0.31, 0.23, 0.80, 5, 0.35),
    Tongue(0.55, 0.19, 0.52, 3, 0.80),
    Tongue(-0.10, 0.17, 0.70, 7, 0.40),
    Tongue(0.17, 0.17, 0.72, 4, 0.75))


class Loop:
    """A loop of the given length. Shorter loops get fewer cycles, so the speed stays the same."""

    def __init__(self, frame_count):
        self.frame_count = frame_count

    def cycles(self, count):
        """Scale a number of cycles to the length of this loop; always a whole number."""
        return max(1, round(count * self.frame_count / REFERENCE_FRAMES))


def simulate(scene, frame_count, keep_scenery):
    """Returns the frames and, for every frame, the raw heat.

    Frames have the size of the scene's window and contain the levels defined
    above. With keep_scenery, the logs only glow where flames are in front of
    them, not on their own.
    """
    window, shape, loop = scene.window, scene.flames, Loop(frame_count)
    dither = DITHER[window.area] - 0.5
    logs = scene.canvas.logs[window.area]
    is_log = logs != NO_LOG
    log_level = np.zeros(16, int)           # bark and cuts, in the colours of the fire
    log_level[[BROWN, ORANGE, YELLOW]] = LEVEL_RED, LEVEL_ORANGE, LEVEL_YELLOW

    frames, heat_per_frame = [], []
    for number in range(frame_count):
        time = number / frame_count
        heat = _flame_heat(time, loop, window, shape)
        frame = _count_exceeded(heat + dither * 0.10, HEAT_THRESHOLDS)
        glow = _count_exceeded(_log_glow(time, loop, window, shape) + dither * 0.03,
                               GLOW_THRESHOLDS)
        if keep_scenery:
            glow = glow * (frame > 0)
        frame[is_log] = np.where(glow > 0, glow, log_level[logs])[is_log]
        frames.append(frame)
        heat_per_frame.append(heat)
    return np.array(frames), heat_per_frame


def average_brightness(heat_per_frame):
    """The mean level of every frame."""
    return np.array([_count_exceeded(heat, HEAT_THRESHOLDS).mean() for heat in heat_per_frame])


def _count_exceeded(values, thresholds):
    return sum((values > threshold).astype(int) for threshold in thresholds)


def _flame_heat(time, loop, window, shape):
    """Heat of every pixel; time goes from 0 to 1."""
    cycles, angle, seed = loop.cycles, 2 * np.pi * time, shape.seed
    x = (((np.arange(window.width) + 0.5) * 2 - window.width) / window.width)[None, :]
    ground = window.height - 6              # the flames start 6 lines above the bottom
    height = ((ground - np.arange(window.height) - 0.5) / ground)[:, None]
    x, height = np.broadcast_arrays(x, height)

    def turbulence(scale_x, scale_y, offset_x, rise, change, period_x, noise_seed):
        """Noise that rises and changes; both are given in noise cells per loop."""
        rise, change = cycles(rise), cycles(change)
        return noise3(x * scale_x + offset_x, height * scale_y - time * rise + 90,
                      time * change + 0 * height, period_x, rise, change, noise_seed)

    large = turbulence(2.0, 2.0, 20, 12, 8, 40, seed)
    medium = turbulence(4.2, 3.2, 20, 21, 10, 40, seed + 1)
    small = turbulence(9, 5.8, 30, 35, 12, 60, seed + 2)

    sway = (0.09 * np.sin(cycles(2) * angle + 2.2 * height) * height
            + 0.05 * np.sin(cycles(5) * angle - 5 * height) * height
            + 0.04 * np.sin(cycles(3) * angle + 1.0) * height)
    bent_x = (x + sway + (large * 0.30 + medium * 0.10) * (0.15 + height)) / shape.width

    heat = np.zeros_like(bent_x) - 1
    for tongue in TONGUES:
        top = shape.height * tongue.height * (
            1 + 0.13 * np.sin(cycles(tongue.cycles) * angle + 6.28 * tongue.phase)
            + 0.07 * np.sin(cycles(tongue.cycles + 3) * angle + 9 * tongue.phase))
        position = np.clip(height / top, 0, 1.5)        # 0 at the ground, 1 at the tip
        belly = 1 + 0.35 * np.sin(np.pi * np.clip(position * 1.3, 0, 1))
        width = tongue.width * (np.clip(1 - position, 0, 1) ** 0.62) * belly + 0.03
        tongue_heat = (1 - position) * 0.75 + 0.55 - ((bent_x - tongue.x) / width) ** 2 * 0.62
        tongue_heat = np.where(position > 1.12, -1, tongue_heat)
        heat = np.logaddexp(heat * 7, tongue_heat * 7) / 7      # a maximum with soft edges
    heat = heat + medium * 0.55 * (0.35 + height) + small * 0.38 * (0.3 + height) - 0.10 * height

    # Let the fire end before it reaches the edges of the window
    highest = min(1, 0.90 * shape.height + 0.04)
    from_side = np.abs(x)
    return heat - (np.clip(from_side - 0.80 * min(1, shape.width + 0.02), 0, 1) * 5
                   + np.clip(0.17 - height, 0, 1) * np.clip((from_side - 0.5) * 4, 0, 1) * 7
                   + np.clip(height - highest, 0, 1) * 12)


def _log_glow(time, loop, window, shape):
    """Glow that wanders over the logs."""
    cycles, seed = loop.cycles, shape.seed + 70
    x = np.arange(window.width)[None, :]
    y = (np.arange(window.height) + window.y)[:, None]
    rise, change = cycles(15), cycles(8)
    coarse = noise3(x / 9.0 + 3, y / 20.0 + time * rise + 5, time * change + 0.0 * y,
                    40, rise, change, seed)
    rise, change = cycles(25), cycles(10)
    fine = noise3(x / 5.0 + 3, y / 11.0 + time * rise + 5, time * change + 0.0 * y,
                  60, rise, change, seed + 1)
    from_middle = np.abs(x - window.width / 2) / (window.width * 0.42 * shape.width)
    from_bottom = (y - (window.y + window.height - 10)) / 14.0
    return (coarse + 0.45 * fine - 0.10 - np.clip(from_middle - 0.7, 0, 1)
            - np.clip(from_bottom, 0, 1) * 0.9)
