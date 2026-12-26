"""How brightly the fire lights its surroundings, for every frame of the loop."""
import numpy as np

from fire.flames import average_brightness
from painting.levels import LEVELS

JUMPY_LEVEL_STARTS = (0.18, 0.5, 0.85)      # share of the frames that are darker than levels 1-3
JUMPY_RANDOMNESS = 0.55
SMOOTHING = ((-2, 1), (-1, 3), (0, 4), (1, 3), (2, 1))      # frame offset, weight


def jumpy_levels(heat_per_frame):
    """Four levels that follow the flames, with some randomness: a restless light."""
    brightness = average_brightness(heat_per_frame)
    count = len(brightness)
    brightness = (brightness - brightness.mean()) / brightness.std()
    brightness = brightness + np.random.default_rng(6).normal(size=count) * JUMPY_RANDOMNESS
    return np.digitize(_rank(brightness) / count, JUMPY_LEVEL_STARTS)


def smooth_levels(heat_per_frame):
    """Eight levels that follow the flames and never change by more than one step."""
    brightness = average_brightness(heat_per_frame)
    count = len(brightness)
    smoothed = sum(np.roll(brightness, offset) * weight for offset, weight in SMOOTHING)
    levels = (_rank(smoothed) / (count - 1) * (LEVELS - 1)).round().astype(int)
    for _ in range(99):                     # limit every frame to its neighbours plus one
        neighbours = np.minimum(np.roll(levels, 1), np.roll(levels, -1))
        levels = np.minimum(levels, neighbours + 1)
    return levels


def _rank(values):
    """Position of every value in the sorted order."""
    return np.argsort(np.argsort(values))
