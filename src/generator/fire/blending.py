"""Chooses the colours of the cells with flames, and lets the background show through.

A cell has black and three more colours. Where red, orange and yellow are not
all needed, one or two of them can be given to what is behind the fire. The
colours are kept in three slots, named after the bit pairs in the bitmap:

    slot 1  high nibble of screen memory    red, unless stated otherwise
    slot 2  low nibble of screen memory     orange
    slot 3  colour memory                   yellow
"""
import itertools

import numpy as np

from c64 import (BLACK, BLUE, BROWN, CELL_HEIGHT, CELL_WIDTH, GREEN, LIGHT_BLUE, ORANGE, PALETTE,
                 RED, YELLOW)
from fire.flames import LEVEL_ORANGE, LEVEL_RED, LEVEL_YELLOW, NO_FIRE
from painting.canvas import NO_LOG
from painting.colours import COLOURS
from painting.levels import sequence_distance
from painting.scene import Backdrop

FIRE_COLOURS = (RED, ORANGE, YELLOW)
LOG_COLOURS = (BROWN, ORANGE, YELLOW)
PIXELS_IN_CELL = CELL_WIDTH * CELL_HEIGHT


def blend(scene, frames):
    """Returns the frames, now with slot numbers in them, and the colours of all cells
    as an array [row, column, slot - 1]."""
    if scene.backdrop is Backdrop.BLACK:
        return frames, _colours_on_black(scene)
    if scene.backdrop is Backdrop.LANDSCAPE:
        return _blend_landscape(scene, frames)
    if scene.backdrop is Backdrop.DRAWING:
        return _blend_drawing(scene, frames)
    return _blend_wall(scene, frames)


def _cell_area(row, column):
    return np.s_[row * CELL_HEIGHT:(row + 1) * CELL_HEIGHT,
                 column * CELL_WIDTH:(column + 1) * CELL_WIDTH]


def _in_all_frames(area):
    return (np.s_[:],) + area


def _new_cell_colours(window):
    colours = np.zeros((window.rows, window.columns, 3), int)
    colours[:] = FIRE_COLOURS
    return colours


def _colours_on_black(scene):
    window = scene.window
    bark = scene.canvas.logs[window.area] == BROWN
    colours = _new_cell_colours(window)
    for row, column in itertools.product(range(window.rows), range(window.columns)):
        if bark[_cell_area(row, column)].sum() >= 3:
            colours[row, column] = LOG_COLOURS
    return colours


def _blend_landscape(scene, frames):
    """Cells on the ground keep brown, cells before the lake get blue if they hardly need yellow."""
    window, frames = scene.window, frames.copy()
    art = COLOURS.base_colours()[scene.canvas.pixels[window.area]]
    is_log = scene.canvas.logs[window.area] != NO_LOG
    colours = _new_cell_colours(window)
    for row, column in itertools.product(range(window.rows), range(window.columns)):
        area = _cell_area(row, column)
        cell_art, cell_log = art[area], is_log[area]
        cell = frames[_in_all_frames(area)]             # a view: changes go to the frames
        background = np.zeros((CELL_HEIGHT, CELL_WIDTH), int)
        see_through = (cell == NO_FIRE) & ~cell_log
        if np.isin(cell_art, (BROWN, ORANGE)).sum() >= 6:
            colours[row, column] = LOG_COLOURS
            background[np.isin(cell_art, (BROWN, GREEN))] = 1
            background[cell_art == ORANGE] = 2
        elif cell_log.sum() >= PIXELS_IN_CELL // 4:
            colours[row, column] = LOG_COLOURS
        elif (cell == LEVEL_YELLOW).mean() < 0.045:
            colours[row, column] = RED, ORANGE, BLUE
            cell[cell == LEVEL_YELLOW] = LEVEL_ORANGE
            background[np.isin(cell_art, (BLUE, LIGHT_BLUE))] = 3
        cell[:] = np.where(see_through, background, cell)
    return frames, colours


def _blend_drawing(scene, frames):
    """Any picture behind the flames: find the colours with the smallest error in all frames.

    Orange is always there, because the sparks need it. Animated colours stand still here.
    """
    window, frames = scene.window, frames.copy()
    art = COLOURS.base_colours()[scene.canvas.pixels[window.area]]
    is_log = scene.canvas.logs[window.area] != NO_LOG
    colours = _new_cell_colours(window)
    for row, column in itertools.product(range(window.rows), range(window.columns)):
        area = _cell_area(row, column)
        cell = frames[_in_all_frames(area)]             # a view: changes go to the frames
        # wanted[level]: the colour of every pixel at that level
        bark = np.where(is_log[area], BROWN, RED)
        nothing = np.where(is_log[area], BLACK, art[area])
        wanted = np.stack([nothing, bark, np.full_like(bark, ORANGE), np.full_like(bark, YELLOW)])
        frequency = np.stack([(cell == level).mean(0) for level in range(len(wanted))])

        candidates = [int(colour) for colour in np.unique(wanted[frequency > 0])
                      if colour not in (BLACK, ORANGE)]
        candidates += [colour for colour in (RED, YELLOW) if colour not in candidates]
        palettes = [(BLACK, first, ORANGE, third)
                    for first, third in itertools.combinations(candidates, 2)]
        distance = ((PALETTE[wanted][..., None, :] - PALETTE) ** 2).sum(-1)

        def total_error(palette, distance=distance, frequency=frequency):
            return (distance[..., list(palette)].min(-1) * frequency).sum()

        best = min(palettes, key=total_error)
        colours[row, column] = best[1:]
        slots = distance[..., list(best)].argmin(-1)    # [level, y, x]
        cell[:] = np.take_along_axis(slots, cell, 0)
    return frames, colours


def _blend_wall(scene, frames):
    """Cells that hardly ever need yellow get a colour of the wall instead, which may be animated.

    Works on all cells between the first and the last one that burns in a row,
    because the player draws all of these.
    """
    window, frames = scene.window, frames.copy()
    art = scene.canvas.pixels[window.area]
    is_log = scene.canvas.logs[window.area] != NO_LOG
    fit = _fit_brick_wall if scene.backdrop is Backdrop.BRICK_WALL else _fit_grey_wall
    colours = _new_cell_colours(window)
    moving = moving_cells(frames, window)
    for row in range(window.rows):
        burning = np.where(moving[row])[0]
        if not len(burning):
            continue
        for column in range(burning.min(), burning.max() + 1):
            area = _cell_area(row, column)
            if is_log[area].sum() >= PIXELS_IN_CELL // 4:
                colours[row, column] = LOG_COLOURS
                continue
            cell = frames[_in_all_frames(area)]         # a view: changes go to the frames
            wall_colours = [int(code) for code in np.unique(art[area]) if code]
            if (cell == LEVEL_YELLOW).mean() >= 0.05 or not wall_colours:
                continue
            cell[cell == LEVEL_YELLOW] = LEVEL_ORANGE
            colours[row, column], background = fit(cell, art[area], wall_colours)
            cell[:] = np.where(cell == NO_FIRE, background, cell)
    return frames, colours


def moving_cells(frames, window):
    """Array [row, column]: does anything in this cell ever change?"""
    changes = (frames != frames[0]).any(0)
    return changes.reshape(window.rows, CELL_HEIGHT, window.columns, CELL_WIDTH).any((1, 3))


def _distance_to(art, codes):
    """Array [y, x, number]: how badly each of the colour codes fits each pixel."""
    sequences = COLOURS.sequences()
    return np.stack([sequence_distance(sequences[art], sequences[code]) for code in codes], -1)


def _best_selection(distance, selections):
    """The selection of colours, black being number 0, with the smallest error."""
    return min(selections, key=lambda selection: distance[..., [0, *selection]].min(-1).sum())


def _fit_brick_wall(cell, art, wall_colours):
    """Red, orange and the wall colour that fits best. The wall can use all three."""
    distance = _distance_to(art, [0, RED, ORANGE] + wall_colours)
    first = 3                                           # number of the first wall colour
    selection = _best_selection(
        distance, [(1, 2, number) for number in range(first, first + len(wall_colours))])
    colours = RED, ORANGE, wall_colours[selection[-1] - first]
    return colours, distance[..., [0, *selection]].argmin(-1)


def _fit_grey_wall(cell, art, wall_colours):
    """One wall colour, or two in cells that hardly need orange either, so that two
    shades of the wall can fade on their own."""
    distance = _distance_to(art, [0] + wall_colours)
    numbers = range(1, len(wall_colours) + 1)
    if (cell == LEVEL_ORANGE).mean() < 0.03 and len(wall_colours) > 1:
        cell[cell == LEVEL_ORANGE] = LEVEL_RED
        in_slot_3, in_slot_2 = _best_selection(distance, itertools.combinations(numbers, 2))
        colours = RED, wall_colours[in_slot_2 - 1], wall_colours[in_slot_3 - 1]
        slots = np.array([0, 3, 2])
        return colours, slots[distance[..., [0, in_slot_3, in_slot_2]].argmin(-1)]
    (best,) = _best_selection(distance, [(number,) for number in numbers])
    background = np.where(distance[..., best] < distance[..., 0], 3, 0)
    return (RED, ORANGE, wall_colours[best - 1]), background
