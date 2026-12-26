"""Dark: logs and flames in the dark.

The edges of a brick wall glimmer, and stand out a little more when the fire
flares up.
"""
from functools import partial

import numpy as np

from c64 import BLACK, DARK_GREY, HEIGHT, WIDTH
from painting.canvas import COLUMN, DITHER, GRAIN, MIDDLE_COLUMN, ROW, X, Y, Canvas
from painting.levels import LEVELS, darkness_of, fit_levels
from painting.props import (BRICK_WIDTH, COURSE_HEIGHT, MORTAR_TOP, STACKED_LOGS, ash_sprites,
                            brick_shade, coal_noise, draw_coal_bed, draw_logs)
from painting.scene import BLACK_BESIDE, Backdrop, Border, FlameShape, Scene

FIRE_CENTRE_ROW = 138.0
FLOOR_TOP = 177
ASH_WIDTH = 66.0


def paint():
    """Paint the logs, and the wall and the coals at all levels of light."""
    canvas = Canvas()
    draw_logs(canvas, STACKED_LOGS)
    canvas.pixels = fit_levels(_paint_all_levels())
    return Scene(
        canvas,
        Border(above=[(14, BLACK)], beside=BLACK_BESIDE,
               below=[(200, BLACK), (249, BLACK), (299, BLACK)]),
        FlameShape(seed=5, height=0.98, width=1.0),
        backdrop=Backdrop.GREY_WALL,
        ground_sprites=partial(ash_sprites, ASH_WIDTH))


def _paint_all_levels():
    """The wall and the coals without the logs, from dark to bright."""
    course, row_in_course = ROW // COURSE_HEIGHT, ROW % COURSE_HEIGHT
    shifted = COLUMN + (course % 2) * (BRICK_WIDTH // 2)
    column_in_brick = shifted % BRICK_WIDTH
    brick_id = course * 57 + (shifted // BRICK_WIDTH) * 31
    shade = brick_shade(brick_id) - 0.5
    sticks_out = ((brick_id * 104729) % 17) / 17.0 < 0.35           # has a thicker lit edge

    fire_distance = np.hypot((COLUMN - MIDDLE_COLUMN) * 1.6, ROW - FIRE_CENTRE_ROW)
    random_dots = np.random.default_rng(3).random((HEIGHT, WIDTH))
    threshold = 0.55 * DITHER + 0.45 * random_dots

    left_side = COLUMN < MIDDLE_COLUMN
    side_edge = (np.where(left_side, column_in_brick == 14, column_in_brick == 0)
                 | (sticks_out & np.where(left_side, column_in_brick == 13, column_in_brick == 1)))
    bottom_edge = (row_in_course == 13) | (sticks_out & (row_in_course == 12))
    is_brick = (column_in_brick != BRICK_WIDTH - 1) & (row_in_course < MORTAR_TOP)
    faces_fire = (side_edge | bottom_edge) & is_brick

    edge_light = 1.22 - fire_distance / 118.0 + GRAIN * 0.45 + shade * 0.30
    slope = np.where(left_side, (column_in_brick - 8) / 40.0, (8 - column_in_brick) / 40.0)
    face_light = (0.30 - fire_distance / 150.0 + shade * 0.55 + GRAIN * 0.45
                  + slope + (row_in_course - 7) / 40.0)

    floor = ROW >= FLOOR_TOP
    fine, coarse = coal_noise(COLUMN, ROW)
    heat = (1.22 - np.hypot((X - 160) / 112.0, (Y - 181) / 12.0) + fine * 0.75 + coarse * 0.35)

    pictures = []
    for level in range(LEVELS):
        picture, darkness = Canvas(), darkness_of(level)
        lit_edges = edge_light + 0.06 - darkness * 0.44 > threshold
        lit_faces = face_light - darkness * 0.24 > threshold + 0.10
        picture.fill(faces_fire & ~floor & lit_edges, DARK_GREY)
        picture.fill(is_brick & ~faces_fire & ~floor & lit_faces, DARK_GREY)
        draw_coal_bed(picture, floor, heat, darkness, ASH_WIDTH)
        pictures.append(picture.pixels)
    return pictures
