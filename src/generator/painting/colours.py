"""Colour codes used in the pictures.

Codes 0-15 are the colours of the C64. Codes from 16 on are animated colours:
the player changes them while the program runs. Such a colour has eight values,
and a *driver*, a variable of the player that selects one of them.
"""
from typing import NamedTuple

import numpy as np

from c64 import (BLACK, BLUE, BROWN, CYAN, DARK_GREY, GREY, LIGHT_BLUE, LIGHT_GREY, ORANGE, PINK,
                 RED, WHITE, YELLOW)

FIRST_ANIMATED = 16
VALUES_PER_COLOUR = 8

# Drivers. The numbers are offsets from the variable 'fire_level' of the player.
DRIVER_FIRE_LEVEL = 0           # brightness of the fire: 0-3, or 0-7 in scenes with a wall
DRIVER_SLOW_PHASE = 1           # counts from 0 to 7 all the time
DRIVER_CANDLE = 2               # first of three: a random value per candle
DRIVER_EYES = 5                 # 0: the cat's eyes are shut, 1: open


class AnimatedColour(NamedTuple):
    """What a colour code from 16 on stands for."""

    base: int                   # stands for the colour where only one can be used
    driver: int
    values: list


class ColourTable:
    """Gives out the codes for animated colours and knows what they mean."""

    def __init__(self):
        self._animated = []

    def add(self, base, driver, values):
        """Register an animated colour and return its code. Short lists of values repeat."""
        values = (list(values) * VALUES_PER_COLOUR)[:VALUES_PER_COLOUR]
        self._animated.append(AnimatedColour(base, driver, values))
        return FIRST_ANIMATED + len(self._animated) - 1

    def __getitem__(self, code):
        return self._animated[code - FIRST_ANIMATED]

    def base_colours(self):
        """Array: colour code -> C64 colour that stands for it."""
        return np.array(list(range(FIRST_ANIMATED)) + [colour.base for colour in self._animated])

    def sequences(self):
        """Array: colour code -> the C64 colours for the eight values of its driver."""
        fixed = [[code] * VALUES_PER_COLOUR for code in range(FIRST_ANIMATED)]
        return np.array(fixed + [colour.values for colour in self._animated])


def is_animated(code):
    """Works for a single code and for arrays."""
    return code >= FIRST_ANIMATED


COLOURS = ColourTable()

# Where the light of the fire falls on something
GLOWING_BRICK = COLOURS.add(ORANGE, DRIVER_FIRE_LEVEL, (RED, ORANGE, ORANGE, PINK))
GLOWING_STONE = COLOURS.add(ORANGE, DRIVER_FIRE_LEVEL, (DARK_GREY, ORANGE, ORANGE, PINK))

CANDLE_FLAMES = [
    COLOURS.add(YELLOW, DRIVER_CANDLE + number,
                (YELLOW, YELLOW, WHITE, YELLOW, ORANGE, YELLOW, WHITE, YELLOW))
    for number in range(3)]

CAT_EYE = COLOURS.add(YELLOW, DRIVER_EYES, (LIGHT_GREY, YELLOW))
CAT_PUPIL = COLOURS.add(BLACK, DRIVER_EYES, (LIGHT_GREY, BLACK))

# Christmas lights: red, yellow, blue, white
FAIRY_LIGHTS = (
    COLOURS.add(RED, DRIVER_SLOW_PHASE, (RED, RED, PINK, PINK, RED, RED, BROWN, BROWN)),
    COLOURS.add(YELLOW, DRIVER_SLOW_PHASE,
                (YELLOW, BROWN, YELLOW, YELLOW, BROWN, YELLOW, YELLOW, YELLOW)),
    COLOURS.add(LIGHT_BLUE, DRIVER_SLOW_PHASE,
                (BLUE, BLUE, LIGHT_BLUE, CYAN, LIGHT_BLUE, BLUE, BLUE, BLUE)),
    COLOURS.add(WHITE, DRIVER_SLOW_PHASE,
                (WHITE, YELLOW, ORANGE, YELLOW, WHITE, WHITE, YELLOW, WHITE)))

TWINKLING_STARS = (
    COLOURS.add(WHITE, DRIVER_SLOW_PHASE,
                (WHITE, WHITE, GREY, WHITE, WHITE, WHITE, WHITE, DARK_GREY)),
    COLOURS.add(LIGHT_GREY, DRIVER_SLOW_PHASE,
                (DARK_GREY, LIGHT_GREY, LIGHT_GREY, LIGHT_GREY, GREY, DARK_GREY, LIGHT_GREY,
                 LIGHT_GREY)))

WATER = (
    COLOURS.add(BLUE, DRIVER_SLOW_PHASE,
                (BLUE, LIGHT_BLUE, BLUE, BLUE, BLUE, BLUE, BLACK, BLUE)),
    COLOURS.add(LIGHT_BLUE, DRIVER_SLOW_PHASE,
                (BLUE, BLUE, BLACK, BLUE, LIGHT_BLUE, LIGHT_BLUE, BLUE, BLUE)),
    COLOURS.add(BLUE, DRIVER_SLOW_PHASE,
                (BLACK, BLUE, BLUE, LIGHT_BLUE, BLUE, BLUE, BLUE, LIGHT_BLUE)))

MOON_ON_WATER = (
    COLOURS.add(WHITE, DRIVER_SLOW_PHASE,
                (WHITE, LIGHT_GREY, WHITE, WHITE, LIGHT_BLUE, WHITE, LIGHT_GREY, WHITE)),
    COLOURS.add(LIGHT_GREY, DRIVER_SLOW_PHASE,
                (LIGHT_BLUE, WHITE, LIGHT_GREY, LIGHT_BLUE, WHITE, LIGHT_GREY, LIGHT_GREY, WHITE)))

# The owl shuts its eyes when the cat of the other scene would open them
OWL_EYE = COLOURS.add(YELLOW, DRIVER_EYES, (YELLOW, BROWN))
OWL_PUPIL = COLOURS.add(BLACK, DRIVER_EYES, (BLACK, BROWN))
