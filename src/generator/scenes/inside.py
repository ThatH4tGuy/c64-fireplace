"""Inside: the screen is the opening of the fireplace, and we look at its walls."""
from functools import partial

import numpy as np

from c64 import BLACK, BROWN, DARK_GREY, GREY, LIGHT_GREY, ORANGE, RED, WIDTH
from painting.canvas import COLUMN, DITHER, GRAIN, ROW, X, Y, Canvas, FireWindow, dither_ramp
from painting.levels import LEVELS, darkness_of, fit_levels
from painting.props import ash_sprites, brick_shade, coal_noise, draw_coal_bed, draw_logs
from painting.scene import BLACK_BESIDE, Backdrop, Border, FlameShape, Scene

LOGS = (
    (112, 150, 276, 157, 17, 11, 1),
    (46, 157, 206, 153, 17, 21, -1),
    (78, 131, 246, 117, 15, 31, -1))

# Perspective: the point where all lines meet, and the size of the opening
VANISHING_X, VANISHING_Y = 160.0, 78.0
HALF_WIDTH = 176.0
FLOOR_DEPTH = 124.0             # from the height of the vanishing point down to the floor
BACK_WALL = 1.62                # how far away it is; the opening is at 1

BRICK_LENGTH, COURSE_HEIGHT = 44, 22        # with mortar
MORTAR_LENGTH, MORTAR_HEIGHT = 4.2, 3.2
FIRE_ROW = 120                  # bricks below are lit from above, bricks above from below

ASH_WIDTH = WIDTH / 2.0
WALL_COLOURS = [BLACK, BLACK, BROWN, RED, ORANGE]


def paint():
    """Paint the logs, and walls, coals and grate at all levels of light."""
    canvas = Canvas()
    draw_logs(canvas, LOGS)
    canvas.pixels = fit_levels(_paint_all_levels())
    return Scene(
        canvas,
        Border(above=[(14, BLACK)], beside=BLACK_BESIDE,
               below=[(200, BLACK), (249, BLACK), (299, BLACK)]),
        FlameShape(seed=41, height=0.86, width=1.0),
        backdrop=Backdrop.BRICK_WALL,
        window=FireWindow(left=4, top=3, columns=32, rows=18),
        ground_sprites=partial(ash_sprites, ASH_WIDTH))


def _paint_all_levels():
    """Everything but the logs, from dark to bright: the light draws back pixel by pixel."""
    # Which surface is closest for this pixel, and how far away is it?
    side_distance = HALF_WIDTH / np.maximum(np.abs(X - VANISHING_X), 1e-3)
    floor_distance = np.where(Y > VANISHING_Y + 1,
                              FLOOR_DEPTH / np.maximum(Y - VANISHING_Y, 1e-3), 99.0)
    distance = np.minimum(np.minimum(side_distance, floor_distance), BACK_WALL)
    floor = (floor_distance <= side_distance) & (floor_distance < BACK_WALL)
    side_wall = (side_distance < floor_distance) & (side_distance < BACK_WALL)

    # Position on the wall, and from that the brick
    along = np.where(side_wall, (distance - 1) * 250.0, (X - VANISHING_X) * distance + 300)
    down = (Y - VANISHING_Y) * distance + 400
    course = np.floor(down / COURSE_HEIGHT).astype(int)
    y_in_course = down - course * COURSE_HEIGHT
    shifted = along + (course % 2) * (BRICK_LENGTH // 2)
    brick = np.floor(shifted / BRICK_LENGTH).astype(int)
    x_in_brick = shifted - brick * BRICK_LENGTH
    shade = brick_shade(course * 57 + brick * 31)
    mortar = (y_in_course < MORTAR_HEIGHT) | (x_in_brick < MORTAR_LENGTH)
    back_corner = side_wall & (side_distance > BACK_WALL - 0.022)

    fire_distance = np.hypot((X - 160) * 0.62,
                             (Y - FIRE_ROW) * np.where(Y < FIRE_ROW, 0.80, 1.0))
    soot = np.clip((70 - Y) / 90.0, 0, 1)
    light = (1.22 - fire_distance / 112.0 - soot * 0.50 + (shade - 0.5) * 0.30 + GRAIN * 0.13
             + np.where(side_wall, 0.02, -0.14))
    faces_fire = (((y_in_course >= MORTAR_HEIGHT) & (y_in_course < 5.4) & (Y > FIRE_ROW))
                  | ((y_in_course > 19.6) & (Y <= FIRE_ROW))
                  | (side_wall & (x_in_brick >= 39.5)))

    fine, coarse = coal_noise(COLUMN, ROW)
    heat = (1.28 - np.hypot((X - 160) / 125.0, (Y - 181) / 17.0) + fine * 0.75 + coarse * 0.35)

    pictures = []
    for level in range(LEVELS):
        picture, darkness = Canvas(), darkness_of(level)
        # Far away from the fire the light changes more
        visible_light = (light + 0.03
                         - darkness * (0.05 + 0.12 * np.clip(fire_distance / 110.0, 0, 1.2)))
        colour = dither_ramp(visible_light * 0.92, WALL_COLOURS)
        edge_colour = np.where(visible_light > 0.74 + DITHER * 0.2, ORANGE, RED)
        colour = np.where(faces_fire & (visible_light > 0.36 + DITHER * 0.3), edge_colour, colour)
        colour = np.where(mortar | back_corner, BLACK, colour)
        picture.fill(~floor, colour)
        draw_coal_bed(picture, floor, heat, darkness, ASH_WIDTH)
        _draw_grate(picture)
        pictures.append(picture.pixels)
    return pictures


def _draw_grate(canvas):
    """The iron grate that holds the logs, with a post at either end."""
    for x in range(56, 272, 24):
        canvas.rectangle(x - 3, 168, x + 3, 180, BLACK)
        canvas.rectangle(x - 2, 168, x + 2, 179, DARK_GREY)
        canvas.rectangle(x - 2, 168, x, 179, GREY)
    canvas.rectangle(26, 168, 294, 175, BLACK)
    canvas.rectangle(26, 168, 294, 174, DARK_GREY)
    canvas.rectangle(28, 168, 292, 170, GREY)
    for x, towards_fire in ((27, 1), (293, -1)):
        canvas.rectangle(x - 5, 126, x + 5, 192, BLACK)
        canvas.rectangle(x - 3, 128, x + 3, 191, DARK_GREY)
        highlight = sorted((x + towards_fire, x + 3 * towards_fire))
        canvas.rectangle(highlight[0], 128, highlight[1], 191, GREY)
        canvas.ellipse(x, 124, 7, 6, BLACK)
        canvas.ellipse(x, 124, 5.5, 4.8, GREY)
        canvas.ellipse(x + 2 * towards_fire, 122, 2.2, 2, LIGHT_GREY)
        canvas.rectangle(x - 9, 190, x + 9, 194, DARK_GREY)
