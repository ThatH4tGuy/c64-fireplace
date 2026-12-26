"""Turns a picture painted at eight brightness levels into animated colours.

The walls of the Inside and Dark scenes fade with the fire. A cell can only
have three colours besides black, so each cell gets the three *sequences* of
eight colours that let its pixels follow the painted levels best.
"""
import itertools

import numpy as np

from c64 import CELL_HEIGHT, CELL_WIDTH, HEIGHT, PALETTE, SCREEN_COLUMNS, SCREEN_ROWS, WIDTH
from painting.colours import COLOURS, DRIVER_FIRE_LEVEL, FIRST_ANIMATED

LEVELS = 8
MAX_FADES = 32                  # different sequences that change, in the whole picture
MAX_CANDIDATES = 14             # sequences tried per cell, the most common ones first
COLOURS_PER_CELL = 3
ALWAYS_BLACK = (0,) * LEVELS


def darkness_of(level):
    """0 for the brightest level, 1 for the darkest."""
    return (LEVELS - 1 - level) / (LEVELS - 1.0)


def sequence_distance(sequences, others):
    """How different sequences of colours look, summed over all levels."""
    return ((PALETTE[sequences] - PALETTE[others]) ** 2).sum((-1, -2))


def fit_levels(pictures):
    """Takes the pictures from dark to bright, returns one picture in colour codes."""
    pictures = _keep_common_sequences(np.array(pictures))
    code_of = {(colour,) * LEVELS: colour for colour in range(FIRST_ANIMATED)}
    result = np.zeros((HEIGHT, WIDTH), int)

    for row, column in itertools.product(range(SCREEN_ROWS), range(SCREEN_COLUMNS)):
        cell = np.s_[row * CELL_HEIGHT:(row + 1) * CELL_HEIGHT,
                     column * CELL_WIDTH:(column + 1) * CELL_WIDTH]
        pixels = pictures[(np.s_[:],) + cell].reshape(LEVELS, -1).T     # pixel, level
        if not pixels.any():
            continue
        palette, choice = _fit_cell(pixels)
        for sequence in palette:
            if sequence not in code_of:
                base = sequence[4] or sequence[7]
                code_of[sequence] = COLOURS.add(base, DRIVER_FIRE_LEVEL, sequence)
        codes = np.array([code_of[sequence] for sequence in palette])
        result[cell] = codes[choice].reshape(CELL_HEIGHT, CELL_WIDTH)
    return result


def _keep_common_sequences(pictures):
    """Replace rare sequences by the most similar common one, to save memory for the tables."""
    sequences, index, count = np.unique(pictures.reshape(LEVELS, -1).T, axis=0,
                                        return_inverse=True, return_counts=True)
    fades = (sequences != sequences[:, :1]).any(1)
    most_common_fades = [i for i in np.argsort(-count) if fades[i]][:MAX_FADES]
    kept = sequences[np.where(~fades)[0].tolist() + most_common_fades]
    nearest = sequence_distance(sequences[:, None], kept[None]).argmin(1)
    return kept[nearest[index.ravel()]].T.reshape(pictures.shape)


def _fit_cell(pixels):
    """Returns the sequences of a cell, black first, and for every pixel which one it gets."""
    candidates = np.unique(pixels, axis=0)
    candidates = candidates[candidates.any(1)]
    count = (pixels[:, None] == candidates[None]).all(-1).sum(0)
    candidates = candidates[np.argsort(-count)[:MAX_CANDIDATES]]

    error = sequence_distance(pixels[:, None], candidates[None])
    error_if_black = (PALETTE[pixels] ** 2).sum((-1, -2))

    def total_error(selection):
        return np.minimum(error_if_black, error[:, list(selection)].min(1)).sum()

    selection = min(itertools.combinations(range(len(candidates)),
                                           min(COLOURS_PER_CELL, len(candidates))),
                    key=total_error)
    palette = [ALWAYS_BLACK] + [tuple(int(colour) for colour in candidates[i]) for i in selection]
    choice = np.stack([error_if_black] + [error[:, i] for i in selection], 1).argmin(1)
    return palette, choice
