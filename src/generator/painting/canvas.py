"""The picture and the tools to paint on it.

Shapes are given in hires coordinates, 320 x 200, so that a circle has the same
radius in both directions. The picture itself has 160 x 200 pixels.
"""
from dataclasses import dataclass

import numpy as np
from PIL import Image, ImageDraw

from c64 import CELL_HEIGHT, CELL_WIDTH, HEIGHT, WIDTH
from painting.noise import noise3

# For every pixel: its row and column, and the hires coordinates of its centre
ROW, COLUMN = np.mgrid[0:HEIGHT, 0:WIDTH]
X = COLUMN * 2 + 1.0
Y = ROW + 0.5
MIDDLE_COLUMN = (WIDTH - 1) / 2

# Ordered dithering: a value between 0 and 1 becomes a pattern of dots by
# comparing it with these thresholds.
BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16 + 1 / 32
DITHER = BAYER[ROW % 4, COLUMN % 4]

# Irregular spots that make stone, brick and grass look less clean
GRAIN = noise3(COLUMN / 3.0 + 2, ROW / 2.5 + 3, 0 * COLUMN, 64, 90, 1, 90)

NO_LOG = -1


class Canvas:
    """A picture in colour codes, with a separate layer for the burning logs.

    The logs are kept apart because the flames dance in front of them and need
    to know where they are.
    """

    def __init__(self):
        self.pixels = np.zeros((HEIGHT, WIDTH), int)
        self.logs = np.full((HEIGHT, WIDTH), NO_LOG)

    def fill(self, mask, colour):
        """Paint the pixels in the mask. The colour may be an array with one colour per pixel."""
        self.pixels[mask] = colour[mask] if isinstance(colour, np.ndarray) else colour

    def rectangle(self, left, top, right, bottom, colour):
        """Paint everything between the four edges."""
        self.fill((X > left) & (X < right) & (Y > top) & (Y < bottom), colour)

    def ellipse(self, x, y, radius_x, radius_y, colour):
        """Paint an ellipse around the centre (x, y)."""
        self.fill(ellipse_mask(x, y, radius_x, radius_y), colour)

    def polygon(self, points, colour):
        """Paint the area inside a list of (x, y) corners."""
        self.fill(polygon_mask(points), colour)

    def line(self, x0, y0, x1, y1, half_width, colour):
        """A straight line with round ends."""
        length = np.hypot(x1 - x0, y1 - y0) + 1e-9
        along = np.clip(((X - x0) * (x1 - x0) + (Y - y0) * (y1 - y0)) / length / length, 0, 1)
        distance = np.hypot((X - x0 - along * (x1 - x0)), Y - y0 - along * (y1 - y0))
        self.fill(distance < half_width, colour)

    def logs_to_picture(self, where=True):
        """Copy the logs into the picture, optionally only inside a mask."""
        mask = (self.logs != NO_LOG) & where
        self.pixels[mask] = self.logs[mask]


def ellipse_mask(x, y, radius_x, radius_y):
    """The pixels inside an ellipse."""
    return ((X - x) / radius_x) ** 2 + ((Y - y) / radius_y) ** 2 < 1


def polygon_mask(points):
    """Drawn at twice the hires resolution, then sampled at the pixel centres."""
    image = Image.new('1', (WIDTH * 4, HEIGHT * 2))
    ImageDraw.Draw(image).polygon([(x * 2, y * 2) for x, y in points], fill=1)
    return np.array(image)[1::2, 2::4]


def dither_ramp(value, ramp):
    """Turn values from 0 to 1 into the colours of a ramp, dithered where it is in between."""
    position = np.clip(value, 0, 0.999) * (len(ramp) - 1)
    step = np.floor(position).astype(int)
    return np.array(ramp)[np.minimum(step + ((position - step) > DITHER), len(ramp) - 1)]


@dataclass(frozen=True)
class FireWindow:
    """The part of the screen in which flames are drawn, in character cells."""
    left: int
    top: int
    columns: int
    rows: int

    @property
    def x(self):
        """Leftmost pixel column."""
        return self.left * CELL_WIDTH

    @property
    def y(self):
        """Topmost pixel row."""
        return self.top * CELL_HEIGHT

    @property
    def width(self):
        """Width in pixels."""
        return self.columns * CELL_WIDTH

    @property
    def height(self):
        """Height in pixels."""
        return self.rows * CELL_HEIGHT

    @property
    def area(self):
        """Index that cuts the window out of a full picture."""
        return np.s_[self.y:self.y + self.height, self.x:self.x + self.width]


DEFAULT_WINDOW = FireWindow(left=6, top=8, columns=28, rows=14)
