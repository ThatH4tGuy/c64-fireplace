"""Brings a scene into the form in which the player reads it.

The *scene block* holds the tables of a scene. The player finds it at $4000:

    +$000   raster table: 3 lists of 64 bytes (see raster.py)
    +$0c0   row tables: 8 lists with one entry per row of the fire
    then    number of splits, spark colours, sprite switch
    +$180   brightness of the fire for every frame
    +$200   generated code (see recolour.py)

The lists of the row tables have 16 or more entries, so what follows them
starts at a different address in scenes with a higher fire.
"""
import itertools
from dataclasses import dataclass
from enum import Enum, auto

import numpy as np

from c64 import BROWN, BYTES_PER_CELL_ROW, CELL_HEIGHT, ORANGE, PIXEL_WEIGHTS, RED
from convert import raster
from convert.cells import RowSpan, convert_picture
from convert.recolour import Recolouring
from fire.blending import blend, moving_cells
from fire.brightness import jumpy_levels, smooth_levels
from fire.flames import simulate
from fire.tiles import TILE_SIZE, TILES_PER_ZONE, quantise
from painting.scene import Backdrop, Scene


class SceneTooBigError(Exception):
    """There is no room for the tables and the generated code of a scene."""


class Target(Enum):
    """What the scene is packed for."""

    SHARED_CARTRIDGE = auto()   # the scenes that share a player on the cartridge
    OWN_CARTRIDGE = auto()      # the scenes with a player of their own
    PRG = auto()

    @property
    def closely_packed(self):
        """Frames contain only the cells that change, instead of the whole window."""
        return self is not Target.SHARED_CARTRIDGE


# Rows of the window that share a dictionary of tiles
ZONES_OF_14_ROWS = [(0, 5), (5, 9), (9, 14)]

# Addresses
BLOCK_ADDRESS = 0x4000
FRONT_BITMAP = 0x2000
FIRST_SCREEN = 0x0400
SECOND_SCREEN_PRG, SECOND_SCREEN_CARTRIDGE = 0xcc00, 0x5c00

# High byte of the address where the player has the dictionaries
DICTIONARY_PAGE_PRG = 0x10
DICTIONARY_PAGE_CARTRIDGE = 0x14
DICTIONARY_PAGE_LAST_ZONES = 0xb4       # zones 3-5 start at $c000
DICTIONARY_PAGES = 4

# Offsets in the scene block
ROW_TABLES = 0x0c0
LEVEL_TABLE = 0x180
CODE = 0x200
SMALL_BLOCK_SIZE, LARGE_BLOCK_SIZE = 3072, 8192
LARGE_BLOCK_IN_ROM = 0x1a00             # there is no room for more on the cartridge

ROW_TABLE_COUNT = 8
MIN_ROW_TABLE_SIZE = 16
# Offsets from the end of the row tables
SPLIT_COUNT, SPARK_COLOURS, SPRITE_SWITCH = 0, 16, 24
ALL_GROUND_SPRITES = 0x7f

NOTHING_TO_DRAW = 255                   # in the row tables
FRAMES_PER_GROUP = 4                    # the rows of four frames are interleaved
HALF_ROWS_PER_GROUP = 2 * FRAMES_PER_GROUP

# Six ages of a spark. In the bitmap: bit patterns for a slot; as sprites: real colours.
SPARKS_ON_BLACK = [0x55, 0xaa, 0xff, 0xff, 0xff, 0]
SPARKS_ON_LANDSCAPE = [0xaa, 0xaa, 0xaa, 0xaa, 0xaa, 0]
SPARK_SPRITES = [BROWN, RED, ORANGE, ORANGE, ORANGE, ORANGE]


@dataclass
class PackedScene:
    """A scene in C64 format, ready to be written to files by export.py."""

    name: str
    scene: Scene
    target: Target
    frame_count: int
    zones: list
    spans: list                         # one RowSpan per row of the window
    dictionaries: list
    tile_numbers: np.ndarray            # [frame, half row, column]
    bitmap: np.ndarray
    screen: np.ndarray
    colour_memory: np.ndarray
    block: np.ndarray
    code_end: int                       # in the block
    splits: dict
    ntsc_patch: bytes                   # see ntsc.py
    report: list

    @property
    def row_table_size(self):
        """Number of entries in each list of the row tables."""
        return row_table_size(self.scene.window)

    @property
    def group_size(self):
        """Bytes for a group of four closely packed frames."""
        return HALF_ROWS_PER_GROUP * sum(span.width for span in self.spans)

    def dictionary_data(self):
        """All dictionaries: first the top line of all 256 tiles, then the second one ..."""
        data = b''
        for dictionary in self.dictionaries:
            lines = dictionary.reshape(TILES_PER_ZONE, TILE_SIZE, TILE_SIZE) * PIXEL_WEIGHTS
            data += lines.sum(-1).astype(np.uint8).T.tobytes()
        return data


def row_table_size(window):
    """Entries per list of the row tables: one per row of the fire, but at least 16."""
    return max(MIN_ROW_TABLE_SIZE, window.rows)


def pack_scene(name, scene, target, frame_count):
    """Simulate the fire of a scene and convert everything to C64 data."""
    on_black = scene.backdrop is Backdrop.BLACK
    frames, heat = simulate(scene, frame_count,
                            keep_scenery=scene.has_scenery)
    frames, flame_colours = blend(scene, frames)
    if not on_black:
        scene.canvas.logs_to_picture()

    zones = _zones(scene, target)
    dictionaries, tile_numbers, errors = quantise(frames, zones, scene.window)
    if on_black:                        # cells that are always black need not be drawn
        needed = _cells_with_flames(dictionaries, tile_numbers, zones)
    else:                               # cells that never change are part of the picture
        needed = moving_cells(frames, scene.window)
    spans = _find_spans(needed, zones)

    recolouring = Recolouring()
    bitmap, screen, colour_memory = convert_picture(scene, spans, flame_colours, recolouring)

    splits = raster.collect_splits(scene.border)
    levels = (smooth_levels if scene.has_wall else jumpy_levels)(heat)
    second_screen = SECOND_SCREEN_PRG if target is Target.PRG else SECOND_SCREEN_CARTRIDGE
    code = recolouring.assemble(BLOCK_ADDRESS + CODE, FIRST_SCREEN, second_screen)
    block = _build_block(scene, target, spans, splits, levels, code)

    error_list = ' '.join(f'{error:.3f}' for error in errors)
    report = [f'{name}: {frame_count} frames, tile errors {error_list}',
              f'{len(splits)} border splits, {recolouring.cell_count} animated cells in '
              f'{recolouring.group_count} groups, scene block {CODE + len(code)} bytes']
    return PackedScene(name, scene, target, frame_count, zones, spans, dictionaries, tile_numbers,
                       bitmap, screen, colour_memory, block, CODE + len(code), splits,
                       _ntsc_patch(scene, splits), report)


def _zones(scene, target):
    rows = scene.window.rows
    if target is Target.OWN_CARTRIDGE:
        count = 6
    elif scene.has_wall:
        count = 3
    else:
        return ZONES_OF_14_ROWS
    return [(rows * k // count, rows * (k + 1) // count) for k in range(count)]


def _cells_with_flames(dictionaries, tile_numbers, zones):
    needed = []
    for dictionary, (first, end) in zip(dictionaries, zones):
        tile_is_visible = dictionary.any(1)
        for row in range(first, end):
            needed.append(tile_is_visible[tile_numbers[:, row * 2:row * 2 + 2]].any((0, 1)))
    return np.array(needed)


def _find_spans(needed, zones):
    spans = []
    for zone, (first, end) in enumerate(zones):
        for row in range(first, end):
            columns = np.where(needed[row])[0]
            spans.append(RowSpan(zone, columns.min(), columns.max()) if len(columns)
                         else RowSpan(zone, 1, 0))
    return spans


def _build_block(scene, target, spans, splits, levels, code):
    table_size = row_table_size(scene.window)
    after_row_tables = ROW_TABLES + ROW_TABLE_COUNT * table_size
    block = np.zeros(LARGE_BLOCK_SIZE if scene.has_wall else SMALL_BLOCK_SIZE, np.uint8)

    def store(offset, values):
        if offset + len(values) > len(block):
            raise SceneTooBigError('The scene block is too big: use fewer animated colours.')
        block[offset:offset + len(values)] = np.frombuffer(bytes(values), np.uint8)

    split_table, split_count = raster.pal_table(splits, scene.opens_border)
    store(0, split_table)
    for row, entries in enumerate(_row_table_entries(scene.window, target, spans, table_size)):
        block[ROW_TABLES + row:after_row_tables + row:table_size] = entries

    if scene.has_wall:
        sparks = SPARK_SPRITES
    elif scene.has_scenery:
        sparks = SPARKS_ON_LANDSCAPE
    else:
        sparks = SPARKS_ON_BLACK
    store(after_row_tables + SPLIT_COUNT, [split_count])
    store(after_row_tables + SPARK_COLOURS, sparks)
    if scene.opens_border:
        store(after_row_tables + SPRITE_SWITCH, [ALL_GROUND_SPRITES])

    store(LEVEL_TABLE, [int(level) for level in levels])
    store(CODE, code)
    return block


def _row_table_entries(window, target, spans, table_size):
    """For every row: where its data starts, where it goes on the screen, and its dictionary."""
    padding = [RowSpan(0, 1, 0)] * (table_size - len(spans))
    packed_offsets = [0, *itertools.accumulate(span.width * HALF_ROWS_PER_GROUP for span in spans)]
    packed_offsets += [0] * (table_size - len(packed_offsets))
    for row, span in enumerate(spans + padding):
        if target.closely_packed:
            source = packed_offsets[row]
        else:                           # rows of the whole window, in steps of a cell
            source = ((row >> 2) * window.columns * CELL_HEIGHT + (row & 3) * 2
                      + span.first * CELL_HEIGHT)

        row_start = (FRONT_BITMAP + (window.top + row) * BYTES_PER_CELL_ROW
                     + window.left * CELL_HEIGHT)
        destination = row_start + span.first * CELL_HEIGHT
        last_offset = (span.width - 1) * CELL_HEIGHT if span.width else NOTHING_TO_DRAW
        if target is Target.PRG:
            page = DICTIONARY_PAGE_PRG
        else:
            page = DICTIONARY_PAGE_CARTRIDGE if span.zone < 3 else DICTIONARY_PAGE_LAST_ZONES
        yield [source & 255, source >> 8, destination & 255, destination >> 8, last_offset,
               row_start & 255, row_start >> 8, page + span.zone * DICTIONARY_PAGES]


def _ntsc_patch(scene, splits):
    """What has to be replaced in the block for NTSC; ntsc.py puts it in."""
    table, count = raster.ntsc_table(splits, scene.border, scene.opens_border)
    count_position = ROW_TABLES + ROW_TABLE_COUNT * row_table_size(scene.window) + SPLIT_COUNT
    return table.tobytes() + bytes([count, count_position - 0x100])
