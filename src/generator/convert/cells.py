"""Converts the picture to C64 bitmap, screen memory and colour memory."""
import itertools
from typing import NamedTuple

import numpy as np

from c64 import (BITMAP_SIZE, BROWN, CELL_HEIGHT, CELL_WIDTH, ORANGE, PALETTE, PIXEL_WEIGHTS, RED,
                 SCREEN_COLUMNS, SCREEN_ROWS, SCREEN_SIZE, YELLOW)
from convert.recolour import COLOUR_MEMORY, SCREEN_MEMORY
from painting.colours import COLOURS, VALUES_PER_COLOUR, is_animated
from painting.scene import Backdrop

WRONG_COLOUR_PENALTY = 3000     # on top of the distance between the colours


class RowSpan(NamedTuple):
    """The cells in a row of the fire window that the player redraws. Empty if first > last."""
    zone: int
    first: int
    last: int

    @property
    def width(self):
        """Number of cells to redraw."""
        return max(0, self.last - self.first + 1)

    def __contains__(self, column):
        return self.first <= column <= self.last


def screen_byte(slot_1, slot_2):
    """The value for screen memory that holds these two colours."""
    return slot_1 << 4 | slot_2


def convert_picture(scene, spans, flame_colours, recolouring):
    """Returns bitmap, screen and colour memory. Adds the animated cells to the recolouring."""
    bitmap = np.zeros(BITMAP_SIZE, np.uint8)
    screen = np.zeros(SCREEN_SIZE, np.uint8)
    colour_memory = np.zeros(SCREEN_SIZE, np.uint8)
    base = COLOURS.base_colours()
    window = scene.window
    keep_orange = scene.backdrop is not Backdrop.BLACK           # for the sparks

    for row, column in itertools.product(range(SCREEN_ROWS), range(SCREEN_COLUMNS)):
        cell = row * SCREEN_COLUMNS + column
        window_row, window_column = row - window.top, column - window.left
        in_window = 0 <= window_row < window.rows and 0 <= window_column < window.columns

        if in_window and window_column in spans[window_row]:
            slots = [int(code) for code in flame_colours[window_row, window_column]]
            _animate_flame_cell(recolouring, cell, slots)
        else:
            pixels = scene.canvas.pixels[row * CELL_HEIGHT:(row + 1) * CELL_HEIGHT,
                                         column * CELL_WIDTH:(column + 1) * CELL_WIDTH]
            if pixels.any():
                slots = _choose_slots(pixels, base, keep_orange and in_window)
                values = _colour_error(pixels, [0] + slots, base).argmin(-1)
                for y in range(CELL_HEIGHT):
                    bitmap[cell * CELL_HEIGHT + y] = values[y] @ PIXEL_WEIGHTS
                _animate_picture_cell(recolouring, cell, slots, base)
            else:
                slots = [RED, ORANGE, YELLOW]           # empty: only sparks fly here
        screen[cell] = screen_byte(base[slots[0]], base[slots[1]])
        colour_memory[cell] = base[slots[2]]
    return bitmap, screen, colour_memory


def _colour_error(pixels, codes, base):
    """Array [y, x, number]: how badly each of the codes fits each pixel."""
    colours = PALETTE[base]
    distance = ((colours[pixels][:, :, None] - colours[codes]) ** 2).sum(-1)
    return distance + WRONG_COLOUR_PENALTY * (pixels[:, :, None] != np.array(codes))


def _choose_slots(pixels, base, keep_orange):
    """Find the up to three colours, besides black, that represent the cell best."""
    present = [int(code) for code in np.unique(pixels) if code]
    best_error, best = None, None
    for count in range(1, min(3, len(present)) + 1):
        for selection in itertools.combinations(present, count):
            error = _colour_error(pixels, [0, *selection], base)
            error[is_animated(pixels)] *= 2
            error[pixels == 0] *= 1.5
            error = error.min(-1).sum()
            if best is None or error < best_error - 1:
                best_error, best = error, list(selection)

    slot_3 = None
    if len(best) == 3:                                  # preferably a colour that is not animated
        slot_3 = sorted(best, key=is_animated)[0]
        best.remove(slot_3)
    elif keep_orange and len(best) == 2 and ORANGE not in best:
        best, slot_3 = [best[0], ORANGE], best[1]
    while len(best) < 2:
        best.append(next(colour for colour in (ORANGE, RED, BROWN) if colour not in best))
    return best + [YELLOW if slot_3 is None else slot_3]


def _animate_flame_cell(recolouring, cell, slots):
    slot_1, slot_2, slot_3 = slots
    if is_animated(slot_2):
        colour = COLOURS[slot_2]
        recolouring.add(colour.driver, SCREEN_MEMORY,
                        [screen_byte(slot_1, value) for value in colour.values], cell)
    if is_animated(slot_3):
        recolouring.add(COLOURS[slot_3].driver, COLOUR_MEMORY, COLOURS[slot_3].values, cell)


def _animate_picture_cell(recolouring, cell, slots, base):
    slot_1, slot_2, slot_3 = slots
    if is_animated(slot_1) or is_animated(slot_2):
        drivers = {COLOURS[slot].driver for slot in (slot_1, slot_2) if is_animated(slot)}
        if len(drivers) > 1:                            # both are in one byte: slot 1 wins
            slot_2 = int(base[slot_2])
            drivers = {COLOURS[slot_1].driver}
        high, low = _values_of(slot_1), _values_of(slot_2)
        recolouring.add(drivers.pop(), SCREEN_MEMORY,
                        [screen_byte(*pair) for pair in zip(high, low)], cell)
    if is_animated(slot_3):
        recolouring.add(COLOURS[slot_3].driver, COLOUR_MEMORY, COLOURS[slot_3].values, cell)


def _values_of(code):
    return COLOURS[code].values if is_animated(code) else [code] * VALUES_PER_COLOUR
