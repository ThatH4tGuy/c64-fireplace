#!/usr/bin/env python3
"""Makes a scene from a drawing. See docs/DRAWING.md.

    draw.py FILE [--fire campfire|hearth] [--no-dither]

Writes the parts of a PRG to build/drawing_*.bin, as gen.py does for the other
scenes, and a picture to check the result: build/drawing.png.
"""
import argparse
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from c64 import BLACK, CELL_HEIGHT, CELL_WIDTH, HEIGHT, PALETTE, SCREEN_COLUMNS, SCREEN_ROWS, WIDTH
from convert.export import COLOUR_DATA_END, export
from convert.pack import BLOCK_ADDRESS, FRAMES_PER_GROUP, SceneTooBigError, Target, pack_scene
from convert.preview import picture_with_flames
from painting.canvas import DEFAULT_WINDOW, ROW, Canvas
from painting.colours import COLOURS
from painting.drawing import DrawingError, border_for, read_drawing
from painting.props import STACKED_LOGS, draw_embers, draw_logs
from painting.scene import Backdrop, FlameShape, Scene
from scenes import campfire

NAME = 'drawing'
OUTPUT = Path('build')
FIRES = ('campfire', 'hearth')

MAX_FRAMES, MIN_FRAMES = 88, 24     # multiples of four
PROBLEM_PIXELS = 4                  # a cell with this many changed pixels is reported

SCALE = 6                           # of the check picture
MARK_COLOUR = (255, 0, 255)


def make_scene(picture, fire):
    """Put logs, embers and flames into the picture."""
    canvas = Canvas()
    canvas.pixels = picture.copy()
    border = border_for(picture, COLOURS.base_colours())
    window = DEFAULT_WINDOW
    if fire == 'hearth':
        canvas.pixels[window.area] = BLACK
        draw_logs(canvas, STACKED_LOGS)
        draw_embers(canvas, seed=12)
        return Scene(canvas, border, FlameShape(seed=5, height=0.98, width=1.0))
    draw_logs(canvas, campfire.LOGS, show_cut=False)
    campfire.draw_fire_place(canvas)
    canvas.logs_to_picture(where=ROW >= window.y + window.height)
    return Scene(canvas, border, FlameShape(seed=17, height=0.66, width=0.40),
                 backdrop=Backdrop.DRAWING)


def pack_with_longest_loop(picture, fire):
    """Pack the scene with as many flame frames as the memory has room for."""
    frame_count = MAX_FRAMES
    while frame_count >= MIN_FRAMES:
        packed = pack_scene(NAME, make_scene(picture, fire), Target.PRG, frame_count)
        room = COLOUR_DATA_END - BLOCK_ADDRESS - packed.code_end
        possible = room // packed.group_size * FRAMES_PER_GROUP
        if possible >= frame_count:
            return packed
        frame_count = possible
    raise SceneTooBigError('There is no memory left for the flames: use fewer animated colours.')


def find_problem_cells(drawn, result, packed):
    """Cells that lost several pixels of the drawing: a list of (row, column).

    Cells with flames or parts of the fireplace do not count.
    """
    changed = COLOURS.base_colours()[drawn] != result
    covered = drawn != packed.scene.canvas.pixels
    for row, span in enumerate(packed.spans):
        top, left = packed.scene.window.y + row * CELL_HEIGHT, packed.scene.window.x
        covered[top:top + CELL_HEIGHT,
                left + span.first * CELL_WIDTH:left + (span.last + 1) * CELL_WIDTH] = True

    def count_per_cell(pixels):
        return pixels.reshape(SCREEN_ROWS, CELL_HEIGHT, SCREEN_COLUMNS, CELL_WIDTH).sum((1, 3))

    problems = (count_per_cell(changed) >= PROBLEM_PIXELS) & (count_per_cell(covered) == 0)
    return [(int(row), int(column)) for row, column in np.argwhere(problems)]


def save_check_picture(drawn, result, problems, path):
    """The drawing in C64 colours with the problem cells marked, and the result next to it."""
    size = (2 * WIDTH * SCALE, HEIGHT * SCALE)
    image = Image.new('RGB', (2 * size[0] + SCALE * CELL_HEIGHT, size[1]))
    for number, pixels in enumerate((COLOURS.base_colours()[drawn], result)):
        part = Image.fromarray(PALETTE[pixels].astype(np.uint8)).resize(size, Image.NEAREST)
        image.paste(part, (number * (size[0] + SCALE * CELL_HEIGHT), 0))
    draw = ImageDraw.Draw(image)
    cell = CELL_HEIGHT * SCALE
    for row, column in problems:
        draw.rectangle((column * cell, row * cell, (column + 1) * cell, (row + 1) * cell),
                       outline=MARK_COLOUR, width=3)
    image.save(path)


def main():
    """Read the drawing given on the command line and write all files."""
    parser = argparse.ArgumentParser(description='Makes a scene from a drawing.')
    parser.add_argument('file', help='SVG or image, 320 x 200 or a multiple')
    parser.add_argument('--fire', choices=FIRES, default=FIRES[0],
                        help='campfire: in front of the picture, hearth: in a black opening')
    parser.add_argument('--no-dither', action='store_true',
                        help='use the closest colour instead of a pattern of dots')
    options = parser.parse_args()

    OUTPUT.mkdir(exist_ok=True)
    try:
        drawn = read_drawing(options.file, dither=not options.no_dither)
        packed = pack_with_longest_loop(drawn, options.fire)
    except (DrawingError, SceneTooBigError) as error:
        sys.exit(f'{error}')
    export(packed, OUTPUT)
    result = picture_with_flames(packed)
    problems = find_problem_cells(drawn, result, packed)
    check_picture = OUTPUT / f'{NAME}.png'
    save_check_picture(drawn, result, problems, check_picture)
    print('\n  '.join(packed.report))
    if problems:
        print(f'Cells with too many colours: {len(problems)}. They are marked in {check_picture}.')
    else:
        print(f'All cells are fine. {check_picture} shows the result.')


if __name__ == '__main__':
    main()
