"""What a scene function returns: the picture and everything needed to bring it to life."""
from dataclasses import dataclass
from enum import Enum, auto
from typing import Callable, Optional

import numpy as np

from c64 import HEIGHT
from painting.canvas import DEFAULT_WINDOW, Canvas, FireWindow


class Backdrop(Enum):
    """What is visible between the flames."""
    BLACK = auto()              # nothing: the opening of a fireplace
    LANDSCAPE = auto()          # scenery that stays as it is
    DRAWING = auto()            # the same for any picture, with any colours
    GREY_WALL = auto()          # wall in one colour, lit by the fire
    BRICK_WALL = auto()         # wall in warm colours, lit by the fire


@dataclass
class Border:
    """Colour of the screen border, as (raster line, colour) pairs above and
    below the picture and one colour per line next to it."""
    above: list
    beside: np.ndarray
    below: list


BLACK_BESIDE = np.zeros(HEIGHT, int)


@dataclass
class FlameShape:
    """Look of the fire. Height and width are relative to the window."""
    seed: int
    height: float
    width: float


@dataclass
class Scene:
    """A picture with its border, its fire, and what is behind the fire."""

    canvas: Canvas
    border: Border
    flames: FlameShape
    backdrop: Backdrop = Backdrop.BLACK
    window: FireWindow = DEFAULT_WINDOW
    # Returns the data of the seven sprites that continue the ground in the
    # opened bottom border. None: the border stays closed.
    ground_sprites: Optional[Callable[[], bytes]] = None

    @property
    def has_wall(self):
        """Is there a wall that fades with the fire?"""
        return self.backdrop in (Backdrop.GREY_WALL, Backdrop.BRICK_WALL)

    @property
    def has_scenery(self):
        """Is there a picture behind the flames that stays as it is?"""
        return self.backdrop in (Backdrop.LANDSCAPE, Backdrop.DRAWING)

    @property
    def opens_border(self):
        """Does the ground go on in the bottom border?"""
        return self.ground_sprites is not None
