"""Study: a mantelpiece with candles, books and tulips, and a sleeping cat."""
import numpy as np

from c64 import (BLACK, BLUE, BROWN, CYAN, DARK_GREY, GREEN, LIGHT_BLUE, LIGHT_GREEN, LIGHT_GREY,
                 ORANGE, RED, WHITE, YELLOW)
from painting.canvas import COLUMN, ROW, Canvas, polygon_mask
from painting.colours import CAT_EYE, CAT_PUPIL, GLOWING_BRICK
from painting.props import (MANTELPIECE_TOP, STACKED_LOGS, draw_candle, draw_hearth, draw_logs,
                            draw_masonry, draw_shelf, draw_wallpaper, room_border)
from painting.scene import FlameShape, Scene


def paint():
    """Paint the room, then the things on the mantelpiece and next to the fire."""
    canvas = Canvas()
    draw_logs(canvas, STACKED_LOGS)
    draw_wallpaper(canvas, BLUE, LIGHT_BLUE)
    draw_masonry(canvas, RED, BROWN, GLOWING_BRICK, RED)
    draw_shelf(canvas)
    draw_hearth(canvas, DARK_GREY, ember_seed=12)

    draw_candle(canvas, 0, x=20, height=22)
    draw_candle(canvas, 1, x=300, height=22)
    draw_candle(canvas, 2, x=44, height=14)
    _draw_books_with_leaning_one(canvas)
    _draw_tulips(canvas)
    _draw_boat_painting(canvas)
    _draw_more_books(canvas)
    _draw_fire_irons(canvas)
    _draw_log_basket(canvas)
    _draw_cat(canvas, 33, 184)
    return Scene(canvas, room_border(BLUE, RED, DARK_GREY),
                 FlameShape(seed=5, height=0.98, width=1.0))


# ---------------------------------------------------------- on the mantelpiece

def _draw_book(canvas, x, width, height, cover, bands):
    """A book that stands upright, seen from its spine."""
    top = MANTELPIECE_TOP - height
    canvas.rectangle(x, top, x + width, MANTELPIECE_TOP, cover)
    canvas.rectangle(x, top + 4, x + width, top + 6, bands)
    canvas.rectangle(x, 35, x + width, 36, bands)
    canvas.rectangle(x + width - 2, top, x + width, MANTELPIECE_TOP, BLACK)


def _draw_books_with_leaning_one(canvas):
    x = 72
    for width, height, cover, bands in (
            (8, 27, RED, YELLOW), (6, 24, GREEN, YELLOW), (8, 29, BROWN, YELLOW),
            (8, 25, RED, YELLOW), (6, 28, GREEN, LIGHT_GREEN)):
        _draw_book(canvas, x, width, height, cover, bands)
        x += width
    canvas.polygon([(130, 40), (137, 40), (127, 14), (120, 16)], ORANGE)
    canvas.line(137, 39, 128, 15, 1, BLACK)


def _draw_more_books(canvas):
    """Two upright ones on the left, three lying in a pile on the right."""
    _draw_book(canvas, 106, 8, 26, BROWN, YELLOW)
    _draw_book(canvas, 114, 6, 29, RED, YELLOW)
    for left, right, top, cover in ((258, 288, 34, BROWN), (258, 284, 28, RED),
                                    (264, 282, 23, GREEN)):
        canvas.rectangle(left, top, right, top + 6, cover)
        canvas.rectangle(left + 4, top + 1, left + 6, top + 5, YELLOW)
        canvas.rectangle(right - 6, top + 1, right - 4, top + 5, YELLOW)
        canvas.rectangle(left, top + 5, right, top + 6, BLACK)


def _draw_tulips(canvas):
    for x, y, colour in ((148, 8, RED), (156, 3, YELLOW), (165, 6, RED), (173, 11, YELLOW)):
        canvas.line(159, 28, x, y, 1.2, GREEN)
        canvas.ellipse(x, y, 5, 4.5, colour)
        canvas.rectangle(x - 1, y - 5, x + 1, y - 2, BLUE)          # notch between the petals
    canvas.polygon([(149, 24), (142, 14), (154, 26)], GREEN)        # leaves
    canvas.polygon([(170, 24), (180, 17), (164, 27)], GREEN)
    canvas.ellipse(160, 33, 11, 7, WHITE)                           # vase
    canvas.rectangle(152, 24, 168, 28, WHITE)
    canvas.rectangle(154, 38, 166, 40, WHITE)
    canvas.rectangle(150, 31, 170, 33, BLUE)
    canvas.ellipse(166, 33, 4, 5, LIGHT_BLUE)


def _draw_boat_painting(canvas):
    """"A scene from Moby Dick": the sailing boat that hangs over a famous couch."""
    canvas.rectangle(184, 0, 256, 40, BLACK)                        # frame
    canvas.rectangle(186, 1, 254, 39, ORANGE)
    for x0, y0, x1, y1 in ((185, 0, 192, 5), (255, 0, 248, 5),      # mitred corners
                           (185, 39, 192, 33), (255, 39, 248, 33)):
        canvas.line(x0, y0, x1, y1, 0.8, BLACK)
    canvas.rectangle(210, 34, 230, 38, BLACK)                       # brass plate
    canvas.rectangle(212, 35, 228, 37, YELLOW)

    canvas.rectangle(192, 4, 248, 32, CYAN)                         # sky and sea
    canvas.rectangle(192, 28, 248, 32, LIGHT_BLUE)
    canvas.rectangle(192, 27, 248, 28, BLACK)
    canvas.ellipse(201, 9.5, 7.6, 2, WHITE)                         # clouds
    canvas.ellipse(201, 8.3, 4.2, 3.0, WHITE)
    canvas.ellipse(240, 10.5, 6.9, 1.9, WHITE)
    canvas.ellipse(239, 9.5, 4.0, 3.0, WHITE)
    canvas.rectangle(220, 6, 222, 22, RED)                          # mast, sails and hull
    canvas.polygon([(218, 8), (218, 15), (216, 21), (204, 17.5)], WHITE)
    canvas.polygon([(224, 8), (224, 15), (226, 21), (238, 17.5)], WHITE)
    canvas.rectangle(202, 22, 240, 24, RED)
    canvas.polygon([(205, 24), (237, 24), (232, 28), (210, 28)], RED)
    canvas.rectangle(206, 24, 236, 25, BLACK)


# ----------------------------------------------------------- next to the fire

def _draw_fire_irons(canvas):
    canvas.rectangle(8, 176, 44, 179, DARK_GREY)                    # stand
    canvas.rectangle(24, 96, 28, 178, DARK_GREY)
    canvas.rectangle(10, 104, 44, 107, DARK_GREY)
    canvas.ellipse(26, 94, 5, 4, YELLOW)
    canvas.line(14, 100, 14, 168, 1.3, BLACK)                       # shovel
    canvas.polygon([(8, 150), (20, 150), (20, 166), (14, 172), (8, 166)], BLACK)
    canvas.rectangle(12, 96, 16, 102, YELLOW)
    canvas.line(39, 100, 39, 166, 1.3, BLACK)                       # brush
    canvas.polygon([(34, 152), (44, 152), (46, 170), (32, 170)], ORANGE)
    canvas.rectangle(33, 152, 45, 155, BLACK)
    canvas.rectangle(37, 96, 41, 102, YELLOW)
    for x in (34, 38, 42):
        canvas.rectangle(x, 157, x + 1.9, 170, BROWN)


def _draw_log_basket(canvas):
    for x, y in ((284, 152), (300, 150), (292, 143), (309, 156), (277, 158)):
        canvas.ellipse(x, y, 9, 7, BROWN)
        canvas.ellipse(x, y, 7, 5.4, ORANGE)
        canvas.ellipse(x, y, 4, 3, BROWN)
        canvas.ellipse(x, y, 2, 1.5, ORANGE)
    basket = polygon_mask([(270, 160), (318, 160), (312, 184), (276, 184)])
    weave = (COLUMN // 2 + ROW // 3) % 2 == 0
    canvas.fill(basket, np.where(weave, ORANGE, BROWN))
    canvas.fill(basket & (ROW % 3 == 0), BLACK)
    canvas.rectangle(268, 158, 319, 161, ORANGE)


def _draw_cat(canvas, x, y):
    """Grey and white, curled up on the hearth.

    Each eye lies in a cell of its own, because it is opened by changing colours.
    """
    canvas.ellipse(x, y, 33, 15, BLACK)                             # body with stripes
    canvas.ellipse(x, y, 31, 13.6, LIGHT_GREY)
    for dx in (-19, -10, -1):
        canvas.line(x + dx, y - 14 + abs(dx + 8) * 0.25, x + dx - 3, y - 3, 1.6, DARK_GREY)
    canvas.line(x - 27, y + 6, x - 4, y + 11, 4.2, BLACK)           # tail
    canvas.line(x - 27, y + 6, x - 4, y + 11, 3, LIGHT_GREY)
    canvas.line(x - 9, y + 10, x - 3, y + 11, 2.8, DARK_GREY)

    head_x, head_y = x + 11, y + 1
    for side in (-1, 1):                                            # outlines of the ears
        canvas.polygon([(head_x + 14 * side, head_y - 5), (head_x + 13 * side, head_y - 19),
                        (head_x + side, head_y - 9)], BLACK)
    canvas.ellipse(head_x, head_y, 16, 11.4, BLACK)
    canvas.ellipse(head_x, head_y, 14, 10, LIGHT_GREY)
    for side in (-1, 1):
        canvas.polygon([(head_x + 12 * side, head_y - 5), (head_x + 11 * side, head_y - 15),
                        (head_x + 3 * side, head_y - 8)], LIGHT_GREY)
    canvas.rectangle(head_x - 1, head_y - 10, head_x + 1, head_y - 5, DARK_GREY)
    canvas.ellipse(head_x, head_y + 5, 8, 4.6, WHITE)
    for eye_x in (head_x - 10, head_x + 4):
        canvas.rectangle(eye_x, 178, eye_x + 6, 182, CAT_EYE)
        canvas.rectangle(eye_x + 2, 178, eye_x + 4, 182, CAT_PUPIL)
        canvas.rectangle(eye_x, 182, eye_x + 6, 183, BLACK)
    canvas.rectangle(head_x - 2, head_y + 2, head_x + 2, head_y + 4, BLACK)
