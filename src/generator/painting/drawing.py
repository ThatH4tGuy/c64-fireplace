"""Reads a drawing, an SVG or an image file, and turns it into a picture in colour codes.

A drawing has the size of the screen, 320 x 200, or a multiple of it. Colours
that the C64 does not have are mixed from two that it has, in a pattern of dots.

Some colours have a special meaning: they become animated colours. An SVG may
have a layer or group called "guides", which is not part of the picture.
"""
import io
from pathlib import Path
from xml.etree import ElementTree

import numpy as np
from PIL import Image

from c64 import BLACK, CELL_HEIGHT, HEIGHT, PALETTE, SCREEN_ROWS, WIDTH
from painting.canvas import DITHER
from painting.colours import (CANDLE_FLAMES, FAIRY_LIGHTS, GLOWING_BRICK, MOON_ON_WATER,
                              OWL_EYE, OWL_PUPIL, TWINKLING_STARS, WATER)
from painting.scene import Border

# Drawn in exactly this colour: name, and what it becomes
SPECIAL_COLOURS = {
    (255, 0, 0): ('candle 1', CANDLE_FLAMES[0]),
    (255, 64, 0): ('candle 2', CANDLE_FLAMES[1]),
    (255, 128, 0): ('candle 3', CANDLE_FLAMES[2]),
    (255, 0, 128): ('red light', FAIRY_LIGHTS[0]),
    (255, 255, 0): ('yellow light', FAIRY_LIGHTS[1]),
    (0, 255, 255): ('blue light', FAIRY_LIGHTS[2]),
    (255, 0, 255): ('white light', FAIRY_LIGHTS[3]),
    (128, 0, 255): ('bright star', TWINKLING_STARS[0]),
    (128, 0, 128): ('faint star', TWINKLING_STARS[1]),
    (0, 0, 255): ('water 1', WATER[0]),
    (0, 64, 255): ('water 2', WATER[1]),
    (0, 128, 255): ('water 3', WATER[2]),
    (238, 246, 255): ('moonlight 1', MOON_ON_WATER[0]),
    (168, 184, 200): ('moonlight 2', MOON_ON_WATER[1]),
    (240, 255, 96): ('eye', OWL_EYE),
    (8, 24, 8): ('pupil', OWL_PUPIL),
    (168, 90, 48): ('firelight', GLOWING_BRICK),
}

GUIDES = 'guides'
INKSCAPE_LABEL = '{http://www.inkscape.org/namespaces/inkscape}label'

SAMPLES_X, SAMPLES_Y = 8, 4     # per pixel of the C64; makes 1280 x 800
SAMPLES = SAMPLES_X * SAMPLES_Y
SIMILAR = 300                   # squared distance of colours that count as the same
GOOD_MATCH = 60                 # squared distance up to which a colour is not mixed
CONTRAST_PENALTY = 0.03         # against mixing colours that are very different


class DrawingError(Exception):
    """Something is wrong with the drawing; the message is meant for the person who made it."""


def read_drawing(path, dither=True):
    """Returns the picture as an array of colour codes."""
    path = Path(path)
    if not path.exists():
        raise DrawingError(f'{path} does not exist')
    image = _render_svg(path) if path.suffix.lower() == '.svg' else _read_image(path)
    return _match_colours(_reduce(image), dither)


def _render_svg(path):
    try:
        import resvg_py
    except ImportError:
        raise DrawingError('SVG files need another package: pip install resvg-py\n'
                           'Or export the drawing as a PNG file.') from None
    root = ElementTree.parse(path).getroot()
    for parent in list(root.iter()):
        for child in list(parent):
            names = (child.get('id', ''), child.get(INKSCAPE_LABEL, ''))
            if GUIDES in (name.lower() for name in names):
                parent.remove(child)
    png = resvg_py.svg_to_bytes(svg_string=ElementTree.tostring(root, encoding='unicode'),
                                width=WIDTH * SAMPLES_X, background='#000000',
                                shape_rendering='crisp_edges')     # no mixed colours at edges
    image = Image.open(io.BytesIO(bytes(png))).convert('RGB')
    if image.size != (WIDTH * SAMPLES_X, HEIGHT * SAMPLES_Y):
        raise DrawingError(f'{path}: the page has to be 320 x 200, or have the same proportions')
    return image


def _read_image(path):
    image = Image.open(path).convert('RGBA')
    columns, rows = image.size
    if (columns, rows) != (WIDTH, HEIGHT) and columns * 200 != rows * 320:
        raise DrawingError(f'{path} has {columns} x {rows} pixels. '
                           'It has to be 160 x 200, 320 x 200 or a multiple of 320 x 200.')
    black = Image.new('RGBA', image.size, (0, 0, 0, 255))
    image = Image.alpha_composite(black, image).convert('RGB')
    return image.resize((WIDTH * SAMPLES_X, HEIGHT * SAMPLES_Y), Image.NEAREST)


def _reduce(image):
    """One colour per pixel of the C64: the one that most samples have, or nearly have. That
    keeps edges sharp, and works for gradients too."""
    samples = (np.array(image).reshape(HEIGHT, SAMPLES_Y, WIDTH, SAMPLES_X, 3)
               .transpose(0, 2, 1, 3, 4).reshape(HEIGHT * WIDTH, -1, 3).astype(int))
    distance = np.zeros((len(samples), SAMPLES, SAMPLES), int)
    for channel in np.moveaxis(samples, -1, 0):
        distance += (channel[:, :, None] - channel[:, None, :]) ** 2
    similar, equal = (distance < SIMILAR).sum(-1), (distance == 0).sum(-1)
    best = (similar * (SAMPLES + 1) + equal).argmax(1)
    return samples[np.arange(len(samples)), best].reshape(HEIGHT, WIDTH, 3)


def _match_colours(image, dither):
    colours, index = np.unique(image.reshape(-1, 3), axis=0, return_inverse=True)
    first, second, share = _best_mixtures(colours.astype(float))
    if not dither:
        share = np.where(share > 0.5, 1.0, 0.0)
    for number, colour in enumerate(colours):
        special = SPECIAL_COLOURS.get(tuple(int(value) for value in colour))
        if special:
            first[number] = second[number] = special[1]
    index = index.reshape(HEIGHT, WIDTH)
    return np.where(share[index] > DITHER, second[index], first[index])


def _best_mixtures(colours):
    """For every RGB colour: two colours of the C64, and the share of the second one."""
    pairs = np.array([(a, b) for a in range(len(PALETTE)) for b in range(a, len(PALETTE))])
    brightness = PALETTE.sum(1)
    swap = brightness[pairs[:, 0]] > brightness[pairs[:, 1]]    # patterns go from dark to bright
    pairs[swap] = pairs[swap][:, ::-1]
    start, step = PALETTE[pairs[:, 0]], PALETTE[pairs[:, 1]] - PALETTE[pairs[:, 0]]
    contrast = (step ** 2).sum(1)
    share = (((colours[:, None] - start) * step).sum(-1) / np.maximum(contrast, 1)).clip(0, 1)
    mixed = start + share[..., None] * step
    error = ((mixed - colours[:, None]) ** 2).sum(-1)
    error += CONTRAST_PENALTY * contrast * 4 * share * (1 - share)

    pure_error = ((PALETTE - colours[:, None]) ** 2).sum(-1)
    pure = pure_error.argmin(1)
    is_pure = pure_error.min(1) < GOOD_MATCH
    best = error.argmin(1)
    everyone = np.arange(len(colours))
    return (np.where(is_pure, pure, pairs[best, 0]), np.where(is_pure, pure, pairs[best, 1]),
            share[everyone, best])


def border_for(picture, base_colours):
    """A border that continues the left and right edge of the picture, one colour per row of
    cells, and its corners above and below."""
    edges = base_colours[picture[:, [0, 1, -2, -1]]].reshape(SCREEN_ROWS, -1)
    row_colours = [int(np.bincount(edge).argmax()) for edge in edges]
    return Border(above=[(14, row_colours[0])],
                  beside=np.repeat(row_colours, CELL_HEIGHT),
                  below=[(299, BLACK)])
