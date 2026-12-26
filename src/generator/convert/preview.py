"""Draws what a packed scene looks like on a PAL screen, border included."""
import numpy as np
from PIL import Image

from c64 import BROWN, CELL_HEIGHT, CELL_WIDTH, HEIGHT, PALETTE, SCREEN_COLUMNS, SCREEN_ROWS, WIDTH
from fire.tiles import TILE_SIZE

FRAME = 20                      # which one is shown
FIRST_LINE, LINES, SCREEN_WIDTH = 16, 272, 384
PICTURE_X, PICTURE_Y = 32, 35
IMAGE_SIZE = (1152, 816)


def save_preview(packed, path, ground_pixels=None):
    """ground_pixels: the sprites in the bottom border, which are brown, as an array of flags."""
    image = np.zeros((LINES, SCREEN_WIDTH), int)
    colour = 0
    for line in range(FIRST_LINE + LINES):
        colour = packed.splits.get(line, colour)
        if line >= FIRST_LINE:
            image[line - FIRST_LINE] = colour

    picture = picture_with_flames(packed).repeat(2, 1)
    image[PICTURE_Y:PICTURE_Y + HEIGHT, PICTURE_X:PICTURE_X + 2 * WIDTH] = picture
    if ground_pixels is not None:
        top = PICTURE_Y + HEIGHT
        sprites = ground_pixels[:, :WIDTH].repeat(2, 0).repeat(2, 1)[:LINES - top] * BROWN
        image[top:, PICTURE_X:PICTURE_X + 2 * WIDTH] = sprites
    Image.fromarray(PALETTE[image].astype(np.uint8)).resize(IMAGE_SIZE, 0).save(path)


def picture_with_flames(packed):
    """The picture as an array of C64 colours, with one frame of the fire."""
    window = packed.scene.window
    tiles = np.concatenate([
        dictionary[packed.tile_numbers[FRAME, first * 2:end * 2]]
        for dictionary, (first, end) in zip(packed.dictionaries, packed.zones)])
    flames = (tiles.reshape(window.rows * 2, window.columns, TILE_SIZE, TILE_SIZE)
              .transpose(0, 2, 1, 3).reshape(window.height, window.width))

    pixel_pairs = packed.bitmap[:SCREEN_ROWS * SCREEN_COLUMNS * CELL_HEIGHT, None] >> [6, 4, 2, 0]
    slots = ((pixel_pairs & 3)
             .reshape(SCREEN_ROWS, SCREEN_COLUMNS, CELL_HEIGHT, CELL_WIDTH)
             .transpose(0, 2, 1, 3).reshape(HEIGHT, WIDTH))
    for row, span in enumerate(packed.spans):
        area = np.s_[row * CELL_HEIGHT:(row + 1) * CELL_HEIGHT,
                     span.first * CELL_WIDTH:(span.last + 1) * CELL_WIDTH]
        slots[window.area][area] = flames[area]

    screen = packed.screen[:SCREEN_ROWS * SCREEN_COLUMNS]
    palettes = np.stack([0 * screen, screen >> 4, screen & 15,
                         packed.colour_memory[:SCREEN_ROWS * SCREEN_COLUMNS]], 1)
    cell_numbers = np.arange(SCREEN_ROWS * SCREEN_COLUMNS).reshape(SCREEN_ROWS, SCREEN_COLUMNS)
    return palettes[cell_numbers.repeat(CELL_HEIGHT, 0).repeat(CELL_WIDTH, 1), slots]
