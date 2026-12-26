"""Campfire: a mountain lake at dusk with Mount Fuji, a fox and an owl."""
import numpy as np

from c64 import (BLACK, BLUE, BROWN, DARK_GREY, GREEN, GREY, HEIGHT, LIGHT_BLUE, LIGHT_GREY,
                 ORANGE, RED, WHITE, WIDTH, YELLOW)
from painting.canvas import (BAYER, COLUMN, DEFAULT_WINDOW, DITHER, GRAIN, MIDDLE_COLUMN, ROW, X,
                             Y, Canvas, ellipse_mask, polygon_mask)
from painting.colours import (GLOWING_BRICK, GLOWING_STONE, MOON_ON_WATER, OWL_EYE, OWL_PUPIL,
                              TWINKLING_STARS, WATER)
from painting.noise import noise3
from painting.props import border_pixel_grid, draw_embers, draw_logs, pack_sprites
from painting.scene import BLACK_BESIDE, Backdrop, Border, FlameShape, Scene

# Leaning against each other like a tent; the last two lie on the ground
LOGS = (
    (122, 175, 166, 132, 4.4, 10, -1),
    (198, 175, 154, 132, 4.4, 20, -1),
    (138, 177, 162, 130, 4.2, 30, -1),
    (184, 177, 157, 130, 4.2, 40, -1),
    (118, 176, 150, 168, 4.2, 50, -1),
    (202, 176, 170, 168, 4.2, 60, -1))

MOON_X = 92
FUJI_X, FUJI_TOP, FUJI_HEIGHT = 204, 42, 61
SHORE_ROW = 104                 # far side of the lake
MEADOW_TOP = 152                # near side

FROM_SCREEN_EDGE = np.minimum(COLUMN, WIDTH - 1 - COLUMN)
FADE_TO_BORDER = np.clip(FROM_SCREEN_EDGE / 22.0, 0, 1)     # the border is black


def paint():
    """Paint the scene, from the sky to the animals in front."""
    canvas = Canvas()
    draw_logs(canvas, LOGS, show_cut=False)
    _draw_sky(canvas)
    _draw_fuji(canvas)
    random = np.random.default_rng(5)
    _draw_far_shore(canvas, random)
    _draw_lake(canvas, random)
    _draw_village_lights(canvas)
    _draw_meadow(canvas, random)
    _draw_trees(canvas)
    _draw_owl(canvas, 254)
    canvas.fill((ROW >= MEADOW_TOP) & (_meadow_light(COLUMN, ROW) < DITHER), BLACK)
    draw_fire_place(canvas)
    window = DEFAULT_WINDOW
    canvas.logs_to_picture(where=ROW >= window.y + window.height)
    _draw_fox(canvas, 66, 178)
    _draw_toadstool(canvas, 252, 176, 1.0)
    _draw_toadstool(canvas, 234, 184, 0.7)
    _draw_toadstool(canvas, 270, 184, 0.75)
    return Scene(
        canvas,
        # The split at line 249 opens the bottom border
        Border(above=[(14, BLACK)], beside=BLACK_BESIDE, below=[(249, BLACK), (299, BLACK)]),
        FlameShape(seed=17, height=0.66, width=0.40),
        backdrop=Backdrop.LANDSCAPE,
        ground_sprites=lambda: pack_sprites(meadow_in_border()))


# ---------------------------------------------------------------- the distance

def _draw_sky(canvas):
    dusk = np.clip((ROW - 4) / 77.0, 0, 1) * 1.1 * FADE_TO_BORDER
    canvas.fill((ROW < 96) & (dusk > DITHER), BLUE)

    random = np.random.default_rng(8)
    star_colours = TWINKLING_STARS + (WHITE, LIGHT_GREY, GREY)
    for number in range(80):
        column = random.integers(2, 158)
        row = int(random.integers(0, 77) * random.random() ** 0.4)
        canvas.pixels[row, column] = star_colours[number % 5]

    canvas.ellipse(MOON_X, 27, 22, 17.5, LIGHT_GREY)
    canvas.ellipse(MOON_X - 3, 26, 19, 15.4, WHITE)
    for dx, y, radius_x, radius_y in ((4, 20, 5.4, 3.2), (-11, 30, 6.4, 3.6), (2, 34, 4.4, 2.2)):
        canvas.ellipse(MOON_X + dx, y, radius_x, radius_y, LIGHT_GREY)

    outside_moon = ((X - MOON_X) / 22.0) ** 2 + ((Y - 27) / 17.5) ** 2 > 1
    pale_horizon = np.clip((ROW - 38) / 66.0, 0, 1) * 1.1 * FADE_TO_BORDER
    canvas.fill((ROW < SHORE_ROW) & outside_moon & (pale_horizon > DITHER), LIGHT_BLUE)


def _draw_fuji(canvas):
    """Long concave slopes, a flat summit, and snow that runs down in streaks.
    The moon lights it from the left."""
    summit_width, slope_width = 9, 62.0
    distance = np.abs(X - FUJI_X)
    on_slope = np.maximum(np.where(X < FUJI_X, distance * 0.92, distance) - summit_width, 0)
    height = np.where(distance < summit_width, 1, np.exp(-on_slope / slope_width) * 1.16 - 0.16)
    ridge = (FUJI_TOP + FUJI_HEIGHT * (1 - np.maximum(height, 0))
             + np.where(distance < summit_width, 1.3 * np.sin(X * 0.9) + 0.8, 0))
    mountain = (Y > ridge) & (ROW < SHORE_ROW)

    below_top = (Y - FUJI_TOP) / FUJI_HEIGHT                        # 0 at the summit, 1 at the foot
    half_width = summit_width + slope_width * np.log(1.16 / np.clip(1.16 - below_top, 0.05, 2))
    across = (X - FUJI_X) / np.maximum(half_width, 6)               # -1 to 1
    streaks = noise3(across * 5.5 + 20, below_top * 0.9 + 3, 0 * X, 60, 9, 1, 31)
    fine_streaks = noise3(across * 11 + 30, below_top * 1.6 + 3, 0 * X, 90, 9, 1, 32)

    rock_light = 0.62 + fine_streaks * 0.5 - across * 0.10 - (below_top - 0.4) * 0.5
    canvas.fill(mountain, np.where(rock_light > DITHER, BLUE, BLACK))
    snow = mountain & (below_top < 0.50 + 0.26 * streaks + 0.16 * fine_streaks)
    bare = (fine_streaks > 0.34 - 0.42 * np.clip(below_top - 0.14, 0, 0.4)) & (below_top > 0.10)
    snow_colour = np.where(across + streaks * 0.5 < 0.30, WHITE, LIGHT_GREY)
    canvas.fill(snow, np.where(bare, BLUE, snow_colour))
    canvas.fill(snow & (across > 0.55) & (DITHER < 0.35), LIGHT_GREY)


def _draw_far_shore(canvas, random):
    """Dark, with tiny firs."""
    for x in range(0, 320, 7):
        height = 9 + random.integers(0, 9)
        canvas.polygon([(x + 3, 103 - height), (x - 3, 104), (x + 9, 104)], BLACK)


def _draw_lake(canvas, random):
    """Broken light on black water: short dashes that get longer towards us."""
    fade = np.clip((FROM_SCREEN_EDGE - 8) / 5.0, 0, 1)
    dash_colours = (BLUE, WATER[0], BLUE, WATER[1], WATER[2], LIGHT_BLUE, BLUE, BLUE)
    for row in range(SHORE_ROW + 1, MEADOW_TOP):
        for _ in range(15):
            left = int(random.integers(0, 156))
            width = int(random.integers(2, 5 + (row - SHORE_ROW) // 8))
            dash = (ROW == row) & (COLUMN >= left) & (COLUMN < left + width)
            canvas.fill(dash & (fade > DITHER), dash_colours[int(random.integers(0, 8))])
        half_width = (5 + (row - SHORE_ROW) * 0.24) * (0.5 + random.random())
        if row % 2:
            reflection = np.abs(X - 86 - 6 * np.sin(row)) < half_width
            canvas.fill((ROW == row) & reflection, MOON_ON_WATER[(row // 2) % 2])


def _draw_village_lights(canvas):
    """With their reflections in the lake."""
    for x, colour in ((114, YELLOW), (122, ORANGE), (218, ORANGE), (234, YELLOW), (250, ORANGE)):
        canvas.rectangle(x, 100, x + 2, 102, colour)
        for y in range(106, 118, 2):
            shift = 2 * ((y // 2) % 2)
            canvas.rectangle(x - 2 + shift, y, x + 2 + shift, y + 1, colour)


# ------------------------------------------------------------------ the meadow

def _meadow_light(column, row):
    """1: fully lit, 0: black. An oval that ends 24 lines below the bitmap."""
    distance = np.hypot((column - MIDDLE_COLUMN) / 78.0, np.maximum(row - 160, 0) / 62.0)
    return 1.5 - 1.45 * distance ** 2.2


def meadow_in_border():
    """The pixels of the seven sprites that continue the meadow in the bottom border."""
    row, column = border_pixel_grid()
    line = (row - HEIGHT) // 2
    spots = noise3(column / 3.0 + 2, row / 2.5 + 3, 0 * column, 64, 120, 1, 90)
    lit = _meadow_light(column, row) > BAYER[line % 4, column % 4]
    return lit & (spots > -0.42) & (column < WIDTH)


def _draw_meadow(canvas, random):
    light = 1.12 - np.hypot((COLUMN - MIDDLE_COLUMN) / 58.0, (ROW - 176) / 22.0) + GRAIN * 0.4
    colour = np.where(GRAIN > 0.27, GREEN, BROWN)
    colour = np.where(light + 0.25 > DITHER, BROWN, colour)
    colour = np.where(light > DITHER + 0.2, GLOWING_BRICK, colour)
    colour = np.where((GRAIN < -0.42) & (light < 0.6), BLACK, colour)
    colour = np.where((COLUMN < 3) | (COLUMN > WIDTH - 4), BROWN, colour)
    canvas.fill(ROW >= MEADOW_TOP, colour)

    for x in range(40, 284, 4):                                     # grass, not behind the fire
        if abs(x - 160) > 62:
            height = 2 + random.integers(0, 5)
            canvas.line(x, 154, x + random.integers(-2, 3), 152 - height, 0.9, GREEN)
    for x in range(226, 268, 5):                                    # reeds
        canvas.line(x, 158, x + (x % 3 - 1) * 3, 134 - (x * 7 % 13), 0.9, GREEN)
    for x in (231, 246, 256):                                       # bulrushes
        canvas.rectangle(x - 1, 128 - (x % 5), x + 1, 137 - (x % 5), ORANGE)
        canvas.rectangle(x - 1, 137, x + 1, 156, GREEN)


def draw_fire_place(canvas):
    """Scorched ground, embers and a ring of stones."""
    distance = np.hypot((X - 160) / 50.0, (Y - 178) / 15.0) + GRAIN * 0.12
    canvas.fill((ROW >= MEADOW_TOP) & (ROW < 197) & ((distance - 1) * 3.0 < DITHER), BLACK)
    draw_embers(canvas, 14, half_width=24, on_black=False)
    for number in range(9):
        angle = np.pi * number / 8
        x, y = 160 - 50 * np.cos(angle), 176 + 8 * np.sin(angle)
        radius = 7.4 + (number % 3) * 0.8
        canvas.ellipse(x, y + 1, radius + 1, 5.8, BLACK)
        canvas.ellipse(x, y, radius, 5, DARK_GREY)
        canvas.ellipse(x + (160 - x) * 0.06, y - 1.8, radius * 0.7, 2.4, GLOWING_STONE)
        canvas.ellipse(x, y + 2, radius * 0.55, 1.5, GREY)


def _draw_toadstool(canvas, x, y, size):
    canvas.rectangle(x - 4 * size - 2, y - 1, x + 4 * size + 2, y + 11 * size + 1, BLACK)
    canvas.rectangle(x - 3 * size, y, x + 3 * size, y + 11 * size, WHITE)
    canvas.rectangle(x + size, y, x + 3 * size, y + 11 * size, LIGHT_GREY)
    for outline, colour in ((1.6, BLACK), (0, RED)):
        cap = ellipse_mask(x, y + 2, 12 * size + outline, 11 * size + outline)
        canvas.fill(cap & (Y < y + 2 + outline), colour)
    for dx, dy in ((-6, -3), (1, -7), (6, -2), (-1, -2)):
        spot_x, spot_y = x + dx * size, y + dy * size
        canvas.rectangle(spot_x - 1.5, spot_y - 0.5, spot_x + 2, spot_y + 1.5, WHITE)


# ----------------------------------------------------------- trees and animals

def _draw_trees(canvas):
    """They frame the view."""
    _draw_trunk(canvas, 14, 24)
    _draw_trunk(canvas, 300, 27)
    for x0, y0, x1, y1, half_width in (
            (22, 72, 62, 56, 3.6), (44, 64, 78, 68, 2), (24, 24, 52, 10, 3),
            (290, 56, 238, 42, 3.8), (256, 47, 240, 52, 2.2), (292, 18, 266, 6, 3)):
        canvas.line(x0, y0, x1, y1, half_width, BROWN)
    _draw_leaves(canvas, seed=21, clusters=(
        (54, 8, 20, 8), (34, 5, 18, 7), (58, 56, 16, 8), (76, 69, 15, 7), (40, 72, 13, 6),
        (262, 5, 22, 8), (284, 8, 14, 7), (250, 50, 11, 6), (272, 60, 12, 6)))


def _draw_trunk(canvas, x, width):
    trunk = polygon_mask([
        (x - width * 0.5, 0), (x + width * 0.5, 0), (x + width * 0.55, 130),
        (x + width * 0.8, 160), (x + width * 1.15, 172), (x - width * 1.15, 172),
        (x - width * 0.8, 160), (x - width * 0.55, 130)])
    towards_fire = 1 if x < 160 else -1
    across = (X - x) * towards_fire / width
    bark = noise3(COLUMN / 2.2 + 3, ROW / 16.0 + 3, 0 * COLUMN, 99, 40, 1, 9)
    canvas.fill(trunk, np.where(across + bark * 0.8 + 0.30 > DITHER, BROWN, BLACK))
    canvas.fill(trunk & (across + bark * 0.6 - 0.12 > DITHER) & (ROW > 60), GLOWING_BRICK)


def _draw_leaves(canvas, clusters, seed):
    """Each cluster (x, y, radius x, radius y) is a ring of seven tufts."""
    random = np.random.default_rng(seed)
    gaps = noise3(COLUMN / 1.6 + 3, ROW / 2.4 + 3, 0 * COLUMN, 120, 99, 1, seed)
    for x, y, radius_x, radius_y in clusters:
        for number in range(7):
            angle = number * 0.9 + random.random()
            tuft = (((X - x - radius_x * 0.6 * np.cos(angle)) / (radius_x * 0.55)) ** 2
                    + ((Y - y - radius_y * 0.6 * np.sin(angle)) / (radius_y * 0.6)) ** 2 < 1)
            canvas.fill(tuft, np.where(gaps > -0.22, GREEN, BLACK))


def _draw_owl(canvas, x):
    canvas.ellipse(x, 29, 11, 13, BLACK)
    canvas.ellipse(x, 29, 9.4, 12, BROWN)
    canvas.polygon([(x - 9, 20), (x - 8, 12), (x - 2, 18)], BROWN)  # ears
    canvas.polygon([(x + 2, 18), (x + 8, 12), (x + 9, 20)], BROWN)
    canvas.rectangle(x - 8, 21, x - 2, 26, OWL_EYE)
    canvas.rectangle(x + 2, 21, x + 8, 26, OWL_EYE)
    canvas.rectangle(x - 6, 22, x - 4, 25, OWL_PUPIL)
    canvas.rectangle(x + 4, 22, x + 6, 25, OWL_PUPIL)
    canvas.rectangle(x - 2, 25, x + 2, 28, ORANGE)                  # beak
    canvas.ellipse(x, 35, 5.4, 5.4, np.where((ROW + COLUMN) % 2 == 0, ORANGE, BROWN))
    canvas.rectangle(x - 5, 41, x - 1, 43, ORANGE)                  # feet
    canvas.rectangle(x + 1, 41, x + 5, 43, ORANGE)


def _draw_fox(canvas, x, y):
    """Asleep, with its nose under the brush."""
    canvas.ellipse(x, y, 30, 14, BLACK)
    canvas.ellipse(x, y, 28, 12.4, np.where((Y > y + 4) & (DITHER < 0.4), BROWN, ORANGE))
    canvas.line(x - 6, y - 3, x + 2, y + 7, 1, BROWN)
    canvas.line(x - 23, y + 7, x + 4, y + 13, 6.4, BLACK)           # brush with a white tip
    canvas.line(x - 23, y + 7, x - 2, y + 12, 5, ORANGE)
    canvas.line(x + 1, y + 12.5, x + 9, y + 13, 4.4, BLACK)
    canvas.line(x + 2, y + 12.5, x + 9, y + 13, 3.4, WHITE)

    head_x, head_y = x + 17, y + 2
    for ear in (((-11, -4), (-9, -19), (-1, -8)), ((3, -8), (10, -19), (13, -3))):
        ear = [(head_x + dx, head_y + dy) for dx, dy in ear]
        tip_x, tip_y = ear[1]
        outline = [(px + 2 * np.sign(px - tip_x), py - 2 * (py == tip_y)) for px, py in ear]
        canvas.polygon(outline, BLACK)
        canvas.polygon(ear, ORANGE)
        canvas.rectangle(tip_x - 1.5, tip_y, tip_x + 1.5, tip_y + 4, BLACK)

    def face(points, colour):
        canvas.polygon([(head_x + dx, head_y + dy) for dx, dy in points], colour)

    canvas.ellipse(head_x + 1, head_y, 15, 9.4, BLACK)
    canvas.ellipse(head_x + 1, head_y, 13.4, 8, ORANGE)
    face([(8, -4), (24, 4), (23, 8), (4, 9)], BLACK)                # snout
    face([(7, -3), (22, 4), (20, 7), (4, 7)], ORANGE)
    face([(-7, 3), (3, 4), (20, 5), (18, 8), (-3, 8)], WHITE)
    canvas.rectangle(head_x + 20, head_y + 2, head_x + 24, head_y + 5, BLACK)
    canvas.rectangle(head_x - 6, head_y - 1, head_x - 1, head_y, BLACK)     # closed eyes
    canvas.rectangle(head_x + 6, head_y - 1, head_x + 11, head_y, BLACK)
