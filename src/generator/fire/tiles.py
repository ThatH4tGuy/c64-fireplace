"""Compresses the flames: every frame is put together from 256 different tiles per zone.

A tile is half a character cell, 4 x 4 pixels. The method is vector
quantisation: pick good starting tiles, then improve them step by step (k-means).
"""
import numpy as np

TILE_SIZE = 4
TILE_PIXELS = TILE_SIZE * TILE_SIZE
TILES_PER_ZONE = 256            # so that one byte selects a tile
MOST_COMMON_FIRST = 128         # this many starting tiles are simply the most common ones
ROUNDS = 36
ROUNDS_WITHOUT_ROUNDING = 24

# How different the four levels look. Yellow and orange are closer than they are apart in number.
LEVEL_VALUES = np.array([0.0, 1.0, 1.9, 2.8])


def quantise(frames, zones, window):
    """Compress the frames.

    zones: (first row, end row) in character cells; each gets its own dictionary.
    Returns the dictionaries as arrays [tile, pixel], the tile numbers as an
    array [frame, half row, column], and the mean error per zone.
    """
    frame_count = len(frames)
    half_rows = window.rows * 2
    tiles = (frames.reshape(frame_count, half_rows, TILE_SIZE, window.columns, TILE_SIZE)
             .transpose(0, 1, 3, 2, 4)
             .reshape(frame_count, half_rows, window.columns, TILE_PIXELS))
    tile_numbers = np.zeros((frame_count, half_rows, window.columns), int)
    dictionaries, errors = [], []
    for first, end in zones:
        zone_tiles = tiles[:, first * 2:end * 2]
        dictionary, numbers, error = _quantise_zone(zone_tiles.reshape(-1, TILE_PIXELS))
        tile_numbers[:, first * 2:end * 2] = numbers.reshape(zone_tiles.shape[:3])
        dictionaries.append(dictionary)
        errors.append(error)
    return dictionaries, tile_numbers, errors


def _quantise_zone(tiles):
    keys = tiles @ (4 ** np.arange(TILE_PIXELS, dtype=np.int64))
    _, first_index, inverse, count = np.unique(keys, return_index=True, return_inverse=True,
                                               return_counts=True)
    distinct = LEVEL_VALUES[tiles[first_index]]
    size = min(TILES_PER_ZONE, len(distinct))
    centres = _starting_tiles(distinct, count, size)

    for round_number in range(ROUNDS):
        nearest = _squared_distances(distinct, centres).argmin(1)
        weight = np.bincount(nearest, count, size)
        total = np.stack([np.bincount(nearest, count * distinct[:, pixel], size)
                          for pixel in range(TILE_PIXELS)], 1)
        used = weight > 0
        centres[used] = total[used] / weight[used, None]
        if round_number >= ROUNDS_WITHOUT_ROUNDING:
            centres = LEVEL_VALUES[_nearest_level(centres)]

    distances = _squared_distances(distinct, centres)
    nearest = distances.argmin(1)
    error = float((distances.min(1) * count).sum() / count.sum() / TILE_PIXELS)
    unused = np.zeros((TILES_PER_ZONE - size, TILE_PIXELS), int)
    return np.vstack([_nearest_level(centres), unused]), nearest[inverse.ravel()], error


def _starting_tiles(distinct, count, size):
    """The most common tiles, then those that the ones before represent worst."""
    by_frequency = np.argsort(-count)
    centres = distinct[by_frequency[:min(size, MOST_COMMON_FIRST)]]
    distance = np.full(len(distinct), 1e9)
    for centre in centres:
        distance = np.minimum(distance, ((distinct - centre) ** 2).sum(1))
    while len(centres) < size:
        worst = distinct[np.argmax(distance * np.sqrt(count))]
        centres = np.vstack([centres, worst])
        distance = np.minimum(distance, ((distinct - worst) ** 2).sum(1))
    return centres


def _squared_distances(a, b):
    return (a ** 2).sum(1)[:, None] + (b ** 2).sum(1)[None] - 2 * a @ b.T


def _nearest_level(values):
    return np.abs(values[..., None] - LEVEL_VALUES).argmin(-1)
