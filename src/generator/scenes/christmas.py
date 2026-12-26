"""Christmas: a tree, stockings, presents and a snowman."""
import numpy as np

from c64 import (BLACK, BLUE, BROWN, DARK_GREY, GREEN, GREY, LIGHT_GREEN, LIGHT_GREY, ORANGE,
                 PURPLE, RED, WHITE, WIDTH, YELLOW)
from painting.canvas import COLUMN, DITHER, GRAIN, ROW, X, Y, Canvas, polygon_mask
from painting.colours import FAIRY_LIGHTS, GLOWING_STONE
from painting.props import (BRICKWORK_TOP, MANTELPIECE_TOP, draw_candle, draw_hearth, draw_logs,
                            draw_masonry, draw_shelf, draw_wallpaper, room_border)
from painting.scene import FlameShape, Scene

LOGS = (
    (74, 166, 214, 171, 13, 111, 1),
    (104, 170, 250, 166, 13, 121, -1),
    (88, 146, 224, 148, 12, 131, 1))

TREE_X = 284
TREE_TIERS = 6


def paint():
    """Paint the room, then the decoration, then the tree and the presents."""
    canvas = Canvas()
    draw_logs(canvas, LOGS)
    draw_wallpaper(canvas, RED, BROWN, repeat=12)
    draw_masonry(canvas, GREY, DARK_GREY, GLOWING_STONE, GREY)
    draw_shelf(canvas)
    draw_hearth(canvas, DARK_GREY, ember_seed=33)

    _draw_wreath(canvas)
    draw_candle(canvas, 0, x=22, height=20)
    draw_candle(canvas, 1, x=112, height=24)
    draw_candle(canvas, 2, x=208, height=24)
    _draw_snow_globe(canvas)
    _draw_snowman(canvas)
    _draw_little_fir(canvas, 92)
    _draw_little_fir(canvas, 266)
    for x, colour, trim in ((64, RED, WHITE), (104, GREEN, YELLOW),
                            (152, RED, WHITE), (200, GREEN, YELLOW)):
        _draw_stocking(canvas, x, colour, trim)
    _draw_garland(canvas)
    _draw_tree(canvas)
    _draw_present(canvas, 6, 184, 34, 34, GREEN, YELLOW)
    _draw_present(canvas, 12, 148, 22, 18, RED, WHITE)
    _draw_present(canvas, 22, 197, 32, 20, BLUE, WHITE)
    _draw_present(canvas, 300, 197, 18, 14, PURPLE, YELLOW)
    _draw_present(canvas, 246, 197, 22, 12, RED, YELLOW)
    return Scene(canvas, room_border(RED, GREY, DARK_GREY),
                 FlameShape(seed=25, height=0.74, width=1.06))


# ---------------------------------------------------------- on the mantelpiece

def _draw_wreath(canvas):
    angle = np.arctan2(Y - 18, X - 160)
    radius = np.hypot((X - 160) / 22.0, (Y - 18) / 17.0) + 0.06 * np.sin(angle * 13)
    canvas.fill((radius < 1.03) & (radius > 0.5), BLACK)
    canvas.fill((radius < 0.98) & (radius > 0.55), np.where(DITHER < 0.35, LIGHT_GREEN, GREEN))
    for number in range(9):
        angle = number * 2 * np.pi / 9 + 0.3
        canvas.ellipse(160 + 17 * np.cos(angle), 18 + 13 * np.sin(angle), 2.6, 2.2,
                       FAIRY_LIGHTS[number % 2])
    canvas.polygon([(160, 31), (148, 25), (148, 38)], YELLOW)       # bow
    canvas.polygon([(160, 31), (172, 25), (172, 38)], YELLOW)
    canvas.ellipse(160, 31, 3.4, 3, ORANGE)


def _draw_snow_globe(canvas):
    canvas.ellipse(66, 24, 17, 14, np.where(Y > 29, WHITE, BLUE))
    canvas.polygon([(66, 13), (56, 30), (76, 30)], GREEN)
    canvas.rectangle(64, 30, 68, 33, WHITE)
    for dx, dy in ((-10, -4), (9, -6), (-5, -9), (11, 3), (4, -11), (-12, 3)):      # snow flakes
        canvas.rectangle(65 + dx, 24 + dy, 67 + dx, 25 + dy, WHITE)
    canvas.rectangle(54, 35, 78, 40, BROWN)
    canvas.rectangle(54, 35, 78, 36, ORANGE)


def _draw_snowman(canvas):
    canvas.ellipse(244, 33, 11, 7.4, WHITE)
    canvas.ellipse(244, 21, 8.4, 6.4, WHITE)
    canvas.rectangle(234, 14, 254, 16, BLACK)                       # hat
    canvas.rectangle(238, 6, 250, 15, BLACK)
    canvas.rectangle(240, 19, 242, 21, BLACK)                       # eyes and nose
    canvas.rectangle(246, 19, 248, 21, BLACK)
    canvas.rectangle(243, 22, 250, 24, ORANGE)
    canvas.rectangle(236, 25, 252, 28, GREEN)                       # scarf
    canvas.rectangle(243, 30, 245, 32, BLACK)                       # buttons
    canvas.rectangle(243, 34, 245, 36, BLACK)


def _draw_little_fir(canvas, x):
    for tier in range(3):
        top, half_width = 15 + tier * 6, 5 + tier * 2
        canvas.polygon([(x, top), (x - half_width, top + 10), (x + half_width, top + 10)], GREEN)
        canvas.rectangle(x - half_width + 2, top + 9, x + half_width - 2, top + 10, WHITE)
    canvas.rectangle(x - 1, 37, x + 1, 40, BROWN)
    canvas.rectangle(x - 1, 12, x + 1, 15, YELLOW)


# --------------------------------------------------- hanging from the mantelpiece

def _draw_stocking(canvas, x, colour, trim):
    outline = [(x - 7, 54), (x + 7, 54), (x + 7, 70), (x + 17, 75),
               (x + 17, 81), (x + 12, 84), (x - 3, 83), (x - 7, 78)]
    enlarged = [(px + (2 if px > x else -2), py + (2 if py > 60 else 0)) for px, py in outline]
    canvas.polygon(enlarged, BLACK)
    canvas.polygon(outline, colour)
    canvas.polygon([(x + 10, 72), (x + 17, 75), (x + 17, 81), (x + 12, 84), (x + 9, 83)], trim)
    canvas.rectangle(x - 9, 50, x + 9, 57, WHITE)
    canvas.rectangle(x - 9, 56, x + 9, 57, LIGHT_GREY)
    canvas.rectangle(x - 7, 63, x + 7, 65, trim)


def _draw_garland(canvas):
    """Fir twigs in swags with fairy lights."""
    swag = 46                                                       # width of one

    def sag(position):
        """How far the swag hangs down, at a position from 0 to 1 along it."""
        return 11 * 4 * position * (1 - position) * 0.72

    for left in range(-24, 320, swag):
        for step in range(swag + 1):
            x, y = left + step, 42 + sag(step / swag)
            canvas.ellipse(x, y + 0.5, 3.0, 3.6 + 1.0 * np.sin(step * 1.9), GREEN)
            if step % 5 == 2:
                canvas.rectangle(x - 1, y - 1, x + 1, y + 1, LIGHT_GREEN)
        for number, position in enumerate((0.12, 0.37, 0.63, 0.88)):
            canvas.ellipse(left + swag * position, 43 + sag(position), 3, 2.6,
                           FAIRY_LIGHTS[(number + left // swag) % 4])

    # The outermost pixels have to match the border: repeat the mantelpiece there
    canvas.fill((ROW >= MANTELPIECE_TOP) & (ROW < BRICKWORK_TOP)
                & ((COLUMN < 3) | (COLUMN > WIDTH - 4)),
                np.where(ROW < 43, ORANGE, np.where(ROW < 46, BROWN, BLACK)))


# ----------------------------------------------------------- next to the fire

def _tree_tier(tier):
    """Half width, bottom and outline of one tier of branches; 0 is at the top."""
    top = 56 + tier * 17
    half_width = 10 + tier * 4.6
    bottom = top + 30 + tier * 1.4
    outline = [(TREE_X, top), (TREE_X - half_width, bottom),
               (TREE_X - half_width * 0.55, bottom - 3), (TREE_X - half_width * 0.2, bottom + 2),
               (TREE_X + half_width * 0.2, bottom - 2), (TREE_X + half_width * 0.6, bottom + 2),
               (TREE_X + half_width, bottom - 1)]
    return half_width, bottom, outline


def _draw_tree(canvas):
    canvas.rectangle(TREE_X - 5, 174, TREE_X + 5, 186, BROWN)       # trunk and pot
    canvas.polygon([(TREE_X - 15, 183), (TREE_X + 15, 183),
                    (TREE_X + 11, 197), (TREE_X - 11, 197)], RED)
    canvas.rectangle(TREE_X - 15, 183, TREE_X + 15, 186, YELLOW)

    for tier in range(TREE_TIERS):
        _, _, outline = _tree_tier(tier)
        canvas.polygon([(x + np.sign(x - TREE_X) * 3, y + 2) for x, y in outline], BLACK)
    for tier in reversed(range(TREE_TIERS)):
        half_width, bottom, outline = _tree_tier(tier)
        branches = polygon_mask(outline)
        light = (X - TREE_X) / half_width * -0.35 + 0.12 + GRAIN * 0.5      # comes from the fire
        canvas.fill(branches, np.where(light > DITHER * 0.8, LIGHT_GREEN, GREEN))
        underside = Y > bottom - 5 + 3 * np.abs(X - TREE_X) / half_width
        canvas.fill(branches & underside & (DITHER < 0.4), BLACK)

    for row in range(6):                                            # baubles
        half_width, y, count = 9 + row * 4.4, 80 + row * 17.5, 2 + row // 2
        for number in range(count + 1):
            position = (number + 0.25 + 0.5 * (row % 2)) / (count + 0.8)
            canvas.ellipse(TREE_X - half_width + 2 * half_width * position,
                           y + 4 * np.sin(number * 2.1 + row), 3.1, 3,
                           FAIRY_LIGHTS[(number * 3 + row) % 4])

    star = []
    for corner in range(10):
        angle, radius = corner * np.pi / 5, 1 if corner % 2 == 0 else 0.42
        star.append((TREE_X + 13 * radius * np.sin(angle), 54 - 9.5 * radius * np.cos(angle)))
    canvas.ellipse(TREE_X, 54, 8, 6, BLACK)
    canvas.polygon(star, FAIRY_LIGHTS[3])


def _draw_present(canvas, x, bottom, width, height, paper, ribbon):
    top, middle = bottom - height, x + width / 2
    canvas.rectangle(x - 2, top - 1, x + width + 2, bottom + 1, BLACK)
    canvas.rectangle(x, top, x + width, bottom, paper)
    canvas.rectangle(middle - 2, top, middle + 2, bottom, ribbon)
    band = bottom - height * 0.62
    canvas.rectangle(x, band, x + width, band + 2, ribbon)
    canvas.ellipse(middle - 5, top - 2, 5, 2.6, ribbon)
    canvas.ellipse(middle + 5, top - 2, 5, 2.6, ribbon)
